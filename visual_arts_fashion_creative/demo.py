"""Section H: Runnable end-to-end active Creative Civilization demo.

All artworks, auction houses, fashion brands, workshops, design firms, and
recipes are strictly fictional / in-world.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .art_market import CollectorNPC
from .creative_design import DesignContract, DesignDiscipline, DesignFirm
from .culinary_arts import ChefNPC, FictionalRecipe, SpecialtyRestaurant
from .fashion import AdContract, FashionHouse, Garment, RunwayShow
from .handicrafts import CraftItem, CraftType, CraftWorkshop
from .i18n import announce
from .models import CharacterProfile, dec_str
from .museums_galleries import GalleryType, MuseumType
from .state import CreativeCivilizationState
from .visual_arts import ArtistProfile, ArtistRole


def build_demo_state(lang: str = "en") -> CreativeCivilizationState:
    """Build a populated Creative Civilization state ready for demo or CLI."""
    player = CharacterProfile(
        character_id="player_01",
        name="Darya Moradi",
        is_blind=False,  # sighted by default
        language=lang,
        cash_balance=Decimal("8500.00"),
        biography="Patron and independent creative explorer in Meridian Harbor.",
    )
    state = CreativeCivilizationState(language=lang, player=player)

    # A. Visual Arts — register fictional painter
    painter = ArtistProfile(
        artist_id="artist_01",
        name="Soren Kaveh",
        role=ArtistRole.PAINTER,
        style="Luminous Coastal Abstractions",
        skill=68.0,
        reputation=52.0,
    )
    painter.train("Meridian Pigment Atelier", hours=20, tuition=Decimal("240.00"))
    state.visual_arts.register_artist(painter)
    artwork = state.visual_arts.create_artwork(
        artist_id="artist_01",
        artwork_id="art_001",
        title="Saffron Tide Over North Pier",
        medium="Oil and mineral glaze on linen",
        description="Layered amber horizon lines reflecting calm evening tides.",
        year_created=2042,
    )

    # B. Museums & Galleries — register fictional museum + gallery
    museum = state.museums_galleries.register_museum(
        venue_id="mus_art_01",
        name="Meridian Hall of Living Arts",
        museum_type=MuseumType.ART,
        guide_text="Bilingual audio-described galleries spanning four fictional eras.",
        ticket_price=Decimal("18.50"),
    )
    gallery = state.museums_galleries.register_gallery(
        venue_id="gal_paint_01",
        name="Cobalt Lantern Gallery",
        gallery_type=GalleryType.PAINTING,
        guide_text="Tactile route map with spacious quiet viewing rooms.",
        ticket_price=Decimal("12.00"),
    )
    gallery.exhibit_artwork(artwork)
    gallery.sell_tickets(14)
    state.museums_galleries.host_opening_event(
        event_id="evt_open_01",
        venue_id=gallery.venue_id,
        title="First Light Opening Night",
        date_label="2042-05-12",
        ticket_price=Decimal("25.00"),
        attendees=40,
    )
    museum.archive_artwork(artwork, condition_note="Mint, climate-controlled")

    # C. Art Market — collector, auction, valuation, insurance
    collector = CollectorNPC(
        collector_id="col_01",
        name="Nadia Rostami",
        budget=Decimal("15000.00"),
        preferred_styles=["Luminous Coastal Abstractions"],
    )
    state.art_market.register_collector(collector)
    listing = state.art_market.create_auction(
        auction_id="auc_001",
        house_name="Boreal Meridian Auction House",
        artwork=artwork,
        reserve_price=Decimal("2000.00"),
    )
    state.art_market.place_bid(listing.auction_id, collector.collector_id, Decimal("3200.00"))
    state.art_market.close_auction(listing.auction_id, artwork, painter, year=2042)
    state.art_market.insure_artwork("pol_001", artwork, collector.collector_id, painter)

    # D. Fashion & Apparel — fictional house, seasonal line, runway, non-visual design & shopping
    house = FashionHouse(
        house_id="fh_01",
        brand_name="Atelier Nava",
        lead_designer="Leila Azar",
        specialty="Structured botanical tailoring",
        manufacturer_name="Sunloom Apparel Works",
        store_name="Nava Courtyard Boutique",
        tailor_shop_name="Nava Bespoke Tailor",
    )
    state.fashion.register_house(house)
    coat = Garment(
        garment_id="gar_001",
        name="Mistral Linen Overcoat",
        brand_name=house.brand_name,
        category="coat",
        season="Autumn",
        fabric="Heavyweight brushed linen",
        texture_desc="soft woven matte finish with smooth cupro lining",
        color_name="Deep Slate Teal",
        fit_desc="relaxed straight cut falling below the knee",
        care_instructions="Dry clean or cool steam",
        sizes_available=["S", "M", "L", "XL"],
        price=Decimal("265.00"),
        stock=12,
        designed_by="Leila Azar",
    )
    state.fashion.manufacture_garment(house.house_id, coat, units=12)
    state.fashion.sign_ad_contract(
        AdContract(
            contract_id="ad_001",
            house_id=house.house_id,
            brand_partner="Boreal Transit Rail",
            fee=Decimal("4200.00"),
            campaign_name="Autumn Horizon Campaign",
        )
    )
    state.fashion.host_runway_show(
        RunwayShow(
            show_id="run_001",
            title="Echoes of Autumn",
            house_id=house.house_id,
            season="Autumn",
            npc_models=["Tala Shirazi", "Farhad Noor"],
            npc_photographers=["Mina Bahram"],
            garment_ids=[coat.garment_id],
            ticket_revenue=Decimal("3100.00"),
            expo_booth_fee=Decimal("600.00"),
        )
    )
    state.fashion.player_design_custom_garment(
        garment_id="gar_custom_001",
        house_id=house.house_id,
        designer_name=player.name,
        name="Harbor Breeze Tunic",
        category="tunic",
        fabric="Organic combed cotton",
        texture_desc="breathable smooth weave with ribbed cuffs",
        color_name="Warm Sand",
        fit_desc="easy tailored shoulder with side slits",
        size="M",
        unit_price=Decimal("138.00"),
        lang=lang,
    )
    state.fashion.player_purchase_garment(
        garment_id="gar_custom_001",
        buyer_name=player.name,
        size="M",
        quantity=1,
        lang=lang,
    )

    # E. Handicrafts — workshop, raw materials, export hook
    workshop = CraftWorkshop(
        workshop_id="ws_pottery_01",
        name="Kiln of Seven Winds",
        craft_type=CraftType.POTTERY,
        master_artisan="Omid Farrokhi",
        skill_level=74.0,
    )
    workshop.buy_materials("river_clay", 40, Decimal("4.50"))
    workshop.buy_materials("turquoise_glaze", 40, Decimal("6.25"))
    state.handicrafts.register_workshop(workshop)
    vase = CraftItem(
        item_id="hc_001",
        name="Starlight Glazed Amphora",
        craft_type=CraftType.POTTERY,
        workshop_id=workshop.workshop_id,
        materials_used=["river_clay", "turquoise_glaze"],
        unit_cost=Decimal("22.00"),
        unit_price=Decimal("95.00"),
        description="Hand-thrown ceramic vessel with rippled cobalt rim.",
    )
    state.handicrafts.produce_item(vase, quantity=10)
    state.handicrafts.export_item(
        shipment_id="exp_001",
        item_id=vase.item_id,
        quantity=4,
        destination_region="North Archipelago Trade Zone",
    )

    # F. Creative Design — commercial interior contract
    firm = DesignFirm(
        firm_id="firm_01",
        name="Kite & Plumb Studio",
        lead_designer="Saba Karimi",
        disciplines=[DesignDiscipline.INTERIOR, DesignDiscipline.FURNITURE, DesignDiscipline.BRAND_IDENTITY],
        reputation=66.0,
    )
    state.creative_design.register_firm(firm)
    contract = DesignContract(
        contract_id="dc_001",
        firm_id=firm.firm_id,
        client_name="Harbor Library Cooperative",
        discipline=DesignDiscipline.INTERIOR,
        project_name="Acoustic Reading Atrium",
        contract_fee=Decimal("6400.00"),
        estimated_build_cost=Decimal("42000.00"),
    )
    state.creative_design.create_contract(contract)
    state.creative_design.complete_contract(contract.contract_id)

    # G. Culinary Arts — chef, fictional recipe, specialty restaurant P&L
    chef = ChefNPC(
        chef_id="chef_01",
        name="Kian Mehr",
        specialty_cuisine="Coastal Meridian Fusion",
        skill=72.0,
        reputation=60.0,
    )
    chef.complete_culinary_school("Meridian Hearth Conservatory")
    state.culinary_arts.register_chef(chef)
    recipe = FictionalRecipe(
        recipe_id="rec_001",
        name="Saffron-Smoked Lagoon Rice",
        regional_cuisine="Coastal Meridian",
        ingredients=["aged rice", "saffron mist", "roasted pistachio", "citrus peel"],
        ingredient_cost=Decimal("8.40"),
        menu_price=Decimal("29.00"),
        is_artisanal=True,
        description="Fragrant steamed grain finished with smoked citrus butter.",
    )
    state.culinary_arts.register_recipe(recipe)
    rest = SpecialtyRestaurant(
        restaurant_id="rest_01",
        name="Salt & Ember Table",
        head_chef_id=chef.chef_id,
        regional_cuisine="Coastal Meridian",
        menu_recipe_ids=[recipe.recipe_id],
    )
    state.culinary_arts.register_restaurant(rest)
    state.culinary_arts.record_operating_expense(rest.restaurant_id, Decimal("180.00"), "kitchen gas and utilities")
    state.culinary_arts.serve_order(rest.restaurant_id, recipe.recipe_id, quantity=18, rating=4.8)
    state.culinary_arts.run_cooking_competition(
        "Autumn Hearth Open", [chef.chef_id], Decimal("1500.00")
    )

    return state


def run_demo(lang: str = "en") -> Dict[str, Any]:
    """Execute the full active creative market demo and return structured summary."""
    state = build_demo_state(lang=lang)
    painter = state.visual_arts.artists["artist_01"]
    artwork = state.visual_arts.artworks["art_001"]
    house = state.fashion.houses["fh_01"]
    rest = state.culinary_arts.restaurants["rest_01"]
    valuation = state.art_market.evaluate_artwork(artwork, painter)

    summary = {
        "schema_version": state.schema_version,
        "player_is_blind": state.player.is_blind,
        "artwork_title": artwork.title,
        "artwork_owner": artwork.owner_id,
        "artwork_valuation": dec_str(valuation),
        "artist_income": dec_str(painter.total_income),
        "gallery_ticket_revenue": dec_str(state.museums_galleries.total_ticket_revenue()),
        "fashion_house_revenue": dec_str(house.revenue),
        "handicraft_export_revenue": dec_str(state.handicrafts.total_export_revenue()),
        "design_firm_revenue": dec_str(state.creative_design.total_revenue()),
        "restaurant_revenue": dec_str(rest.revenue),
        "restaurant_expenses": dec_str(rest.expenses),
        "restaurant_net_profit": dec_str(rest.net_profit),
        "cultural_adapter_events": len(state.adapters.cultural_infrastructure.events),
        "arch_adapter_events": len(state.adapters.architecture_interior_home.events),
        "trade_adapter_events": len(state.adapters.global_trade_customs.events),
        "announcement": announce(
            "auction_won",
            lang=lang,
            aria_live="polite",
            title=artwork.title,
            buyer=artwork.owner_id,
            price="3200.00",
        ).format_cli(),
    }
    return summary


if __name__ == "__main__":
    result = run_demo("en")
    for k, v in result.items():
        print(f"{k}: {v}")
