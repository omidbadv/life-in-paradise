"""Comprehensive unittest suite for urban_planning_zoning (Sections A–H)."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal
from pathlib import Path

from urban_planning_zoning import (
    BuildingPlan,
    Character,
    GeoHierarchyRef,
    GeographyRegistry,
    MapValidator,
    Neighborhood,
    NeighborhoodManager,
    OwnershipStatus,
    PARADISE_DISTRICT_COUNT,
    PARADISE_PROVINCE_ID,
    PROVINCE_COUNT,
    Parcel,
    PermitOffice,
    PermitStatus,
    PermitType,
    RegulationsEngine,
    RoadNode,
    RoadSegment,
    RoadType,
    SCHEMA_VERSION,
    STATE_COUNT,
    StreetNetwork,
    UrbanDistrictState,
    UrbanPlanningCLI,
    ZoneType,
    ZoningSystem,
    build_central_harbor_district,
    get_direction,
    rect_polygon,
    subdivide_parcel,
    to_decimal,
)


class TestUrbanPlanningZoning(unittest.TestCase):
    def setUp(self) -> None:
        self.state = build_central_harbor_district()

    def test_geography_hierarchy_preserved(self) -> None:
        stats = self.state.geography.stats()
        self.assertEqual(stats["provinces_numbered"], 500)
        self.assertEqual(stats["states_numbered"], 500)
        self.assertEqual(stats["paradise_districts"], 64)
        self.assertEqual(PROVINCE_COUNT, 500)
        self.assertEqual(STATE_COUNT, 500)
        self.assertEqual(PARADISE_DISTRICT_COUNT, 64)
        self.assertIn(PARADISE_PROVINCE_ID, self.state.geography.provinces)

    def test_parcel_creation_subdivision_and_ownership_history(self) -> None:
        parcel = self.state.parcels["P-0101"]
        self.assertEqual(parcel.area_sqm, Decimal("1600.00"))
        self.assertEqual(parcel.base_value, Decimal("180000.00"))
        self.assertIsInstance(parcel.base_value, Decimal)

        # Subdivide into 2 equal parts
        c1, c2 = subdivide_parcel(parcel, parts=2, axis="x")
        self.assertEqual(c1.area_sqm + c2.area_sqm, parcel.area_sqm)
        self.assertEqual(c1.base_value + c2.base_value, parcel.base_value)
        self.assertEqual(c1.parent_parcel_id, parcel.parcel_id)
        self.assertIn(c2.parcel_id, c1.adjacent_parcel_ids)

        # Transfer ownership and verify audit trail
        rec = c1.transfer_ownership(
            new_owner_id="PLAYER-001",
            price=Decimal("98000.00"),
            new_status=OwnershipStatus.PRIVATE,
            note="Initial purchase",
        )
        self.assertEqual(c1.owner_id, "PLAYER-001")
        self.assertEqual(c1.ownership_status, OwnershipStatus.PRIVATE)
        self.assertEqual(len(c1.ownership_history), 1)
        self.assertEqual(rec.price, Decimal("98000.00"))

        # Protected parcel cannot be subdivided
        protected = self.state.parcels["P-0204"]
        with self.assertRaises(ValueError):
            subdivide_parcel(protected, parts=2)

    def test_all_20_zoning_types_and_rezoning_impacts(self) -> None:
        zoning = ZoningSystem()
        all_types = zoning.list_zone_types()
        self.assertEqual(len(all_types), 20)
        for zt in ZoneType:
            self.assertIn(zt.value, all_types)
            self.assertTrue(zoning.get_zone_label(zt.value, "en"))
            self.assertTrue(zoning.get_zone_label(zt.value, "fa"))

        parcel = self.state.parcels["P-0104"]
        before = zoning.compute_impact(parcel)
        result = zoning.rezone_parcel(parcel, ZoneType.MIXED_USE.value, reason="Downtown revitalization")
        after = zoning.compute_impact(parcel)
        self.assertEqual(result["old_zone"], ZoneType.COMMERCIAL.value)
        self.assertEqual(result["new_zone"], ZoneType.MIXED_USE.value)
        self.assertNotEqual(before.population_density_per_ha, after.population_density_per_ha)
        self.assertIsInstance(after.economic_value, Decimal)

        # Overlay application
        zoning.apply_overlay(parcel, "transit_corridor")
        self.assertEqual(parcel.overlay_id, "transit_corridor")

    def test_data_driven_zoning_rules_and_district_overrides(self) -> None:
        rules_file = Path(__file__).resolve().parent.parent / "urban_planning_zoning" / "data" / "zoning_rules.json"
        self.assertTrue(rules_file.exists())
        raw = json.loads(rules_file.read_text(encoding="utf-8"))
        self.assertEqual(raw["schema_version"], 1)
        self.assertEqual(len(raw["zones"]), 20)

        engine = RegulationsEngine()
        base_rules = engine.get_effective_rules(ZoneType.MIXED_USE.value)
        dist_rules = engine.get_effective_rules(
            ZoneType.MIXED_USE.value,
            district_id="PARADISE-P01-D01",
            overlay_id="harbor_promenade",
        )
        # District override + overlay bonus should increase max_floors and FAR
        self.assertGreater(int(dist_rules["max_floors"]), int(base_rules["max_floors"]))
        self.assertGreater(to_decimal(dist_rules["floor_area_ratio"]), to_decimal(base_rules["floor_area_ratio"]))

    def test_compliance_pass_and_violation_reporting(self) -> None:
        parcel = self.state.parcels["P-0102"]  # residential_medium in PARADISE-P01-D01
        engine = self.state.regulations

        good_plan = BuildingPlan(
            plan_id="PLAN-OK",
            parcel_id=parcel.parcel_id,
            height_m=to_decimal("16.00"),
            floors=5,
            footprint_sqm=to_decimal("800.00"),
            total_floor_area_sqm=to_decimal("3200.00"),
            setbacks_m={
                "front": to_decimal("3.50"),
                "back": to_decimal("3.50"),
                "left": to_decimal("2.00"),
                "right": to_decimal("2.00"),
            },
            open_space_ratio=to_decimal("0.30"),
            parking_spaces=32,
            units=6,
        )
        ok_report = engine.check_compliance(parcel, good_plan)
        self.assertTrue(ok_report.compliant)
        self.assertEqual(len(ok_report.violations), 0)

        bad_plan = BuildingPlan(
            plan_id="PLAN-BAD",
            parcel_id=parcel.parcel_id,
            height_m=to_decimal("40.00"),
            floors=12,
            footprint_sqm=to_decimal("1400.00"),
            total_floor_area_sqm=to_decimal("12000.00"),
            setbacks_m={
                "front": to_decimal("0.50"),
                "back": to_decimal("0.50"),
                "left": to_decimal("0.20"),
                "right": to_decimal("0.20"),
            },
            open_space_ratio=to_decimal("0.05"),
            parking_spaces=1,
            units=10,
        )
        bad_report = engine.check_compliance(parcel, bad_plan)
        self.assertFalse(bad_report.compliant)
        codes = {v.code for v in bad_report.violations}
        self.assertIn("MAX_HEIGHT_EXCEEDED", codes)
        self.assertIn("MAX_FLOORS_EXCEEDED", codes)
        self.assertIn("GROUND_COVERAGE_EXCEEDED", codes)
        self.assertIn("FAR_EXCEEDED", codes)
        self.assertIn("OPEN_SPACE_DEFICIT", codes)
        self.assertIn("PARKING_DEFICIT", codes)
        self.assertIn("Violation report", bad_report.format_text("en"))
        self.assertIn("گزارش تخلفات", bad_report.format_text("fa"))

    def test_street_network_access_and_disconnected_routes(self) -> None:
        net = self.state.street_network
        lacking = net.find_parcels_without_adequate_access(list(self.state.parcels.values()))
        self.assertEqual(lacking, [])
        report = net.detect_disconnected_routes()
        self.assertTrue(report["is_fully_connected"])

        # Add an orphan node and a disconnected island + isolated parcel
        net.add_node(RoadNode("N-ORPHAN", "Orphan", "منفصل", "dead_end", to_decimal("900"), to_decimal("900")))
        net.add_node(RoadNode("N-ISL-1", "Island A", "جزیره ۱", "intersection", to_decimal("500"), to_decimal("500")))
        net.add_node(RoadNode("N-ISL-2", "Island B", "جزیره ۲", "intersection", to_decimal("540"), to_decimal("500")))
        net.add_segment(RoadSegment("S-ISL", "Island Lane", "معبر جزیره", RoadType.ALLEY, "N-ISL-1", "N-ISL-2", to_decimal("6")))

        report2 = net.detect_disconnected_routes()
        self.assertFalse(report2["is_fully_connected"])
        self.assertIn("N-ORPHAN", report2["orphan_nodes"])
        self.assertGreaterEqual(report2["component_count"], 3)

        isolated_parcel = Parcel(
            parcel_id="P-ISOL",
            geo=self.state.parcels["P-0101"].geo,
            polygon=rect_polygon(600, 600, 620, 620),
            owner_id="OWNER-X",
            ownership_status=OwnershipStatus.PRIVATE,
            base_value=to_decimal("50000"),
            zone_type=ZoneType.RESIDENTIAL_LOW.value,
            road_connections=[],
        )
        self.assertIn("P-ISOL", net.find_parcels_without_adequate_access([isolated_parcel]))

    def test_neighborhood_livability_and_renewal_tick(self) -> None:
        mgr = NeighborhoodManager()
        nb = Neighborhood(
            neighborhood_id="NB-OLD-TOWN",
            district_id="PARADISE-P01-D01",
            name_en="Old Town",
            name_fa="بافت قدیمی",
            population_density_per_ha=to_decimal("300.00"),
            parcel_count=12,
            construction_rate=to_decimal("5.00"),
            avg_property_value=to_decimal("80000.00"),
            public_amenities_score=to_decimal("40.00"),
            commercial_status_score=to_decimal("42.00"),
            service_level_score=to_decimal("45.00"),
            green_access_score=to_decimal("35.00"),
        )
        score = mgr.compute_livability(nb)
        nb.is_renewal_zone = score < mgr.renewal_threshold
        self.assertTrue(nb.is_renewal_zone)

        tick_res = mgr.development_tick(nb, investment_boost=to_decimal("3.00"))
        self.assertGreater(to_decimal(tick_res["livability_after"]), to_decimal(tick_res["livability_before"]))
        self.assertGreater(to_decimal(tick_res["avg_value_after"]), to_decimal(tick_res["avg_value_before"]))
        self.assertEqual(nb.tick_count, 1)

    def test_full_permit_lifecycle(self) -> None:
        office = PermitOffice(regulations=self.state.regulations)
        parcel = self.state.parcels["P-0102"]

        bad_plan = BuildingPlan(
            plan_id="PLAN-PRM-1",
            parcel_id=parcel.parcel_id,
            height_m=to_decimal("30.00"),
            floors=9,
            footprint_sqm=to_decimal("800.00"),
            total_floor_area_sqm=to_decimal("3200.00"),
            setbacks_m={"front": to_decimal("3.50"), "back": to_decimal("3.50"), "left": to_decimal("2.00"), "right": to_decimal("2.00")},
            open_space_ratio=to_decimal("0.30"),
            parking_spaces=30,
            units=6,
        )
        # Submit missing doc + non-compliant height/floors
        app = office.submit(
            permit_id="PRM-TEST-1",
            permit_type=PermitType.BUILDING,
            parcel=parcel,
            applicant_id="PLAYER-001",
            submitted_documents=["title_deed", "architectural_plan"],
            building_plan=bad_plan,
        )
        self.assertEqual(app.status, PermitStatus.SUBMITTED)
        self.assertIsInstance(app.fee_amount, Decimal)

        # First review fails with missing docs & violations
        app = office.review("PRM-TEST-1", parcel)
        self.assertEqual(app.status, PermitStatus.NEEDS_REVISION)
        self.assertIn("structural_calc", app.missing_documents)
        self.assertTrue(len(app.compliance_violations) > 0)

        # Revise with missing docs + compliant plan
        fixed_plan = BuildingPlan(
            plan_id="PLAN-PRM-1-REV",
            parcel_id=parcel.parcel_id,
            height_m=to_decimal("16.00"),
            floors=5,
            footprint_sqm=to_decimal("800.00"),
            total_floor_area_sqm=to_decimal("3200.00"),
            setbacks_m={"front": to_decimal("3.50"), "back": to_decimal("3.50"), "left": to_decimal("2.00"), "right": to_decimal("2.00")},
            open_space_ratio=to_decimal("0.30"),
            parking_spaces=32,
            units=6,
        )
        office.revise(
            "PRM-TEST-1",
            added_documents=["structural_calc", "utility_clearance"],
            updated_plan=fixed_plan,
        )
        app = office.review("PRM-TEST-1", parcel)
        self.assertEqual(app.status, PermitStatus.APPROVED)
        self.assertEqual(app.revision_count, 1)
        self.assertEqual(app.fee_amount, Decimal("42500.00"))  # 2500 + 3200 * 12.50
        self.assertGreaterEqual(len(app.history), 5)

    def test_validator_detects_all_6_defect_types(self) -> None:
        validator = MapValidator()
        clean_report = validator.validate(
            list(self.state.parcels.values()),
            self.state.buildings,
            self.state.geography,
        )
        self.assertTrue(clean_report.is_valid)

        geo_valid = self.state.parcels["P-0101"].geo
        geo_bad = GeoHierarchyRef("PARADISE", "STATE-999", "PROV-999", "CITY-NONE", "DIST-BAD", "NB-NONE")

        defective_parcels = [
            # 1. Missing ID
            Parcel("", geo_valid, rect_polygon(0, 0, 10, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type="residential_low"),
            # 2. Duplicate IDs
            Parcel("DUP-1", geo_valid, rect_polygon(0, 0, 10, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type="residential_low", adjacent_parcel_ids=["IND-1"]),
            Parcel("DUP-1", geo_valid, rect_polygon(10, 0, 20, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type="residential_low"),
            # 3. Missing zoning
            Parcel("NO-ZONE", geo_valid, rect_polygon(20, 0, 30, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type=None),
            # 5. Broken geo link
            Parcel("BAD-GEO", geo_bad, rect_polygon(30, 0, 40, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type="commercial"),
            # 6. Zoning conflict pair (industrial <-> residential_low)
            Parcel("IND-1", geo_valid, rect_polygon(40, 0, 50, 10), "A", OwnershipStatus.PRIVATE, to_decimal("1000"), zone_type="industrial", adjacent_parcel_ids=["DUP-1"]),
        ]
        # 4. Building without parcel
        defective_buildings = {"BLD-ORPHAN": "NON-EXISTENT-PARCEL"}

        report = validator.validate(defective_parcels, defective_buildings, self.state.geography)
        self.assertFalse(report.is_valid)
        found = set(report.counts_by_code.keys())
        expected = {
            "MISSING_PARCEL_ID",
            "DUPLICATE_PARCEL_ID",
            "PARCEL_WITHOUT_ZONING",
            "BUILDING_WITHOUT_PARCEL",
            "BROKEN_GEO_LINK",
            "ZONING_CONFLICT",
        }
        self.assertEqual(found, expected)

    def test_delta_json_round_trip_and_schema_version(self) -> None:
        base_snapshot = self.state.to_dict()
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)

        # Mutate state
        self.state.parcels["P-0101"].transfer_ownership("PLAYER-001", "195000.00", OwnershipStatus.PRIVATE)
        delta = self.state.diff_from(base_snapshot)
        self.assertIn("parcels", delta)
        self.assertNotIn("street_network", delta)  # unchanged sections excluded

        reconstructed = UrbanDistrictState.from_delta(base_snapshot, delta)
        self.assertEqual(reconstructed.parcels["P-0101"].owner_id, "PLAYER-001")
        self.assertEqual(reconstructed.parcels["P-0101"].base_value, Decimal("180000.00"))
        self.assertEqual(reconstructed.schema_version, 1)

    def test_accessibility_bilingual_and_sighted_default(self) -> None:
        char = Character(character_id="CHAR-001", name="Omid")
        self.assertFalse(char.is_blind)
        self.assertEqual(get_direction("fa"), "rtl")
        self.assertEqual(get_direction("en"), "ltr")

        outputs: list[str] = []
        inputs = iter(["2", "1", "P-0101", "5", "4", "P-0101", "0"])
        cli = UrbanPlanningCLI(
            state=self.state,
            lang="en",
            input_fn=lambda _p: next(inputs),
            output_fn=outputs.append,
        )
        cli.run()
        joined = "\n".join(outputs)
        self.assertIn('dir="ltr"', joined)
        self.assertIn('dir="rtl"', joined)
        self.assertIn('aria-live="polite"', joined)
        self.assertIn("P-0101", joined)
        self.assertIn("PRM-CLI-", joined)


if __name__ == "__main__":
    unittest.main()
