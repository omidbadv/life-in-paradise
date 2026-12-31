"""Comprehensive unit & integration tests for finance_insurance_risk."""

from __future__ import annotations

import io
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from finance_insurance_risk import (
    PARADISE_PROVINCE_ID,
    SCHEMA_VERSION,
    AgentBroker,
    AgentRole,
    AssetDomainHooks,
    BankingPaymentHook,
    Branch,
    ClaimStage,
    ClaimsService,
    ClimateEcologyHook,
    CoInsuranceShare,
    DuplicateClaimError,
    EconomyHook,
    GeoRef,
    HealthInsuranceSeparationHook,
    InsuranceCLI,
    InsuranceType,
    InsuranceWorldState,
    Insurer,
    InsurerCategory,
    MedicalInsuranceDelegationError,
    NPCEconomyService,
    NPCProfile,
    PolicyStatus,
    RecordedEvent,
    ReinsuranceTreaty,
    UnderwritingService,
    allocate_co_insurance_loss,
    calculate_annual_premium,
    calculate_required_reserves,
    calculate_risk_score,
    calculate_solvency_ratio,
    dir_for_lang,
    load_delta_json,
    money,
    save_delta_json,
    simulate_catastrophe,
    t,
    to_decimal,
    validate_state,
)


def _make_world():
    banking = BankingPaymentHook(
        {
            "acct_ins_1": money("500000.00"),
            "acct_ins_2": money("400000.00"),
            "acct_reins": money("1000000.00"),
            "acct_player": money("50000.00"),
            "acct_npc_1": money("30000.00"),
            "acct_npc_biz": money("120000.00"),
        }
    )
    climate = ClimateEcologyHook()
    economy = EconomyHook(gdp_growth_rate=Decimal("0.0300"), inflation_rate=Decimal("0.0200"))
    uw = UnderwritingService(banking_hook=banking, climate_hook=climate, economy_hook=economy)

    ins1 = Insurer(
        insurer_id="ins_alpha",
        name="Alpha General Insurance",
        name_fa="بیمه عمومی آلفا",
        category=InsurerCategory.GENERAL,
        headquarters=GeoRef(province_id=PARADISE_PROVINCE_ID),
        bank_account_id="acct_ins_1",
        capital=money("300000.00"),
        reserves=money("200000.00"),
        service_quality=Decimal("0.8500"),
        price_multiplier=Decimal("1.0000"),
    )
    ins2 = Insurer(
        insurer_id="ins_beta",
        name="Beta Commercial & Specialty",
        name_fa="بیمه تجاری و تخصصی بتا",
        category=InsurerCategory.COMMERCIAL,
        headquarters=GeoRef(province_id="province_12", state_id="state_34"),
        bank_account_id="acct_ins_2",
        capital=money("250000.00"),
        reserves=money("150000.00"),
        service_quality=Decimal("0.9200"),
        price_multiplier=Decimal("1.0800"),
    )
    reins = Insurer(
        insurer_id="ins_reins_pool",
        name="Paradise Reinsurance Syndicate",
        name_fa="سندیکای بیمه اتکایی بهشت",
        category=InsurerCategory.SPECIALTY,
        headquarters=GeoRef(province_id=PARADISE_PROVINCE_ID),
        bank_account_id="acct_reins",
        capital=money("600000.00"),
        reserves=money("400000.00"),
        service_quality=Decimal("0.9000"),
    )
    uw.register_insurer(ins1)
    uw.register_insurer(ins2)
    uw.register_insurer(reins)
    uw.add_branch(
        "ins_alpha",
        Branch(
            branch_id="br_p1",
            insurer_id="ins_alpha",
            name="Central Paradise Branch",
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
        ),
    )
    uw.register_staff(
        AgentBroker(
            staff_id="ag_001",
            name="Aria Karim",
            role=AgentRole.AGENT,
            insurer_id="ins_alpha",
            branch_id="br_p1",
            license_number="LIC-AG-001",
            commission_rate=Decimal("0.0800"),
        )
    )
    claims = ClaimsService(insurers=uw.insurers, policies=uw.policies, banking_hook=banking)
    npc_eco = NPCEconomyService(underwriting=uw, economy_hook=economy)
    return banking, climate, economy, uw, claims, npc_eco


