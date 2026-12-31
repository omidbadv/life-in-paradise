"""Comprehensive unit & integration tests for Package 05: visual_arts_fashion_creative."""

from __future__ import annotations

from decimal import Decimal
import unittest

from visual_arts_fashion_creative import (
    SCHEMA_VERSION,
    AdContract,
    ArtistProfile,
    ArtistRole,
    ArtMarketSystem,
    CharacterProfile,
    ChefNPC,
    CollectorNPC,
    CraftItem,
    CraftType,
    CraftWorkshop,
    CreativeAdapters,
    CreativeCivilizationState,
    CreativeDesignSystem,
    CulinaryArtsSystem,
    DesignContract,
    DesignDiscipline,
    DesignFirm,
    FashionHouse,
    FashionSystem,
    FictionalRecipe,
    GalleryType,
    Garment,
    HandicraftsSystem,
    MuseumsAndGalleriesSystem,
    MuseumType,
    RunwayShow,
    SpecialtyRestaurant,
    VisualArtsSystem,
    announce,
    text_direction,
)
from visual_arts_fashion_creative.cli import run_cli
from visual_arts_fashion_creative.demo import build_demo_state, run_demo


class TestVisualArtsFashionCreative(unittest.TestCase):
    """Covers Sections A–H, Decimal accuracy, delta JSON, i18n/ARIA, and is_blind=False."""

    def test_section_a_all_seven_artist_roles_and_commissions(self) -> None:
        self.assertEqual(len(ArtistRole), 7)
        sys = VisualArtsSystem()
        for idx, role in enumerate(ArtistRole, start=1):
            artist = ArtistProfile(
                artist_id=f"art_{idx}",
                name=f"Artist {idx}",
                role=role,
                style=f"Style {idx}",
                skill=50.0,
                reputation=30.0,
            )
            self.assertFalse(artist.is_blind)
            artist.train("Foundations Studio", hours=10, tuition=Decimal("100.00"))
            sys.register_artist(artist)
            self.assertEqual(len(sys.list_by_role(role)), 1)

        commission = sys.create_commission(
            commission_id="com_01",
            artist_id="art_1",
            client_id="client_01",
            title="Amber Horizon Mural",
            style="Modernist Wash",
            fee=Decimal("1250.50"),
        )
        artwork = sys.complete_commission(
            commission_id=commission.commission_id,
            artwork_id="work_com_01",
            medium="Acrylic on plaster",
            description="Wide mural inspired by quiet harbor dawns.",
            year_created=2042,
        )
        self.assertEqual(artwork.owner_id, "client_01")
        self.assertEqual(sys.artists["art_1"].total_income, Decimal("1250.50"))
        self.assertEqual(sys.commissions["com_01"].status, "completed")

    def test_section_b_seven_museums_five_galleries_tickets_tours(self) -> None:
        self.assertEqual(len(MuseumType), 7)
        self.assertEqual(len(GalleryType), 5)

        adapters = CreativeAdapters()
        mg = MuseumsAndGalleriesSystem(cultural_adapter=adapters.cultural_infrastructure)
        for idx, mtype in enumerate(MuseumType, start=1):
            venue = mg.register_museum(
                venue_id=f"mus_{idx}",
                name=f"Museum {mtype.value}",
                museum_type=mtype,
                guide_text="Accessible guided route.",
                ticket_price=Decimal("15.00"),
            )
            sale = venue.sell_tickets(2)
            self.assertEqual(sale, Decimal("30.00"))

        for idx, gtype in enumerate(GalleryType, start=1):
            mg.register_gallery(
                venue_id=f"gal_{idx}",
                name=f"Gallery {gtype.value}",
                gallery_type=gtype,
                guide_text="Text-first exhibition cards.",
                ticket_price=Decimal("10.00"),
            )

        tour = mg.schedule_guided_tour(
            tour_id="tour_01",
            venue_id="mus_1",
            guide_name="Sara Nouri",
            title="Origins Tour",
            language="fa",
            ticket_price=Decimal("22.50"),
            capacity=15,
        )
        tour_rev = mg.book_tour(tour.tour_id, guests=4)
        self.assertEqual(tour_rev, Decimal("90.00"))

        event = mg.host_opening_event(
            event_id="evt_01",
            venue_id="gal_1",
            title="Lantern Vernissage",
            date_label="2042-06-01",
            ticket_price=Decimal("25.00"),
            attendees=10,
        )
        self.assertEqual(event.revenue, Decimal("250.00"))
        self.assertEqual(mg.total_ticket_revenue(), Decimal("550.00"))
        self.assertEqual(len(adapters.cultural_infrastructure.events), 13)

    def test_section_c_art_market_auction_provenance_resale_insurance(self) -> None:
        va = VisualArtsSystem()
        artist = ArtistProfile(
            artist_id="a1",
            name="Peyman Darvish",
            role=ArtistRole.SCULPTOR,
            style="Minimalist Bronze",
            skill=75.0,
            reputation=60.0,
        )
        va.register_artist(artist)
        art = va.create_artwork(
            artist_id="a1",
            artwork_id="scu_01",
            title="Spiral of Quiet Wind",
            medium="Cast bronze",
            description="Smooth curved tabletop sculpture.",
            year_created=2041,
        )

        market = ArtMarketSystem()
        c1 = CollectorNPC("c1", "Mina Tabrizi", Decimal("12000.00"), ["Minimalist Bronze"])
        c2 = CollectorNPC("c2", "Arash Zandi", Decimal("18000.00"), ["Minimalist Bronze"])
        market.register_collector(c1)
        market.register_collector(c2)

        auction = market.create_auction("auc_1", "Solstice Fictional House", art, Decimal("1500.00"))
        market.place_bid(auction.auction_id, c1.collector_id, Decimal("2500.00"))
        result = market.close_auction(auction.auction_id, art, artist, year=2042)
        self.assertEqual(result["status"], "sold")
        self.assertEqual(art.owner_id, "c1")
        self.assertEqual(artist.total_income, Decimal("2250.00"))

        resale = market.direct_sale(art, c2.collector_id, Decimal("4000.00"), year=2043, artist=artist)
        self.assertEqual(resale["type"], "secondary_resale")
        self.assertEqual(Decimal(resale["artist_royalty"]), Decimal("320.00"))
        self.assertEqual(art.owner_id, "c2")
        self.assertEqual(len(art.provenance), 3)

        policy = market.insure_artwork("pol_1", art, c2.collector_id, artist)
        self.assertGreater(policy.insured_value, Decimal("0.00"))
        self.assertGreater(policy.annual_premium, Decimal("0.00"))
        self.assertIsInstance(policy.annual_premium, Decimal)

    def test_section_d_fashion_and_non_visual_design_shopping(self) -> None:
        fs = FashionSystem()
        house = FashionHouse(
            house_id="fh1",
            brand_name="Maison Laleh",
            lead_designer="Negin Sharifi",
            specialty="Tailored outerwear",
            manufacturer_name="LoomCraft Co.",
            store_name="Laleh Atelier Store",
            tailor_shop_name="Laleh Tailor",
        )
        fs.register_house(house)
        coat = Garment(
            garment_id="g1",
            name="Cedar Wool Coat",
            brand_name="Maison Laleh",
            category="coat",
            season="Winter",
            fabric="Brushed wool",
            texture_desc="thick warm twill",
            color_name="Deep Cedar",
            fit_desc="structured knee-length",
            care_instructions="Dry clean only",
            sizes_available=["M", "L"],
            price=Decimal("320.00"),
            stock=5,
        )
        fs.manufacture_garment("fh1", coat, units=5)
        fs.sign_ad_contract(AdContract("ad1", "fh1", "Meridian Air", Decimal("1500.00"), "Winter Flight"))
        show = RunwayShow(
            show_id="r1",
            title="Winter Loom",
            house_id="fh1",
            season="Winter",
            npc_models=["Laleh", "Kamran"],
            npc_photographers=["Hoda"],
            garment_ids=["g1"],
            ticket_revenue=Decimal("2000.00"),
            expo_booth_fee=Decimal("500.00"),
        )
        fs.host_runway_show(show)
        self.assertIn("Cedar Wool Coat", show.narrate(fs.garments, "en"))
        self.assertIn("Cedar Wool Coat", show.narrate(fs.garments, "fa"))

        designed = fs.player_design_custom_garment(
            garment_id="g_custom",
            house_id="fh1",
            designer_name="Darya",
            name="Quiet Linen Tunic",
            category="tunic",
            fabric="Organic linen",
            texture_desc="airy smooth weave",
            color_name="Oatmeal",
            fit_desc="relaxed shoulder",
            size="M",
            unit_price=Decimal("120.00"),
            lang="fa",
        )
        self.assertEqual(designed["announcement"].direction, "rtl")
        self.assertEqual(designed["announcement"].aria_live, "polite")

        purchase = fs.player_purchase_garment("g_custom", "Darya", "M", quantity=1, lang="en")
        self.assertEqual(purchase["total"], Decimal("120.00"))
        self.assertEqual(purchase["announcement"].aria_live, "assertive")
        self.assertEqual(house.revenue, Decimal("3120.00"))

    def test_section_e_all_eight_handicrafts_and_export_hook(self) -> None:
        self.assertEqual(len(CraftType), 8)
        adapters = CreativeAdapters()
        hc = HandicraftsSystem(trade_adapter=adapters.global_trade_customs)

        for idx, ctype in enumerate(CraftType, start=1):
            ws = CraftWorkshop(
                workshop_id=f"ws_{idx}",
                name=f"Workshop {ctype.value}",
                craft_type=ctype,
                master_artisan=f"Master {idx}",
            )
            ws.buy_materials("raw_a", 10, Decimal("5.00"))
            hc.register_workshop(ws)
            item = CraftItem(
                item_id=f"it_{idx}",
                name=f"Handcrafted {ctype.value}",
                craft_type=ctype,
                workshop_id=ws.workshop_id,
                materials_used=["raw_a"],
                unit_cost=Decimal("15.00"),
                unit_price=Decimal("80.00"),
            )
            hc.produce_item(item, 5)
            hc.sell_in_shop(item.item_id, 1)
            hc.export_item(f"exp_{idx}", item.item_id, 2, "East Sea Trade Port")

        self.assertEqual(len(adapters.global_trade_customs.events), 8)
        self.assertEqual(hc.total_export_revenue(), Decimal("1600.00"))

    def test_section_f_all_eight_design_disciplines(self) -> None:
        self.assertEqual(len(DesignDiscipline), 8)
        adapters = CreativeAdapters()
        cd = CreativeDesignSystem(arch_adapter=adapters.architecture_interior_home)
        firm = DesignFirm(
            firm_id="firm_all",
            name="Compass & Form",
            lead_designer="Raza Rahimi",
            disciplines=list(DesignDiscipline),
        )
        cd.register_firm(firm)
        for idx, disc in enumerate(DesignDiscipline, start=1):
            cd.create_contract(
                DesignContract(
                    contract_id=f"dc_{idx}",
                    firm_id=firm.firm_id,
                    client_name=f"Client {idx}",
                    discipline=disc,
                    project_name=f"Project {disc.value}",
                    contract_fee=Decimal("1000.00"),
                    estimated_build_cost=Decimal("5000.00"),
                )
            )
            cd.complete_contract(f"dc_{idx}")

        self.assertEqual(cd.total_revenue(), Decimal("8000.00"))
        self.assertEqual(len(adapters.architecture_interior_home.events), 8)

    def test_section_g_culinary_arts_competitions_and_pnl(self) -> None:
        cul = CulinaryArtsSystem()
        chef = ChefNPC("ch1", "Nima Gol", "Mountain Herb")
        chef.complete_culinary_school("Highland Culinary Institute")
        cul.register_chef(chef)
        rec = FictionalRecipe(
            recipe_id="rec1",
            name="Cloudberry Pine Broth",
            regional_cuisine="Highland",
            ingredients=["pine needles", "cloudberry", "barley"],
            ingredient_cost=Decimal("6.00"),
            menu_price=Decimal("24.00"),
            is_artisanal=True,
        )
        cul.register_recipe(rec)
        rest = SpecialtyRestaurant("r1", "Cedar Hearth", "ch1", "Highland", menu_recipe_ids=["rec1"])
        cul.register_restaurant(rest)
        cul.record_operating_expense("r1", Decimal("100.00"), "rent")
        cul.serve_order("r1", "rec1", quantity=10, rating=4.9)
        comp = cul.run_cooking_competition("Highland Cup", ["ch1"], Decimal("500.00"))
        self.assertEqual(comp["winner_id"], "ch1")
        fest = cul.host_food_festival("Harvest Market", ["r1"], Decimal("300.00"))
        self.assertEqual(fest["total_revenue"], "300.00")
        self.assertEqual(rest.revenue, Decimal("540.00"))
        self.assertEqual(rest.expenses, Decimal("160.00"))
        self.assertEqual(rest.net_profit, Decimal("380.00"))
        self.assertEqual(rest.average_rating, 4.9)

    def test_section_h_demo_delta_json_i18n_and_sighted_default(self) -> None:
        summary = run_demo("en")
        self.assertEqual(summary["schema_version"], SCHEMA_VERSION)
        self.assertFalse(summary["player_is_blind"])
        self.assertEqual(summary["artwork_owner"], "col_01")
        self.assertGreater(Decimal(summary["restaurant_net_profit"]), Decimal("0.00"))

        # Check sighted default explicitly
        default_char = CharacterProfile("u1", "Sighted Hero")
        self.assertFalse(default_char.is_blind)

        # Delta JSON save/load round-trip
        base_state = build_demo_state("en")
        baseline = base_state.to_dict()
        base_state.language = "fa"
        base_state.player.language = "fa"
        base_state.museums_galleries.venues["gal_paint_01"].sell_tickets(5)

        delta = base_state.diff_from(baseline)
        self.assertIn("language", delta)
        rebuilt = CreativeCivilizationState.from_delta(baseline, delta)
        self.assertEqual(rebuilt.schema_version, SCHEMA_VERSION)
        self.assertEqual(rebuilt.language, "fa")
        self.assertEqual(
            rebuilt.museums_galleries.total_ticket_revenue(),
            base_state.museums_galleries.total_ticket_revenue(),
        )
        self.assertEqual(
            rebuilt.art_market.evaluate_artwork(
                rebuilt.visual_arts.artworks["art_001"],
                rebuilt.visual_arts.artists["artist_01"],
            ),
            base_state.art_market.evaluate_artwork(
                base_state.visual_arts.artworks["art_001"],
                base_state.visual_arts.artists["artist_01"],
            ),
        )

        # Bilingual & ARIA checks
        self.assertEqual(text_direction("fa"), "rtl")
        self.assertEqual(text_direction("en"), "ltr")
        ann_fa = announce("state_saved", lang="fa", aria_live="assertive", version=SCHEMA_VERSION)
        self.assertEqual(ann_fa.direction, "rtl")
        self.assertEqual(ann_fa.aria_live, "assertive")
        self.assertEqual(ann_fa.to_html_attrs()["dir"], "rtl")

        # Keyboard CLI smoke test
        inputs = iter(["1", "2", "6", "5", "q"])
        outputs = []
        cli_state = run_cli(
            state=build_demo_state("en"),
            input_fn=lambda _p: next(inputs),
            output_fn=outputs.append,
        )
        self.assertEqual(cli_state.language, "fa")
        self.assertTrue(any("dir=rtl" in line for line in outputs))


if __name__ == "__main__":
    unittest.main()
