from pathlib import Path
import json

import pytest

from life_in_paradise.indoor_navigation import (
    IndoorNavigationError,
    load_builtin_layout,
    load_builtin_layouts,
    load_layout_file,
)


ROOT = Path(__file__).resolve().parents[1]


def test_all_four_builtin_building_layouts_load_with_stable_types():
    layouts = load_builtin_layouts(ROOT)
    assert set(layouts) == {"home", "hospital", "office", "shopping_mall"}
    assert {kind: layout.building_type for kind, layout in layouts.items()} == {
        "home": "home",
        "hospital": "hospital",
        "office": "office",
        "shopping_mall": "shopping_mall",
    }
    assert {kind: len(layout.nodes) for kind, layout in layouts.items()} == {
        "home": 8,
        "hospital": 18,
        "office": 20,
        "shopping_mall": 15,
    }


def test_home_apartment_routes_from_entrance_to_bedroom_without_steps():
    layout = load_builtin_layout(ROOT, "home")
    route = layout.find_route(
        "main_entrance",
        "bedroom",
        step_free_only=True,
        public_access_only=True,
    )
    assert route["total_distance_m"] == 11
    assert route["building_type"] == "home"
    assert all(step["step_free"] for step in route["steps"])


def test_hospital_routes_to_clinic_and_laboratory_using_elevator():
    layout = load_builtin_layout(ROOT, "hospital")
    clinic_route = layout.find_route(
        "main_entrance", "outpatient_clinic",
        step_free_only=True, public_access_only=True,
    )
    lab_route = layout.find_route(
        "main_entrance", "laboratory",
        step_free_only=True, public_access_only=True,
        language="en",
    )
    assert any(step["action"] == "elevator" for step in clinic_route["steps"])
    assert any(step["action"] == "elevator" for step in lab_route["steps"])
    assert lab_route["building_name"] == "Paradise General Hospital"
    assert all(step["step_free"] for step in lab_route["steps"])


def test_hospital_staff_corridor_is_not_part_of_public_routes():
    layout = load_builtin_layout(ROOT, "hospital")
    with pytest.raises(IndoorNavigationError, match="publicly accessible"):
        layout.find_route(
            "main_entrance", "staff_room", public_access_only=True
        )
    staff_route = layout.find_route("main_entrance", "staff_room")
    assert staff_route["destination_node"] == "staff_room"


def test_mall_connects_entrances_to_food_court_cinema_and_parking():
    layout = load_builtin_layout(ROOT, "shopping_mall")
    food_route = layout.find_route(
        "west_entrance", "food_court",
        step_free_only=True, public_access_only=True,
    )
    cinema_route = layout.find_route(
        "east_entrance", "cinema_lobby",
        step_free_only=True, public_access_only=True,
    )
    parking_route = layout.find_route(
        "west_entrance", "parking",
        step_free_only=True, public_access_only=True,
    )
    assert any(step["action"] == "elevator" for step in food_route["steps"])
    assert any(step["action"] == "elevator" for step in cinema_route["steps"])
    assert layout.nodes["parking"].floor == -1
    assert parking_route["destination_node"] == "parking"


def test_office_routes_visitors_to_meeting_room_but_blocks_private_offices():
    layout = load_builtin_layout(ROOT, "office")
    route = layout.find_route(
        "main_entrance", "meeting_room",
        step_free_only=True, public_access_only=True,
    )
    assert any(step["action"] == "elevator" for step in route["steps"])
    assert all(layout.nodes[step["to_node"]].public_access for step in route["steps"])
    with pytest.raises(IndoorNavigationError, match="publicly accessible"):
        layout.find_route(
            "main_entrance", "hr_office", public_access_only=True
        )


def test_sample_buildings_have_multiple_floors_where_expected():
    layouts = load_builtin_layouts(ROOT)
    assert {node.floor for node in layouts["home"].nodes.values()} == {0}
    assert {node.floor for node in layouts["hospital"].nodes.values()} == {0, 1, 2}
    assert {node.floor for node in layouts["office"].nodes.values()} == {0, 1, 2, 3}
    assert {node.floor for node in layouts["shopping_mall"].nodes.values()} == {-1, 0, 1, 2}


def test_each_builtin_layout_round_trips_without_losing_building_type():
    for layout in load_builtin_layouts(ROOT).values():
        restored = type(layout).from_dict(layout.to_dict())
        assert restored.to_dict() == layout.to_dict()
        assert restored.building_type == layout.building_type


def test_every_public_area_in_sample_buildings_is_reachable_from_an_entrance():
    layouts = load_builtin_layouts(ROOT)
    entrances = {
        "home": "main_entrance",
        "hospital": "main_entrance",
        "office": "main_entrance",
        "shopping_mall": "west_entrance",
    }
    for building_type, layout in layouts.items():
        start = entrances[building_type]
        for node in layout.nodes.values():
            if not node.public_access:
                continue
            layout.find_route(
                start, node.node_id,
                step_free_only=True, public_access_only=True,
            )


def test_unknown_builtin_building_type_is_rejected():
    with pytest.raises(IndoorNavigationError, match="Unknown built-in building type"):
        load_builtin_layout(ROOT, "airport")


def test_malformed_layout_json_is_reported(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not-json", encoding="utf-8")
    with pytest.raises(IndoorNavigationError, match="Cannot load indoor layout"):
        load_layout_file(path)


def test_layout_root_must_be_a_json_object(tmp_path):
    path = tmp_path / "array.json"
    path.write_text(json.dumps([]), encoding="utf-8")
    with pytest.raises(IndoorNavigationError, match="root must be an object"):
        load_layout_file(path)
