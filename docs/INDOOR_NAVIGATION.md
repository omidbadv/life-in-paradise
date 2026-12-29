# Indoor Building Navigation | ناوبری داخل ساختمان

## Purpose

The outdoor street and passenger-routing layers answer how the player reaches a building. This module handles the separate indoor problem: how to move from one entrance, room, service desk, or floor to another after entering it.

The repository includes a reusable graph engine, four illustrative sample layouts (home, hospital, shopping mall, and office), and an interactive indoor session used by the game CLI. The layouts are game-design examples, not surveyed real-world floor plans. Their outdoor street-junction anchors are not yet assigned, so the current enter/exit commands manage the indoor session boundary without moving the player on the exterior street graph.

## Features

- Stable node IDs for entrances, corridors, rooms, elevators, stairwells, and landmarks.
- Multiple floors, including basements.
- Directed connections, with optional automatic reverse edges.
- Dijkstra shortest-path routing.
- Step-free routing that excludes connections not marked step-free.
- Public-access routing that avoids private intermediate spaces.
- Persian and English route narration.
- Optional custom instructions for each passage.
- Auditory landmarks attached to destination nodes.
- JSON-compatible layout export and import.
- No external dependencies and no audio-device requirement.

## Data model

An `IndoorNode` represents a place inside a building. Its `node_id` is stable within that building. It includes bilingual names, floor, kind, optional descriptions, optional auditory landmarks, and a public-access flag.

An `IndoorConnection` represents a passage from one node to another. Every connection has a positive distance, an action, a step-free flag, and optional custom instructions. Connections are directed by default. Set `bidirectional=True` for a two-way corridor or doorway. Reverse stair and turn actions are adjusted automatically.

Supported actions:

- `walk`
- `continue`
- `turn_left`
- `turn_right`
- `door`
- `stairs_up`
- `stairs_down`
- `elevator`
- `ramp`

Stair connections must be marked `step_free=False`. Elevators and ramps can be used by step-free routes when their connections are marked step-free.

## Quick start

```python
from life_in_paradise.indoor_navigation import (
    IndoorConnection,
    IndoorLayout,
    IndoorNode,
)

layout = IndoorLayout(
    building_id="paradise_general_hospital",
    name_fa="بیمارستان عمومی پردیس",
    name_en="Paradise General Hospital",
    nodes=[
        IndoorNode(
            "main_entrance",
            "ورودی اصلی",
            "Main entrance",
            floor=0,
            kind="entrance",
            auditory_landmark_fa="صدای آرام آب‌نما",
            auditory_landmark_en="A soft fountain sound",
        ),
        IndoorNode(
            "reception",
            "پذیرش",
            "Reception",
            floor=0,
            kind="service_desk",
        ),
        IndoorNode(
            "elevator_lobby",
            "لابی آسانسور",
            "Elevator lobby",
            floor=0,
            kind="elevator",
        ),
        IndoorNode(
            "clinic",
            "درمانگاه طبقه اول",
            "First-floor clinic",
            floor=1,
            kind="room",
        ),
    ],
    connections=[
        IndoorConnection(
            "main_entrance", "reception", 8,
            action="walk", bidirectional=True,
        ),
        IndoorConnection(
            "reception", "elevator_lobby", 12,
            action="continue", bidirectional=True,
        ),
        IndoorConnection(
            "elevator_lobby", "clinic", 6,
            action="elevator", bidirectional=True,
        ),
    ],
)

route = layout.find_route(
    "main_entrance",
    "clinic",
    language="fa",
    step_free_only=True,
    public_access_only=True,
)

for line in route["narration"]:
    print(line)
```

## Built-in sample buildings

Four JSON layouts are included under `data/world/buildings/indoor/`:

| Type | File | Floors | Nodes |
|---|---|---:|---:|
| Home | `home_apartment.json` | Ground floor | 8 |
| Hospital | `general_hospital.json` | Ground, 1, 2 | 18 |
| Shopping mall | `shopping_mall.json` | Basement 1, ground, 1, 2 | 15 |
| Office | `office_building.json` | Ground, 1, 2, 3 | 20 |

Each map contains bilingual room and corridor names, directed passages, floor metadata, public/private access flags, and selected auditory landmarks. The layouts are labelled `illustrative_game_layout`; their distances and floor plans are invented for simulation design and are not real-world survey data.

Load a built-in map from the repository root:

```python
from pathlib import Path
from life_in_paradise.indoor_navigation import load_builtin_layout

root = Path(__file__).resolve().parents[1]
hospital = load_builtin_layout(root, "hospital")

route = hospital.find_route(
    "main_entrance",
    "laboratory",
    language="fa",
    step_free_only=True,
    public_access_only=True,
)
for instruction in route["narration"]:
    print(instruction)
```

Supported building types are `home`, `hospital`, `shopping_mall`, and `office`. Use `load_builtin_layouts(root)` to load all four in deterministic order.

The hospital and office examples include staff-only rooms and corridors. Public-only routing will not enter those areas. The hospital, mall, and office include floor-to-floor elevator connections; stair connections are explicitly non-step-free.

## Interactive game commands

The main keyboard-first CLI supports these commands in both Persian and English:

```text
indoor list
indoor enter home
indoor enter hospital
indoor enter shopping_mall west_entrance
indoor enter office
indoor look
indoor go laboratory
indoor open clinic_hall
indoor close clinic_hall
indoor exit
```

`indoor list` lists the four sample building types. `indoor enter` starts a session at a public entrance; buildings with more than one entrance require an explicit entrance ID. `indoor look` describes the current place and nearby public passages. `indoor go <node-id>` finds a route and moves the player to that node, using public-access routing by default. `indoor open <node-id>` and `indoor close <node-id>` interact only with a doorway adjacent to the player. Doors start open; closing one removes that passage from route calculations until it is reopened. `indoor exit` is allowed only while standing at a public entrance. Output is plain text with bilingual route narration and no visual-only controls.

The session is in-memory for the current CLI run. Door states are reset when the player starts a new building session.

## Route result

`find_route` returns a JSON-compatible dictionary containing:

- Building ID and name.
- Start and destination node IDs.
- Language.
- Total planned indoor distance in metres.
- Step count.
- Requested accessibility filters.
- Ordered route steps.
- Plain-language narration.

Each route step contains source and destination IDs/names, destination floor, distance, action, step-free status, instruction, and destination auditory landmark.

The returned instructions are text. A future speech adapter can speak them without changing the navigation engine.

## Validation and limitations

The engine rejects duplicate node IDs, missing connection endpoints, invalid actions, self-connections, invalid distances, invalid language options, and invalid accessibility filters. It reports an error when no route satisfies the requested constraints.

This stage uses abstract graph distances and interactive, in-memory door states. It does not infer surveyed geometry, compass bearings, room occupancy, or real-time crowd conditions. The sample buildings do not yet contain verified links to outdoor street-junction IDs; do not invent those links from their fictional names. The next integration stage should instantiate buildings at concrete city facilities, resolve each facility to an exterior street-graph anchor, and then connect that anchor to the building's entrance node. NPC movement and persistent door state are also future work.

## Tests

Run:

```bash
pytest -q tests/test_indoor_navigation.py
```

The tests cover shortest routes, step-free alternatives, public-access restrictions, one-way passages, reverse stair directions, bilingual narration, auditory landmarks, validation, JSON round-tripping, built-in layouts, player sessions, door state, CLI entry/movement/exit, and packaging. Run the focused suite with `pytest -q tests/test_indoor_navigation.py tests/test_indoor_building_catalog.py tests/test_indoor_session.py tests/test_indoor_cli.py`.
