import pytest

from life_in_paradise.indoor_navigation import (
    IndoorConnection,
    IndoorLayout,
    IndoorNavigationError,
    IndoorNode,
)


def sample_layout():
    nodes = [
        IndoorNode(
            "lobby", "لابی اصلی", "Main lobby", 0, "entrance",
            "ورودی اصلی ساختمان.", "The main building entrance.",
            "صدای آرام فواره در سمت راست", "A soft fountain sound on the right",
        ),
        IndoorNode("corridor", "راهروی مرکزی", "Central corridor", 0, "corridor"),
        IndoorNode("elevator", "لابی آسانسور", "Elevator lobby", 0, "elevator"),
        IndoorNode(
            "upper", "راهروی طبقه اول", "First-floor corridor", 1, "corridor",
            auditory_landmark_fa="صدای زنگ آسانسور",
            auditory_landmark_en="The elevator arrival chime",
        ),
        IndoorNode(
            "office", "اتاق مشاوره", "Consultation room", 1, "room",
            "اتاق مشاوره در انتهای راهرو.", "The consultation room at the end of the corridor.",
            public_access=False,
        ),
    ]
    connections = [
        IndoorConnection("lobby", "corridor", 5, "walk", bidirectional=True),
        IndoorConnection("corridor", "elevator", 2, "continue", bidirectional=True),
        IndoorConnection("elevator", "upper", 8, "elevator", bidirectional=True),
        IndoorConnection("upper", "office", 3, "door", bidirectional=True),
        IndoorConnection(
            "corridor", "upper", 4, "stairs_up",
            step_free=False, bidirectional=True,
        ),
    ]
    return IndoorLayout("sample_building", "ساختمان نمونه", "Sample building", nodes, connections)


def test_shortest_route_uses_shorter_stairs_by_default():
    route = sample_layout().find_route("lobby", "office")
    assert route["total_distance_m"] == 12
    assert route["step_count"] == 3
    assert [step["action"] for step in route["steps"]] == ["walk", "stairs_up", "door"]


def test_step_free_route_uses_elevator_instead_of_stairs():
    route = sample_layout().find_route("lobby", "office", step_free_only=True)
    assert route["total_distance_m"] == 18
    assert route["step_free_only"] is True
    assert [step["action"] for step in route["steps"]] == [
        "walk", "continue", "elevator", "door"
    ]
    assert all(step["step_free"] for step in route["steps"])


def test_step_free_route_fails_when_no_accessible_path_exists():
    layout = IndoorLayout(
        "stairs_only", "ساختمان پله‌ای", "Stairs-only building",
        [IndoorNode("a", "ورودی", "Entrance"), IndoorNode("b", "طبقه بالا", "Upper floor", 1)],
        [IndoorConnection("a", "b", 6, "stairs_up", step_free=False)],
    )
    with pytest.raises(IndoorNavigationError, match="No step-free route"):
        layout.find_route("a", "b", step_free_only=True)


def test_route_includes_persian_auditory_guidance_and_landmarks():
    route = sample_layout().find_route("lobby", "office", language="fa")
    assert "به چپ" not in " ".join(route["narration"])
    assert any("نشانه صوتی مقصد" in line for line in route["narration"])
    assert "صدای زنگ آسانسور" in route["steps"][1]["auditory_landmark"] or any(
        "صدای زنگ آسانسور" in line for line in route["narration"]
    )


def test_route_includes_english_guidance():
    route = sample_layout().find_route("lobby", "office", language="en", step_free_only=True)
    assert route["language"] == "en"
    assert any("Take the elevator" in line for line in route["narration"])
    assert any("Destination auditory landmark" in line for line in route["narration"])


def test_custom_connection_instruction_is_preserved():
    layout = IndoorLayout(
        "custom", "ساختمان", "Building",
        [IndoorNode("a", "آغاز", "Start"), IndoorNode("b", "مقصد", "Destination")],
        [IndoorConnection(
            "a", "b", 2, "walk",
            instruction_fa="از کنار پیشخوان عبور کنید.",
            instruction_en="Pass the reception desk.",
        )],
    )
    assert layout.find_route("a", "b")["steps"][0]["instruction"] == "از کنار پیشخوان عبور کنید."
    assert layout.find_route("a", "b", language="en")["steps"][0]["instruction"] == "Pass the reception desk."


def test_describe_location_includes_floor_description_and_audio_landmark():
    description = sample_layout().describe_location("lobby")
    assert "طبقه همکف" in description
    assert "ورودی اصلی ساختمان" in description
    assert "صدای آرام فواره" in description


