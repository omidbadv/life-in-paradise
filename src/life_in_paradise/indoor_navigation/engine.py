"""Accessible indoor building navigation using a deterministic directed graph.

The module is intentionally independent of terminal, audio hardware, and external
mapping services. It returns structured route steps and plain-language guidance
that a screen reader or future speech adapter can present.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import heapq
import math
from typing import Any, Iterable, Mapping


class IndoorNavigationError(ValueError):
    """Raised when an indoor layout or route request is invalid."""


_ACTIONS = {
    "walk",
    "continue",
    "turn_left",
    "turn_right",
    "door",
    "stairs_up",
    "stairs_down",
    "elevator",
    "ramp",
}
_REVERSE_ACTION = {
    "stairs_up": "stairs_down",
    "stairs_down": "stairs_up",
    "turn_left": "turn_right",
    "turn_right": "turn_left",
}


def _text(value: Any, field: str, *, optional: bool = False) -> str:
    if optional and value == "":
        return ""
    if not isinstance(value, str) or not value.strip():
        raise IndoorNavigationError(f"{field} must be a non-empty string")
    return value.strip()


def _floor_name(floor: int, language: str) -> str:
    if language == "fa":
        if floor == 0:
            return "طبقه همکف"
        if floor < 0:
            return f"طبقه منفی {abs(floor)}"
        return f"طبقه {floor}"
    if floor == 0:
        return "ground floor"
    if floor < 0:
        return f"basement {abs(floor)}"
    return f"floor {floor}"


@dataclass(frozen=True)
class IndoorNode:
    """A room, corridor, entrance, landmark, or other walkable indoor space."""

    node_id: str
    name_fa: str
    name_en: str
    floor: int = 0
    kind: str = "room"
    description_fa: str = ""
    description_en: str = ""
    auditory_landmark_fa: str = ""
    auditory_landmark_en: str = ""
    public_access: bool = True

    def __post_init__(self) -> None:
        for field in ("node_id", "name_fa", "name_en", "kind"):
            _text(getattr(self, field), field)
        if type(self.floor) is not int:
            raise IndoorNavigationError("floor must be an integer")
        for field in (
            "description_fa",
            "description_en",
            "auditory_landmark_fa",
            "auditory_landmark_en",
        ):
            value = getattr(self, field)
            if not isinstance(value, str):
                raise IndoorNavigationError(f"{field} must be a string")
        if type(self.public_access) is not bool:
            raise IndoorNavigationError("public_access must be a boolean")


@dataclass(frozen=True)
class IndoorConnection:
    """A directed passage between two indoor nodes.

    Set bidirectional=True for an ordinary two-way passage. Reverse stair and
    turn actions are adjusted automatically.
    """

    from_node: str
    to_node: str
    distance_m: float
    action: str = "walk"
    instruction_fa: str = ""
    instruction_en: str = ""
    step_free: bool = True
    bidirectional: bool = False

    def __post_init__(self) -> None:
        _text(self.from_node, "from_node")
        _text(self.to_node, "to_node")
        if self.from_node == self.to_node:
            raise IndoorNavigationError("A connection cannot point to itself")
        if isinstance(self.distance_m, bool) or not isinstance(self.distance_m, (int, float)):
            raise IndoorNavigationError("distance_m must be a positive finite number")
        if not math.isfinite(float(self.distance_m)) or self.distance_m <= 0:
            raise IndoorNavigationError("distance_m must be a positive finite number")
        if self.action not in _ACTIONS:
            raise IndoorNavigationError(f"Unsupported connection action: {self.action}")
        if not isinstance(self.instruction_fa, str) or not isinstance(self.instruction_en, str):
            raise IndoorNavigationError("Instructions must be strings")
        if type(self.step_free) is not bool or type(self.bidirectional) is not bool:
            raise IndoorNavigationError("step_free and bidirectional must be booleans")
        if self.action in {"stairs_up", "stairs_down"} and self.step_free:
            raise IndoorNavigationError("Stair connections cannot be marked step-free")


class IndoorLayout:
    """Validated building layout with shortest-path and accessible guidance."""

    def __init__(
        self,
        building_id: str,
        name_fa: str,
        name_en: str,
        nodes: Iterable[IndoorNode | Mapping[str, Any]],
        connections: Iterable[IndoorConnection | Mapping[str, Any]],
        building_type: str | None = None,
    ) -> None:
        self.building_id = _text(building_id, "building_id")
        self.name_fa = _text(name_fa, "name_fa")
        self.name_en = _text(name_en, "name_en")
        self.building_type = (
            _text(building_type, "building_type")
            if building_type is not None
            else None
        )

        self.nodes: dict[str, IndoorNode] = {}
        for value in nodes:
            node = value if isinstance(value, IndoorNode) else IndoorNode(**dict(value))
            if node.node_id in self.nodes:
                raise IndoorNavigationError(f"Duplicate indoor node ID: {node.node_id}")
            self.nodes[node.node_id] = node
        if not self.nodes:
            raise IndoorNavigationError("An indoor layout must contain at least one node")

        self.connections: list[IndoorConnection] = []
        self._adjacency: dict[str, list[IndoorConnection]] = {
            node_id: [] for node_id in self.nodes
        }
        seen: set[tuple[str, str, str]] = set()
        for value in connections:
            connection = (
                value
                if isinstance(value, IndoorConnection)
                else IndoorConnection(**dict(value))
            )
            if connection.from_node not in self.nodes or connection.to_node not in self.nodes:
                raise IndoorNavigationError(
                    f"Connection references an unknown node: "
                    f"{connection.from_node} -> {connection.to_node}"
                )
            key = (connection.from_node, connection.to_node, connection.action)
            if key in seen:
                raise IndoorNavigationError(
                    f"Duplicate indoor connection: {connection.from_node} -> {connection.to_node}"
                )
            seen.add(key)
            self.connections.append(connection)
            self._adjacency[connection.from_node].append(connection)

            if connection.bidirectional:
                reverse_action = _REVERSE_ACTION.get(connection.action, connection.action)
                reverse_key = (connection.to_node, connection.from_node, reverse_action)
                if reverse_key in seen:
                    raise IndoorNavigationError(
                        f"Duplicate reverse indoor connection: {connection.to_node} -> {connection.from_node}"
                    )
                seen.add(reverse_key)
                self._adjacency[connection.to_node].append(
                    IndoorConnection(
                        from_node=connection.to_node,
                        to_node=connection.from_node,
                        distance_m=connection.distance_m,
                        action=reverse_action,
                        step_free=connection.step_free,
                    )
                )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IndoorLayout":
        """Build a validated layout from JSON-compatible data."""
        if not isinstance(data, Mapping):
            raise IndoorNavigationError("Layout data must be a mapping")
        schema_version = data.get("schema_version", 1)
        if type(schema_version) is not int or schema_version != 1:
            raise IndoorNavigationError(f"Unsupported indoor layout schema: {schema_version}")
        return cls(
            building_id=data.get("building_id"),
            name_fa=data.get("name_fa"),
            name_en=data.get("name_en"),
            nodes=data.get("nodes", []),
            connections=data.get("connections", []),
            building_type=data.get("building_type"),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation of the layout."""
        return {
            "schema_version": 1,
            "building_id": self.building_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "building_type": self.building_type,
            "nodes": [asdict(node) for node in self.nodes.values()],
            "connections": [asdict(connection) for connection in self.connections],
        }

    @staticmethod
    def _validate_language(language: str) -> None:
        if language not in {"fa", "en"}:
            raise IndoorNavigationError("language must be 'fa' or 'en'")

    def _node_name(self, node: IndoorNode, language: str) -> str:
        return node.name_fa if language == "fa" else node.name_en

    def describe_location(self, node_id: str, language: str = "fa") -> str:
        """Describe one indoor node with floor and nonvisual landmark information."""
        self._validate_language(language)
        try:
            node = self.nodes[node_id]
        except KeyError as exc:
            raise IndoorNavigationError(f"Unknown indoor node: {node_id}") from exc

        name = self._node_name(node, language)
        floor = _floor_name(node.floor, language)
        description = node.description_fa if language == "fa" else node.description_en
        landmark = node.auditory_landmark_fa if language == "fa" else node.auditory_landmark_en
        if language == "fa":
            parts = [f"{name}؛ {floor}."]
            if description:
                parts.append(description)
            if landmark:
                parts.append(f"نشانه صوتی: {landmark}.")
        else:
            parts = [f"{name}; {floor}."]
            if description:
                parts.append(description)
            if landmark:
                parts.append(f"Auditory landmark: {landmark}.")
        return " ".join(parts)

    def _default_instruction(
        self, action: str, target: IndoorNode, language: str
    ) -> str:
        if language == "fa":
            instructions = {
                "walk": "در مسیر حرکت کنید.",
                "continue": "مستقیم ادامه دهید.",
                "turn_left": "به چپ بپیچید.",
                "turn_right": "به راست بپیچید.",
                "door": "از در عبور کنید.",
                "stairs_up": "از پله‌ها به طبقه بالاتر بروید.",
                "stairs_down": "از پله‌ها به طبقه پایین‌تر بروید.",
                "elevator": f"با آسانسور به {_floor_name(target.floor, 'fa')} بروید.",
                "ramp": "از مسیر شیب‌دار استفاده کنید.",
            }
        else:
            instructions = {
                "walk": "Continue along the passage.",
                "continue": "Continue straight ahead.",
                "turn_left": "Turn left.",
                "turn_right": "Turn right.",
                "door": "Pass through the doorway.",
                "stairs_up": "Take the stairs to the upper floor.",
                "stairs_down": "Take the stairs to the lower floor.",
                "elevator": f"Take the elevator to {_floor_name(target.floor, 'en')}.",
                "ramp": "Use the ramp.",
            }
        return instructions[action]

    def find_route(
        self,
        start_node: str,
        destination_node: str,
        *,
        language: str = "fa",
        step_free_only: bool = False,
        public_access_only: bool = False,
    ) -> dict[str, Any]:
        """Find the shortest valid indoor route using Dijkstra's algorithm."""
        self._validate_language(language)
        if type(step_free_only) is not bool or type(public_access_only) is not bool:
            raise IndoorNavigationError("Route accessibility filters must be booleans")
        if start_node not in self.nodes:
            raise IndoorNavigationError(f"Unknown start node: {start_node}")
        if destination_node not in self.nodes:
            raise IndoorNavigationError(f"Unknown destination node: {destination_node}")

        start = self.nodes[start_node]
        destination = self.nodes[destination_node]
        if public_access_only and (not start.public_access or not destination.public_access):
            raise IndoorNavigationError("Start and destination must be publicly accessible")

        distances: dict[str, float] = {start_node: 0.0}
        previous: dict[str, tuple[str, IndoorConnection]] = {}
        queue: list[tuple[float, int, str]] = []
        sequence = 0
        heapq.heappush(queue, (0.0, sequence, start_node))

        while queue:
            distance, _, current_id = heapq.heappop(queue)
            if distance != distances.get(current_id):
                continue
            if current_id == destination_node:
                break

            for connection in self._adjacency[current_id]:
                if step_free_only and not connection.step_free:
                    continue
                next_node = self.nodes[connection.to_node]
                if public_access_only and not next_node.public_access:
                    continue
                candidate = distance + float(connection.distance_m)
                if candidate < distances.get(connection.to_node, math.inf):
                    distances[connection.to_node] = candidate
                    previous[connection.to_node] = (current_id, connection)
                    sequence += 1
                    heapq.heappush(queue, (candidate, sequence, connection.to_node))

        if destination_node not in distances:
            mode = "step-free " if step_free_only else ""
            raise IndoorNavigationError(
                f"No {mode}route exists from {start_node} to {destination_node}"
            )

        path: list[tuple[str, str, IndoorConnection]] = []
        cursor = destination_node
        while cursor != start_node:
            prior_id, connection = previous[cursor]
            path.append((prior_id, cursor, connection))
            cursor = prior_id
        path.reverse()

        steps: list[dict[str, Any]] = []
        for index, (from_id, to_id, connection) in enumerate(path, start=1):
            target = self.nodes[to_id]
            custom = connection.instruction_fa if language == "fa" else connection.instruction_en
            landmark = (
                target.auditory_landmark_fa
                if language == "fa"
                else target.auditory_landmark_en
            )
            steps.append({
                "sequence": index,
                "from_node": from_id,
                "to_node": to_id,
                "from_name": self._node_name(self.nodes[from_id], language),
                "to_name": self._node_name(target, language),
                "target_floor": target.floor,
                "distance_m": float(connection.distance_m),
                "action": connection.action,
                "step_free": connection.step_free,
                "instruction": custom.strip() if custom.strip() else self._default_instruction(
                    connection.action, target, language
                ),
                "auditory_landmark": landmark,
            })

        if language == "fa":
            narration = [
                f"مبدأ: {self.describe_location(start_node, language)}",
            ]
            for step in steps:
                line = (
                    f"گام {step['sequence']}: {step['instruction']} "
                    f"به سمت {step['to_name']}."
                )
                if step["auditory_landmark"]:
                    line += f" نشانه صوتی مقصد: {step['auditory_landmark']}."
                narration.append(line)
            narration.append(f"به مقصد رسیدید: {self.describe_location(destination_node, language)}")
        else:
            narration = [
                f"Start: {self.describe_location(start_node, language)}",
            ]
            for step in steps:
                line = (
                    f"Step {step['sequence']}: {step['instruction']} "
                    f"toward {step['to_name']}."
                )
                if step["auditory_landmark"]:
                    line += f" Destination auditory landmark: {step['auditory_landmark']}."
                narration.append(line)
            narration.append(f"Destination reached: {self.describe_location(destination_node, language)}")

        return {
            "building_id": self.building_id,
            "building_type": self.building_type,
            "building_name": self.name_fa if language == "fa" else self.name_en,
            "start_node": start_node,
            "destination_node": destination_node,
            "language": language,
            "total_distance_m": round(distances[destination_node], 2),
            "step_count": len(steps),
            "step_free_only": step_free_only,
            "public_access_only": public_access_only,
            "steps": steps,
            "narration": narration,
        }