class TestFinanceInsuranceRisk(unittest.TestCase):
    def test_strict_decimal_rejects_float(self):
        with self.assertRaises(TypeError):
            to_decimal(100.5, field_name="premium")
        self.assertEqual(money("123.456"), Decimal("123.46"))

    def test_geography_hierarchy_500_provinces_states_and_paradise(self):
        g_paradise = GeoRef(province_id=PARADISE_PROVINCE_ID)
        g_edge = GeoRef(province_id="province_500", state_id="state_500")
        self.assertEqual(g_paradise.key(), "paradise_province")
        self.assertEqual(g_edge.key(), "province_500:state_500")
        with self.assertRaises(ValueError):
            GeoRef(province_id="province_501")
        with self.assertRaises(ValueError):
            GeoRef(province_id="province_1", state_id="state_501")

    def test_health_insurance_strictly_excluded_with_redirect(self):
        hook = HealthInsuranceSeparationHook()
        with self.assertRaises(MedicalInsuranceDelegationError):
            hook.validate_non_medical("health_insurance")
        with self.assertRaises(MedicalInsuranceDelegationError):
            hook.validate_non_medical("medical")
        redirect = hook.redirect_payload("medical", "player_1")
        self.assertTrue(redirect["redirected"])
        self.assertIn("healthcare_network", redirect["target_modules"])
        self.assertIn("health_wellbeing", redirect["target_modules"])

        _, _, _, uw, _, _ = _make_world()
        with self.assertRaises(MedicalInsuranceDelegationError):
            uw.purchase_policy(
                owner_id="p1",
                owner_bank_account_id="acct_player",
                insurer_id="ins_alpha",
                asset_id="self",
                insurance_type="health",
                geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
                coverage_amount=money("10000.00"),
            )

    def test_all_ten_non_medical_types_present(self):
        self.assertEqual(len(list(InsuranceType)), 10)

    def test_policy_purchase_modify_renew_cancel_and_banking_hooks(self):
        banking, _, _, uw, _, _ = _make_world()
        before_player = banking.get_balance("acct_player")
        before_ins = banking.get_balance("acct_ins_1")

        policy = uw.purchase_policy(
            owner_id="player_1",
            owner_bank_account_id="acct_player",
            insurer_id="ins_alpha",
            asset_id="car_001",
            insurance_type=InsuranceType.AUTO_VEHICLE,
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
            coverage_amount=money("20000.00"),
            deductible=money("1000.00"),
            start_date="2026-01-01",
            agent_id="ag_001",
        )
        self.assertEqual(banking.get_balance("acct_player"), money(before_player - policy.annual_premium))
        self.assertEqual(banking.get_balance("acct_ins_1"), money(before_ins + policy.annual_premium))

        # Modify policy
        modified = uw.modify_policy(policy.policy_id, coverage_amount=money("25000.00"))
        self.assertEqual(modified.coverage_amount, money("25000.00"))

        # Notification check within 30 days
        notices = uw.get_notifications(as_of_date="2026-12-20", window_days=30, lang="en")
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["level"], "polite")

        # Renew policy
        renewed = uw.renew_policy(policy.policy_id, renewal_date="2027-01-01")
        self.assertEqual(renewed.start_date, "2027-01-01")
        self.assertEqual(renewed.status, PolicyStatus.ACTIVE)

        # Cancel policy mid-term with pro-rata refund
        bal_before_cancel = banking.get_balance("acct_player")
        cancelled, refund = uw.cancel_policy(policy.policy_id, cancel_date="2027-07-02")
        self.assertEqual(cancelled.status, PolicyStatus.CANCELLED)
        self.assertGreater(refund, Decimal("0.00"))
        self.assertEqual(banking.get_balance("acct_player"), money(bal_before_cancel + refund))

    def test_claim_workflow_approval_payout_and_duplicate_prevention(self):
        banking, _, _, uw, claims, _ = _make_world()
        policy = uw.purchase_policy(
            owner_id="player_1",
            owner_bank_account_id="acct_player",
            insurer_id="ins_alpha",
            asset_id="house_101",
            insurance_type=InsuranceType.BUILDING_REAL_ESTATE,
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
            coverage_amount=money("100000.00"),
            liability_cap=money("8000.00"),
            deductible=money("500.00"),
            start_date="2026-01-01",
        )
        ev = claims.record_event(
            RecordedEvent(
                event_id="evt_fire_01",
                event_type="fire",
                asset_id="house_101",
                occurred_on="2026-03-10",
                geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
                estimated_loss=money("12000.00"),
                verified=True,
            )
        )
        claim = claims.file_claim(
            policy_id=policy.policy_id,
            event_id=ev.event_id,
            requested_amount=money("12000.00"),
            claimant_id="player_1",
        )
        # Duplicate filing blocked
        with self.assertRaises(DuplicateClaimError):
            claims.file_claim(
                policy_id=policy.policy_id,
                event_id=ev.event_id,
                requested_amount=money("12000.00"),
                claimant_id="player_1",
            )

        reviewed = claims.verify_and_review(claim.claim_id)
        self.assertEqual(reviewed.stage, ClaimStage.APPROVED)
        # Capped at liability_cap (8000.00) even though loss minus deductible is 11500.00
        self.assertEqual(reviewed.approved_amount, money("8000.00"))

        player_before = banking.get_balance("acct_player")
        ins_before = banking.get_balance("acct_ins_1")
        paid = claims.settle_payout(claim.claim_id)
        self.assertEqual(paid.stage, ClaimStage.PAID)
        self.assertEqual(paid.payout_amount, money("8000.00"))
        self.assertEqual(banking.get_balance("acct_player"), money(player_before + Decimal("8000.00")))
        self.assertEqual(banking.get_balance("acct_ins_1"), money(ins_before - Decimal("8000.00")))
        self.assertGreaterEqual(len(paid.audit_history), 4)

        # Duplicate payout strictly blocked
        with self.assertRaises(DuplicateClaimError):
            claims.settle_payout(claim.claim_id)

    def test_claim_rejection_with_reason_and_appeal_reconsideration(self):
        _, _, _, uw, claims, _ = _make_world()
        policy = uw.purchase_policy(
            owner_id="player_1",
            owner_bank_account_id="acct_player",
            insurer_id="ins_alpha",
            asset_id="car_002",
            insurance_type=InsuranceType.AUTO_VEHICLE,
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
            coverage_amount=money("30000.00"),
            deductible=money("1000.00"),
            start_date="2026-01-01",
        )
        ev = claims.record_event(
            RecordedEvent(
                event_id="evt_excl_01",
                event_type="collision",
                asset_id="car_002",
                occurred_on="2026-04-01",
                geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
                estimated_loss=money("5000.00"),
                exclusion_code="UNLICENSED_DRIVER",
                verified=True,
            )
        )
        claim = claims.file_claim(
            policy_id=policy.policy_id,
            event_id=ev.event_id,
            requested_amount=money("5000.00"),
            claimant_id="player_1",
        )
        rejected = claims.verify_and_review(claim.claim_id)
        self.assertEqual(rejected.stage, ClaimStage.REJECTED)
        self.assertIn("UNLICENSED_DRIVER", rejected.decision_reason)

        # Appeal & reconsider
        appealed = claims.appeal_claim(
            claim.claim_id,
            appeal_reason="Driver actually held a valid temporary permit",
            claimant_id="player_1",
        )
        self.assertEqual(appealed.stage, ClaimStage.APPEALED)
        approved = claims.reconsider_appeal(
            claim.claim_id,
            approve=True,
            approved_amount=money("4000.00"),
            reason="Permit verified on appeal",
        )
        self.assertEqual(approved.stage, ClaimStage.APPROVED)
        self.assertEqual(approved.approved_amount, money("4000.00"))

    def test_premium_reserves_solvency_and_catastrophe_reinsurance(self):
        _, climate, economy, uw, _, _ = _make_world()
        geo = GeoRef(province_id="province_50", state_id="state_10")
        climate.set_hazard(geo, Decimal("1.4000"))

        p1 = uw.purchase_policy(
            owner_id="biz_1",
            owner_bank_account_id="acct_npc_biz",
            insurer_id="ins_alpha",
            asset_id="plant_50",
            insurance_type=InsuranceType.INDUSTRIAL_EQUIPMENT,
            geo=geo,
            coverage_amount=money("400000.00"),
            liability_cap=money("400000.00"),
            deductible=money("5000.00"),
        )
        p1.co_insurance = [
            CoInsuranceShare("ins_alpha", Decimal("0.7000")),
            CoInsuranceShare("ins_beta", Decimal("0.3000")),
        ]
        split = allocate_co_insurance_loss(money("100000.00"), p1)
        self.assertEqual(split["ins_alpha"], money("70000.00"))
        self.assertEqual(split["ins_beta"], money("30000.00"))

        score = calculate_risk_score(
            insurance_type=InsuranceType.INDUSTRIAL_EQUIPMENT,
            geo=geo,
            claims_history_count=2,
            climate_hook=climate,
            economy_hook=economy,
        )
        self.assertGreater(score, Decimal("1.5000"))

        prem = calculate_annual_premium(
            insurance_type=InsuranceType.INDUSTRIAL_EQUIPMENT,
            coverage_amount=money("100000.00"),
            deductible=money("5000.00"),
            risk_score=score,
        )
        self.assertIsInstance(prem, Decimal)
        self.assertGreater(prem, Decimal("0.00"))

        ins_alpha = uw.insurers["ins_alpha"]
        req_res = calculate_required_reserves(ins_alpha, list(uw.policies.values()))
        solv_before = calculate_solvency_ratio(ins_alpha, list(uw.policies.values()))
        self.assertGreater(req_res, Decimal("0.00"))
        self.assertGreater(solv_before, Decimal("0.00"))

        treaty = ReinsuranceTreaty(
            treaty_id="tr_cat_01",
            ceding_insurer_id="ins_alpha",
            pool_insurer_ids=["ins_reins_pool"],
            retention_limit=money("50000.00"),
            ceded_share=Decimal("0.8000"),
            treaty_cap=money("500000.00"),
        )
        report = simulate_catastrophe(
            event_id="cat_quake_2026",
            geo=geo,
            hazard_type="earthquake",
            loss_severity_ratio=Decimal("0.6000"),
            insurers=uw.insurers,
            policies=uw.policies,
            treaties=[treaty],
            climate_hook=climate,
        )
        self.assertEqual(report.gross_loss, money("240000.00"))
        self.assertGreater(report.reinsured_loss, Decimal("0.00"))
        self.assertGreater(report.repricing_multiplier, Decimal("1.0000"))
        self.assertEqual(report.reinsured_loss + report.net_loss, report.gross_loss)

    def test_insurer_merger_expansion_and_bankruptcy(self):
        _, _, economy, uw, _, _ = _make_world()
        merged = uw.merge_insurers("ins_alpha", "ins_beta")
        self.assertFalse(uw.insurers["ins_beta"].active)
        self.assertEqual(uw.insurers["ins_beta"].merged_into, "ins_alpha")
        self.assertGreater(merged.capital, money("300000.00"))

        ok = uw.expand_insurer(
            "ins_alpha",
            Branch("br_new", "ins_alpha", "North Branch", GeoRef(province_id="province_5")),
            money("10000.00"),
        )
        self.assertTrue(ok)

        economy.gdp_growth_rate = Decimal("-0.0200")
        blocked = uw.expand_insurer(
            "ins_alpha",
            Branch("br_rec", "ins_alpha", "Recession Branch", GeoRef(province_id="province_6")),
            money("10000.00"),
        )
        self.assertFalse(blocked)

    def test_npc_decisions_jobs_and_asset_domain_hooks(self):
        _, _, _, uw, _, npc_eco = _make_world()
        npc_hh = NPCProfile(
            npc_id="npc_1",
            name="Sara",
            kind="household",
            annual_income=money("45000.00"),
            asset_id="veh_npc_1",
            asset_value=money("15000.00"),
            insurance_type=InsuranceType.AUTO_VEHICLE,
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
            bank_account_id="acct_npc_1",
        )
        dec = npc_eco.decide_and_purchase(npc_hh)
        self.assertTrue(dec.purchased)
        self.assertIsNotNone(dec.policy_id)

        hooks = AssetDomainHooks()
        veh_ev = hooks.verify_vehicle_sale("veh_npc_1", "npc_1", list(uw.policies.values()))
        self.assertTrue(veh_ev.verified)
        re_ev = hooks.verify_real_estate_closing("house_uninsured", "npc_1", list(uw.policies.values()))
        self.assertFalse(re_ev.verified)
        fr_ev = hooks.verify_freight_dispatch("cargo_uninsured", "npc_1", list(uw.policies.values()))
        self.assertFalse(fr_ev.verified)

        roles_fa = npc_eco.list_job_roles("fa")
        self.assertEqual(len(roles_fa), 5)
        self.assertTrue(any(r["role"] == "claims_adjuster" for r in roles_fa))

    def test_delta_json_save_load_roundtrip_and_validation(self):
        _, _, _, uw, claims, _ = _make_world()
        base_state = InsuranceWorldState(
            schema_version=SCHEMA_VERSION,
            insurers=uw.insurers,
            staff=uw.staff,
            policies=uw.policies,
            events=claims.events,
            claims=claims.claims,
        )
        base_copy = InsuranceWorldState.from_dict(base_state.to_dict())

        # Mutate live state: purchase policy & file/pay claim
        pol = uw.purchase_policy(
            owner_id="player_1",
            owner_bank_account_id="acct_player",
            insurer_id="ins_alpha",
            asset_id="cargo_77",
            insurance_type=InsuranceType.CARGO_FREIGHT,
            geo=GeoRef(province_id="province_77", state_id="state_7"),
            coverage_amount=money("25000.00"),
            deductible=money("500.00"),
        )
        ev = claims.record_event(
            RecordedEvent(
                event_id="evt_cargo_77",
                event_type="theft",
                asset_id="cargo_77",
                occurred_on="2026-05-01",
                geo=GeoRef(province_id="province_77", state_id="state_7"),
                estimated_loss=money("5000.00"),
            )
        )
        clm = claims.file_claim(
            policy_id=pol.policy_id,
            event_id=ev.event_id,
            requested_amount=money("5000.00"),
            claimant_id="player_1",
        )
        claims.verify_and_review(clm.claim_id)
        claims.settle_payout(clm.claim_id)

        updated_state = InsuranceWorldState(
            schema_version=SCHEMA_VERSION,
            insurers=uw.insurers,
            staff=uw.staff,
            policies=uw.policies,
            events=claims.events,
            claims=claims.claims,
        )
        self.assertEqual(validate_state(updated_state), [])

        with tempfile.TemporaryDirectory() as td:
            delta_path = Path(td) / "delta.json"
            save_delta_json(delta_path, base_copy, updated_state)
            restored = load_delta_json(delta_path, base_copy)
            self.assertEqual(restored.schema_version, SCHEMA_VERSION)
            self.assertEqual(restored.to_dict(), updated_state.to_dict())
            self.assertEqual(validate_state(restored), [])

    def test_bilingual_fa_en_and_accessible_cli_flow(self):
        self.assertEqual(dir_for_lang("en"), "ltr")
        self.assertEqual(dir_for_lang("fa"), "rtl")
        self.assertIn("بیمه", t("app_title", "fa"))
        self.assertIn("Insurance", t("app_title", "en"))

        _, _, _, uw, claims, npc_eco = _make_world()
        inputs = iter(["1", "2", "6", "8", "1", "7", "0"])
        buf = io.StringIO()
        cli = InsuranceCLI(
            underwriting=uw,
            claims=claims,
            npc_economy=npc_eco,
            lang="en",
            is_blind=False,  # sighted default
            input_fn=lambda _p: next(inputs),
            output_stream=buf,
        )
        rc = cli.run()
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn('dir="ltr"', out)
        self.assertIn('dir="rtl"', out)
        self.assertIn('aria-live="polite"', out)
        self.assertIn('aria-live="assertive"', out)
        self.assertIn("بیمه عمومی آلفا", out)


if __name__ == "__main__":
    unittest.main()
