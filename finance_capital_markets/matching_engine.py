"""Section 5: Order Matching, Settlement & Integrity Engine.

Features:
- Atomic order placement & matching (limit & market orders, price-time priority)
- Partial fills, cancels, and expirations
- Fee & tax split between broker, exchange, and regulator
- Idempotency keys preventing duplicate orders/trades
- Strict invariant enforcement:
  * no selling/shorting beyond owned available shares (no-short-over-ownership)
  * no buying without sufficient available cash balance (including estimated fees)
  * balanced settlement accounting via PaymentNetworkAdapter
  * rollback / clear error reporting on invalid orders
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .adapters import BankAccountAdapter, PaymentNetworkAdapter
from .equities import EquitiesManager
from .investors import InvestorManager
from .market_structure import MarketStructureRegistry
from .models import (
    FeeBreakdown,
    HoldingPosition,
    ListingStatus,
    Order,
    OrderSide,
    OrderStatus,
    OrderType,
    TradeExecution,
    ZERO,
    q_money,
    q_price,
    to_decimal,
)


class OrderValidationError(ValueError):
    """Raised when an order violates trading, balance, ownership, or market-rule invariants."""


@dataclass
class OrderSubmissionResult:
    order: Order
    trades: List[TradeExecution]
    duplicate: bool = False


class MatchingEngine:
    """Atomic price-time priority matching engine with strict Decimal settlement."""

    def __init__(
        self,
        *,
        market_structure: MarketStructureRegistry,
        equities: EquitiesManager,
        investors: InvestorManager,
        bank_adapter: BankAccountAdapter,
        payment_network: PaymentNetworkAdapter,
        exchange_clearing_accounts: Optional[Dict[str, str]] = None,
        regulator_fee_accounts: Optional[Dict[str, str]] = None,
        tax_account_id: str = "acct_tax_treasury",
        transaction_tax_rate: Decimal = Decimal("0.000500"),  # 5 bps sell-side tax
    ) -> None:
        self.market_structure = market_structure
        self.equities = equities
        self.investors = investors
        self.bank_adapter = bank_adapter
        self.payment_network = payment_network
        self.exchange_clearing_accounts = exchange_clearing_accounts or {}
        self.regulator_fee_accounts = regulator_fee_accounts or {}
        self.tax_account_id = tax_account_id
        self.transaction_tax_rate = to_decimal(transaction_tax_rate, field_name="transaction_tax_rate")

        self.orders: Dict[str, Order] = {}
        self.trades: List[TradeExecution] = []
        self._idempotency_index: Dict[str, str] = {}
        self._seq: int = 0
        self._trade_seq: int = 0

    def _next_order_id(self) -> str:
        self._seq += 1
        return f"ORD-{self._seq:06d}"

    def _next_trade_id(self) -> str:
        self._trade_seq += 1
        return f"TRD-{self._trade_seq:06d}"

    def compute_fees(
        self,
        *,
        exchange_id: str,
        broker_id: str,
        gross_amount: Decimal,
        side: OrderSide,
    ) -> FeeBreakdown:
        gross = q_money(gross_amount, "gross_amount")
        broker = self.market_structure.brokers[broker_id]
        exchange = self.market_structure.exchanges[exchange_id]
        regulator = self.market_structure.regulators[exchange.regulator_id]

        broker_comm = max(
            broker.min_commission,
            q_money(gross * broker.commission_rate, "broker_commission"),
        )
        ex_fee = q_money(gross * exchange.fee_rate, "exchange_fee")
        reg_fee = q_money(gross * regulator.fee_rate, "regulator_fee")
        tax = (
            q_money(gross * self.transaction_tax_rate, "tax")
            if side == OrderSide.SELL
            else ZERO
        )
        return FeeBreakdown(
            broker_commission=broker_comm,
            exchange_fee=ex_fee,
            regulator_fee=reg_fee,
            tax=tax,
        )

    def place_order(
        self,
        *,
        idempotency_key: str,
        investor_id: str,
        ticker: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: int,
        limit_price: Optional[Decimal] = None,
        expires_on: Optional[str] = None,
    ) -> OrderSubmissionResult:
        """Validate, reserve funds/shares, persist, and atomically match an order."""
        key = idempotency_key.strip()
        if not key:
            raise OrderValidationError("idempotency_key is required")
        if key in self._idempotency_index:
            existing_order = self.orders[self._idempotency_index[key]]
            related_trades = [
                t for t in self.trades
                if t.buy_order_id == existing_order.order_id or t.sell_order_id == existing_order.order_id
            ]
            return OrderSubmissionResult(order=existing_order, trades=related_trades, duplicate=True)

        sym = ticker.upper().strip()
        if sym not in self.equities.listings:
            raise OrderValidationError(f"Unknown ticker: {sym!r}")
        listing = self.equities.listings[sym]
        if listing.status != ListingStatus.LISTED:
            raise OrderValidationError(f"Ticker {sym} is not tradable (status={listing.status.value})")
        exchange = self.market_structure.exchanges[listing.exchange_id]
        if exchange.halted:
            raise OrderValidationError(f"Exchange {exchange.code} is currently halted")

        if investor_id not in self.investors.investors:
            raise OrderValidationError(f"Unknown investor_id: {investor_id!r}")
        investor = self.investors.investors[investor_id]
        broker_id = investor.broker_id
        if broker_id not in self.market_structure.brokers:
            raise OrderValidationError(f"Unknown broker_id: {broker_id!r}")
        broker = self.market_structure.brokers[broker_id]
        if not broker.active or exchange.exchange_id not in broker.exchange_ids:
            raise OrderValidationError(
                f"Broker {broker.broker_id} is not authorized on exchange {exchange.code}"
            )

        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise OrderValidationError("quantity must be a positive integer")

        parsed_limit: Optional[Decimal] = None
        if order_type == OrderType.LIMIT:
            if limit_price is None:
                raise OrderValidationError("limit_price is required for LIMIT orders")
            parsed_limit = q_price(limit_price, "limit_price")
            if parsed_limit <= ZERO:
                raise OrderValidationError("limit_price must be positive")
            if not self.market_structure.is_price_within_band(
                exchange.exchange_id, listing.reference_price, parsed_limit
            ):
                low, high = self.equities.price_band(sym)
                raise OrderValidationError(
                    f"limit_price {parsed_limit} outside price band [{low}, {high}] for {sym}"
                )

        # Invariant checks & reservations
        reserved_cash = ZERO
        if side == OrderSide.BUY:
            est_price = parsed_limit if parsed_limit is not None else self.equities.price_band(sym)[1]
            est_gross = q_money(est_price * Decimal(quantity), "est_gross")
            est_fees = self.compute_fees(
                exchange_id=exchange.exchange_id,
                broker_id=broker_id,
                gross_amount=est_gross,
                side=OrderSide.BUY,
            )
            required_cash = q_money(est_gross + est_fees.total, "required_cash")
            bank_bal = self.bank_adapter.get_balance(investor.bank_account_id)
            available_cash = q_money(bank_bal - investor.reserved_cash, "available_cash")
            if available_cash < required_cash:
                raise OrderValidationError(
                    f"Insufficient available balance: available={available_cash}, required={required_cash}"
                )
            reserved_cash = required_cash
            investor.reserved_cash = q_money(investor.reserved_cash + reserved_cash, "reserved_cash")
        else:
            pos = investor.holdings.get(sym)
            owned_avail = pos.available_quantity if pos else 0
            if owned_avail < quantity:
                raise OrderValidationError(
                    f"No-short-over-ownership violation for {sym}: "
                    f"available={owned_avail}, requested_sell={quantity}"
                )
            assert pos is not None
            pos.reserved_quantity += quantity

        order_id = self._next_order_id()
        order = Order(
            order_id=order_id,
            idempotency_key=key,
            investor_id=investor_id,
            broker_id=broker_id,
            exchange_id=exchange.exchange_id,
            ticker=sym,
            side=side,
            order_type=order_type,
            quantity=quantity,
            remaining_quantity=quantity,
            limit_price=parsed_limit,
            timestamp_seq=self._seq,
            status=OrderStatus.NEW,
            expires_on=expires_on,
            reserved_cash=reserved_cash,
        )
        self.orders[order_id] = order
        self._idempotency_index[key] = order_id

        trades = self._match_order(order)

        # Market orders never rest on the book; release unused reservation
        if order.order_type == OrderType.MARKET and order.remaining_quantity > 0:
            self._release_unfilled_reservation(order)
            order.status = (
                OrderStatus.PARTIALLY_FILLED if trades else OrderStatus.CANCELLED
            )
            if not trades:
                order.rejection_reason = "No resting liquidity for market order"

        return OrderSubmissionResult(order=order, trades=trades, duplicate=False)

    def _release_unfilled_reservation(self, order: Order) -> None:
        investor = self.investors.investors[order.investor_id]
        if order.side == OrderSide.BUY and order.reserved_cash > ZERO:
            investor.reserved_cash = q_money(
                max(ZERO, investor.reserved_cash - order.reserved_cash),
                "reserved_cash",
            )
            order.reserved_cash = ZERO
        elif order.side == OrderSide.SELL and order.remaining_quantity > 0:
            pos = investor.holdings.get(order.ticker)
            if pos:
                pos.reserved_quantity = max(0, pos.reserved_quantity - order.remaining_quantity)

    def cancel_order(self, order_id: str) -> Order:
        order = self.orders[order_id]
        if order.status not in (OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED):
            raise OrderValidationError(f"Order {order_id} cannot be cancelled (status={order.status.value})")
        self._release_unfilled_reservation(order)
        order.status = OrderStatus.CANCELLED
        return order

    def expire_orders(self, current_date_iso: str) -> List[Order]:
        expired: List[Order] = []
        for order in self.orders.values():
            if (
                order.status in (OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED)
                and order.expires_on is not None
                and order.expires_on < current_date_iso
            ):
                self._release_unfilled_reservation(order)
                order.status = OrderStatus.EXPIRED
                expired.append(order)
        return expired

    def _eligible_resting_orders(self, incoming: Order) -> List[Order]:
        opposite_side = OrderSide.SELL if incoming.side == OrderSide.BUY else OrderSide.BUY
        candidates = [
            o for o in self.orders.values()
            if o.order_id != incoming.order_id
            and o.ticker == incoming.ticker
            and o.exchange_id == incoming.exchange_id
            and o.side == opposite_side
            and o.order_type == OrderType.LIMIT
            and o.remaining_quantity > 0
            and o.status in (OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED)
        ]
        # Price-time priority
        if opposite_side == OrderSide.SELL:
            candidates.sort(key=lambda o: (o.limit_price or ZERO, o.timestamp_seq))
        else:
            candidates.sort(key=lambda o: (-(o.limit_price or ZERO), o.timestamp_seq))
        return candidates

    def _match_order(self, incoming: Order) -> List[TradeExecution]:
        executed: List[TradeExecution] = []
        for resting in self._eligible_resting_orders(incoming):
            if incoming.remaining_quantity <= 0:
                break
            assert resting.limit_price is not None
            if incoming.order_type == OrderType.LIMIT:
                assert incoming.limit_price is not None
                if incoming.side == OrderSide.BUY and resting.limit_price > incoming.limit_price:
                    break
                if incoming.side == OrderSide.SELL and resting.limit_price < incoming.limit_price:
                    break

            fill_qty = min(incoming.remaining_quantity, resting.remaining_quantity)
            exec_price = resting.limit_price  # maker's price (price-time priority)
            buy_order = incoming if incoming.side == OrderSide.BUY else resting
            sell_order = incoming if incoming.side == OrderSide.SELL else resting

            trade = self._settle_fill(
                buy_order=buy_order,
                sell_order=sell_order,
                quantity=fill_qty,
                execution_price=exec_price,
            )
            executed.append(trade)
        return executed

    def _settle_fill(
        self,
        *,
        buy_order: Order,
        sell_order: Order,
        quantity: int,
        execution_price: Decimal,
    ) -> TradeExecution:
        gross = q_money(execution_price * Decimal(quantity), "gross_amount")
        buyer = self.investors.investors[buy_order.investor_id]
        seller = self.investors.investors[sell_order.investor_id]
        listing = self.equities.listings[buy_order.ticker]
        exchange = self.market_structure.exchanges[buy_order.exchange_id]

        buyer_fees = self.compute_fees(
            exchange_id=exchange.exchange_id,
            broker_id=buy_order.broker_id,
            gross_amount=gross,
            side=OrderSide.BUY,
        )
        seller_fees = self.compute_fees(
            exchange_id=exchange.exchange_id,
            broker_id=sell_order.broker_id,
            gross_amount=gross,
            side=OrderSide.SELL,
        )

        # Verify seller still owns the shares (hard invariant)
        seller_pos = seller.holdings.get(buy_order.ticker)
        if not seller_pos or seller_pos.quantity < quantity:
            raise OrderValidationError(
                f"Settlement invariant failed: seller {seller.investor_id} lacks {quantity} {buy_order.ticker}"
            )

        trade_id = self._next_trade_id()
        buyer_broker_acct = self.market_structure.brokers[buy_order.broker_id].settlement_account_id
        seller_broker_acct = self.market_structure.brokers[sell_order.broker_id].settlement_account_id
        ex_acct = self.exchange_clearing_accounts.get(
            exchange.exchange_id, f"acct_ex_{exchange.code.lower()}"
        )
        reg_acct = self.regulator_fee_accounts.get(
            exchange.regulator_id, f"acct_reg_{exchange.regulator_id}"
        )

        # Execute balanced settlement transfers through the PaymentNetworkAdapter
        principal_ref = self.payment_network.settle(
            reference_id=f"{trade_id}-PRIN",
            debit_account_id=buyer.bank_account_id,
            credit_account_id=seller.bank_account_id,
            amount=gross,
            currency_code=listing.currency_code,
            memo=f"{trade_id} principal {quantity} {buy_order.ticker} @ {execution_price}",
        )
        # Buyer fees
        self.payment_network.settle(
            reference_id=f"{trade_id}-BF-BRK",
            debit_account_id=buyer.bank_account_id,
            credit_account_id=buyer_broker_acct,
            amount=buyer_fees.broker_commission,
            currency_code=listing.currency_code,
            memo=f"{trade_id} buyer broker fee",
        )
        self.payment_network.settle(
            reference_id=f"{trade_id}-BF-EX",
            debit_account_id=buyer.bank_account_id,
            credit_account_id=ex_acct,
            amount=buyer_fees.exchange_fee,
            currency_code=listing.currency_code,
            memo=f"{trade_id} buyer exchange fee",
        )
        self.payment_network.settle(
            reference_id=f"{trade_id}-BF-REG",
            debit_account_id=buyer.bank_account_id,
            credit_account_id=reg_acct,
            amount=buyer_fees.regulator_fee,
            currency_code=listing.currency_code,
            memo=f"{trade_id} buyer regulator fee",
        )
        # Seller fees & tax
        self.payment_network.settle(
            reference_id=f"{trade_id}-SF-BRK",
            debit_account_id=seller.bank_account_id,
            credit_account_id=seller_broker_acct,
            amount=seller_fees.broker_commission,
            currency_code=listing.currency_code,
            memo=f"{trade_id} seller broker fee",
        )
        self.payment_network.settle(
            reference_id=f"{trade_id}-SF-EX",
            debit_account_id=seller.bank_account_id,
            credit_account_id=ex_acct,
            amount=seller_fees.exchange_fee,
            currency_code=listing.currency_code,
            memo=f"{trade_id} seller exchange fee",
        )
        self.payment_network.settle(
            reference_id=f"{trade_id}-SF-REG",
            debit_account_id=seller.bank_account_id,
            credit_account_id=reg_acct,
            amount=seller_fees.regulator_fee,
            currency_code=listing.currency_code,
            memo=f"{trade_id} seller regulator fee",
        )
        if seller_fees.tax > ZERO:
            self.payment_network.settle(
                reference_id=f"{trade_id}-SF-TAX",
                debit_account_id=seller.bank_account_id,
                credit_account_id=self.tax_account_id,
                amount=seller_fees.tax,
                currency_code=listing.currency_code,
                memo=f"{trade_id} transaction tax",
            )

        # Update seller position & realized P&L
        realized = q_money(
            (execution_price - seller_pos.avg_cost_basis) * Decimal(quantity) - seller_fees.total,
            "realized_pnl_delta",
        )
        seller.realized_pnl = q_money(seller.realized_pnl + realized, "realized_pnl")
        seller_pos.quantity -= quantity
        seller_pos.reserved_quantity = max(0, seller_pos.reserved_quantity - quantity)

        # Update buyer position & weighted average cost basis (includes buyer fees)
        buyer_pos = buyer.holdings.get(buy_order.ticker)
        if buyer_pos is None:
            buyer_pos = HoldingPosition(ticker=buy_order.ticker, quantity=0, avg_cost_basis=ZERO)
            buyer.holdings[buy_order.ticker] = buyer_pos
        prev_cost = buyer_pos.avg_cost_basis * Decimal(buyer_pos.quantity)
        added_cost = gross + buyer_fees.total
        new_qty = buyer_pos.quantity + quantity
        buyer_pos.avg_cost_basis = q_price((prev_cost + added_cost) / Decimal(new_qty), "avg_cost_basis")
        buyer_pos.quantity = new_qty

        # Update order remaining quantities, statuses & buyer cash reservation
        buy_order.remaining_quantity -= quantity
        sell_order.remaining_quantity -= quantity
        total_buyer_outflow = q_money(gross + buyer_fees.total, "total_buyer_outflow")
        release_amt = min(buy_order.reserved_cash, total_buyer_outflow)
        buy_order.reserved_cash = q_money(buy_order.reserved_cash - release_amt, "order_reserved_cash")
        buyer.reserved_cash = q_money(max(ZERO, buyer.reserved_cash - release_amt), "buyer_reserved_cash")

        if buy_order.remaining_quantity == 0:
            if buy_order.reserved_cash > ZERO:
                buyer.reserved_cash = q_money(
                    max(ZERO, buyer.reserved_cash - buy_order.reserved_cash),
                    "buyer_reserved_cash",
                )
                buy_order.reserved_cash = ZERO
            buy_order.status = OrderStatus.FILLED
        else:
            buy_order.status = OrderStatus.PARTIALLY_FILLED

        sell_order.status = (
            OrderStatus.FILLED if sell_order.remaining_quantity == 0 else OrderStatus.PARTIALLY_FILLED
        )

        # Update last traded price
        listing.last_price = execution_price
        listing.price_history.append(format(execution_price, "f"))

        trade = TradeExecution(
            trade_id=trade_id,
            exchange_id=exchange.exchange_id,
            ticker=buy_order.ticker,
            buy_order_id=buy_order.order_id,
            sell_order_id=sell_order.order_id,
            buyer_id=buyer.investor_id,
            seller_id=seller.investor_id,
            quantity=quantity,
            execution_price=execution_price,
            gross_amount=gross,
            buyer_fees=buyer_fees,
            seller_fees=seller_fees,
            timestamp_seq=self._trade_seq,
            settlement_ref=principal_ref,
        )
        self.trades.append(trade)
        return trade

    def to_dict(self) -> Dict[str, object]:
        return {
            "orders": {k: v.to_dict() for k, v in self.orders.items()},
            "trades": [t.to_dict() for t in self.trades],
            "idempotency_index": dict(self._idempotency_index),
            "seq": self._seq,
            "trade_seq": self._trade_seq,
            "transaction_tax_rate": format(self.transaction_tax_rate, "f"),
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.orders = {
            k: Order.from_dict(v) for k, v in dict(data.get("orders", {})).items()  # type: ignore[arg-type]
        }
        self.trades = [
            TradeExecution.from_dict(t) for t in list(data.get("trades", []))  # type: ignore[arg-type]
        ]
        self._idempotency_index = dict(data.get("idempotency_index", {}))  # type: ignore[arg-type]
        self._seq = int(data.get("seq", 0))  # type: ignore[arg-type]
        self._trade_seq = int(data.get("trade_seq", 0))  # type: ignore[arg-type]
        self.transaction_tax_rate = to_decimal(
            data.get("transaction_tax_rate", "0.000500"),
            field_name="transaction_tax_rate",
        )