def test_negative_floor_is_described_as_basement():
    layout = IndoorLayout(
        "basement", "ساختمان", "Building",
        [IndoorNode("b1", "پارکینگ", "Parking", -1)],
        [],
    )
    assert "طبقه منفی 1" in layout.describe_location("b1")
    assert "basement 1" in layout.describe_location("b1", "en")


def test_bidirectional_stairs_reverse_the_action():
    route = sample_layout().find_route("upper", "corridor")
    assert route["steps"][0]["action"] == "stairs_down"


def test_directed_connections_are_not_implicitly_reversible():
    layout = IndoorLayout(
        "one_way", "ساختمان یک‌طرفه", "One-way building",
        [IndoorNode("a", "آغاز", "Start"), IndoorNode("b", "مقصد", "Destination")],
        [IndoorConnection("a", "b", 1)],
    )
    assert layout.find_route("a", "b")["total_distance_m"] == 1
    with pytest.raises(IndoorNavigationError, match="No route exists"):
        layout.find_route("b", "a")


def test_public_only_route_rejects_private_destination():
    with pytest.raises(IndoorNavigationError, match="publicly accessible"):
        sample_layout().find_route("lobby", "office", public_access_only=True)


def test_public_only_route_does_not_traverse_private_intermediate_nodes():
    layout = IndoorLayout(
        "private_corridor", "ساختمان", "Building",
        [
            IndoorNode("a", "لابی", "Lobby"),
            IndoorNode("secret", "راهروی کارکنان", "Staff corridor", public_access=False),
            IndoorNode("b", "پذیرش", "Reception"),
        ],
        [
            IndoorConnection("a", "secret", 1, bidirectional=True),
            IndoorConnection("secret", "b", 1, bidirectional=True),
        ],
    )
    with pytest.raises(IndoorNavigationError, match="No route exists"):
        layout.find_route("a", "b", public_access_only=True)


def test_unknown_start_and_destination_are_reported():
    layout = sample_layout()
    with pytest.raises(IndoorNavigationError, match="Unknown start node"):
        layout.find_route("missing", "office")
    with pytest.raises(IndoorNavigationError, match="Unknown destination node"):
        layout.find_route("lobby", "missing")


def test_same_start_and_destination_returns_zero_step_route():
    route = sample_layout().find_route("lobby", "lobby")
    assert route["total_distance_m"] == 0
    assert route["step_count"] == 0
    assert len(route["narration"]) == 2


def test_layout_round_trip_is_json_compatible():
    original = sample_layout()
    restored = IndoorLayout.from_dict(original.to_dict())
    assert restored.to_dict() == original.to_dict()
    assert restored.find_route("lobby", "office", step_free_only=True)["total_distance_m"] == 18


def test_duplicate_node_ids_are_rejected():
    with pytest.raises(IndoorNavigationError, match="Duplicate indoor node ID"):
        IndoorLayout(
            "duplicate", "ساختمان", "Building",
            [IndoorNode("a", "الف", "A"), IndoorNode("a", "ب", "B")],
            [],
        )


def test_connections_with_unknown_nodes_are_rejected():
    with pytest.raises(IndoorNavigationError, match="unknown node"):
        IndoorLayout(
            "bad_edge", "ساختمان", "Building",
            [IndoorNode("a", "الف", "A")],
            [IndoorConnection("a", "missing", 1)],
        )


def test_stairs_cannot_be_marked_step_free():
    with pytest.raises(IndoorNavigationError, match="cannot be marked step-free"):
        IndoorConnection("a", "b", 1, "stairs_up", step_free=True)


def test_non_positive_or_non_finite_distances_are_rejected():
    for distance in (0, -1, float("nan"), float("inf")):
        with pytest.raises(IndoorNavigationError, match="positive finite"):
            IndoorConnection("a", "b", distance)


def test_invalid_language_and_accessibility_filter_types_are_rejected():
    layout = sample_layout()
    with pytest.raises(IndoorNavigationError, match="language must"):
        layout.find_route("lobby", "office", language="fr")
    with pytest.raises(IndoorNavigationError, match="filters must be booleans"):
        layout.find_route("lobby", "office", step_free_only=1)


def test_unknown_location_is_reported():
    with pytest.raises(IndoorNavigationError, match="Unknown indoor node"):
        sample_layout().describe_location("missing")



def test_unknown_layout_schema_version_is_rejected():
    data = sample_layout().to_dict()
    data["schema_version"] = 2
    with pytest.raises(IndoorNavigationError, match="Unsupported indoor layout schema"):
        IndoorLayout.from_dict(data)
