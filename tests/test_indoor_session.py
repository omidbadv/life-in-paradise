from pathlib import Path

import pytest

from life_in_paradise.indoor_navigation import (
    IndoorNavigationError,
    IndoorSession,
    IndoorSessionError,
    load_builtin_layout,
)


ROOT = Path(__file__).resolve().parents[1]


def test_home_session_starts_at_its_public_entrance_and_describes_nearby_places():
    session = IndoorSession(load_builtin_layout(ROOT, "home"))

    view = session.look()

    assert session.current_node == "main_entrance"
    assert "در ورودی واحد" in view["location"]
    assert [item["node_id"] for item in view["nearby"]] == ["foyer"]


def test_multiple_public_entrances_require_an_explicit_choice():
    layout = load_builtin_layout(ROOT, "shopping_mall")

    with pytest.raises(IndoorSessionError, match="Choose an entrance explicitly"):
        IndoorSession(layout)

    session = IndoorSession(layout, "west_entrance")
    assert session.current_node == "west_entrance"


def test_closed_door_blocks_routes_until_reopened():
    session = IndoorSession(load_builtin_layout(ROOT, "home"))

    closed = session.close_door("foyer")
    assert closed["is_open"] is False
    assert closed["changed"] is True
    assert session.look()["nearby"][0]["door_closed"] is True

    with pytest.raises(IndoorNavigationError, match="No route exists"):
        session.go_to("kitchen")

    opened = session.open_door("foyer")
    assert opened["is_open"] is True
    assert opened["changed"] is True
    route = session.go_to("kitchen")
    assert route["destination_node"] == "kitchen"
    assert session.current_node == "kitchen"


def test_door_interactions_are_limited_to_adjacent_doorways():
    session = IndoorSession(load_builtin_layout(ROOT, "home"))

    with pytest.raises(IndoorSessionError, match="No doorway connects"):
        session.open_door("bedroom")
    with pytest.raises(IndoorSessionError, match="No doorway connects"):
        session.close_door("living_room")


def test_public_session_cannot_route_into_staff_only_offices():
    session = IndoorSession(load_builtin_layout(ROOT, "office"))

    with pytest.raises(IndoorNavigationError, match="publicly accessible"):
        session.go_to("hr_office")


def test_player_must_return_to_a_public_entrance_before_exiting():
    session = IndoorSession(load_builtin_layout(ROOT, "home"))
    session.go_to("bedroom")

    with pytest.raises(IndoorSessionError, match="Move to a public building entrance"):
        session.exit()

    session.go_to("main_entrance")
    result = session.exit()
    assert result["building_name"] == "آپارتمان نمونه پردیس"
    assert session.exited is True
    with pytest.raises(IndoorSessionError, match="not inside a building"):
        session.look()


def test_step_free_indoor_movement_uses_the_accessible_hospital_elevator():
    session = IndoorSession(load_builtin_layout(ROOT, "hospital"))

    route = session.go_to("laboratory", step_free_only=True)

    assert route["destination_node"] == "laboratory"
    assert any(step["action"] == "elevator" for step in route["steps"])
    assert all(step["step_free"] for step in route["steps"])
