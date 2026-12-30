"""In-building player session with accessible movement and interactive doors."""
from __future__ import annotations

from typing import Any

from .engine import IndoorConnection, IndoorLayout, IndoorNavigationError


class IndoorSessionError(IndoorNavigationError):
    """Raised when a player attempts an invalid indoor interaction."""


class IndoorSession:
    """Track a player's position and door states inside one building.

    Doors start open in the sample layouts. Closing a door removes that passage
    from route calculations until the player opens it again from an adjacent
    node. Public-only routing is the default for visitor gameplay.
    """

    def __init__(
        self,
        layout: IndoorLayout,
        entrance_node: str | None = None,
        *,
        language: str = "fa",
    ) -> None:
        if not isinstance(layout, IndoorLayout):
            raise IndoorSessionError("layout must be an IndoorLayout")
        if language not in {"fa", "en"}:
            raise IndoorSessionError("language must be 'fa' or 'en'")

        entrances = sorted(
            node.node_id
            for node in layout.nodes.values()
            if node.kind == "entrance" and node.public_access
        )
        if not entrances:
            raise IndoorSessionError("This building has no public entrance node")
        if entrance_node is None:
            if len(entrances) != 1:
                raise IndoorSessionError(
                    "Choose an entrance explicitly; available entrances: "
                    + ", ".join(entrances)
                )
            entrance_node = entrances[0]
        if entrance_node not in layout.nodes:
            raise IndoorSessionError(f"Unknown entrance node: {entrance_node}")
        entrance = layout.nodes[entrance_node]
        if entrance.kind != "entrance" or not entrance.public_access:
            raise IndoorSessionError(
                f"Node {entrance_node!r} is not a public building entrance"
            )

        self.layout = layout
        self.language = language
        self.current_node = entrance_node
        self.closed_doors: set[tuple[str, str]] = set()
        self.exited = False

    @staticmethod
    def _door_key(first: str, second: str) -> tuple[str, str]:
        return tuple(sorted((first, second)))

    def _ensure_inside(self) -> str:
        if self.exited or self.current_node is None:
            raise IndoorSessionError("You are not inside a building")
        return self.current_node

    def _route_layout(self) -> IndoorLayout:
        """Return a routing view with currently closed doors removed."""
        connections = [
            connection
            for connection in self.layout.connections
            if not (
                connection.action == "door"
                and self._door_key(connection.from_node, connection.to_node)
                in self.closed_doors
            )
        ]
        return IndoorLayout(
            building_id=self.layout.building_id,
            name_fa=self.layout.name_fa,
            name_en=self.layout.name_en,
            nodes=self.layout.nodes.values(),
            connections=connections,
            building_type=self.layout.building_type,
        )

    def _adjacent_door(self, target_node: str) -> IndoorConnection:
        current = self._ensure_inside()
        for connection in self.layout._adjacency[current]:
            if connection.to_node == target_node and connection.action == "door":
                return connection
        raise IndoorSessionError(
            f"No doorway connects {current!r} to {target_node!r}"
        )

    def look(self) -> dict[str, Any]:
        """Describe the current place and nearby publicly accessible passages."""
        current = self._ensure_inside()
        node = self.layout.nodes[current]
        nearby: list[dict[str, Any]] = []
        seen: set[str] = set()
        for connection in self.layout._adjacency[current]:
            target = self.layout.nodes[connection.to_node]
            if not target.public_access or target.node_id in seen:
                continue
            seen.add(target.node_id)
            door_closed = (
                connection.action == "door"
                and self._door_key(current, target.node_id) in self.closed_doors
            )
            name = target.name_fa if self.language == "fa" else target.name_en
            nearby.append({
                "node_id": target.node_id,
                "name": name,
                "action": connection.action,
                "distance_m": float(connection.distance_m),
                "door_closed": door_closed,
            })
        return {
            "building_id": self.layout.building_id,
            "building_name": (
                self.layout.name_fa if self.language == "fa" else self.layout.name_en
            ),
            "current_node": current,
            "location": self.layout.describe_location(current, self.language),
            "nearby": nearby,
        }

    def go_to(
        self,
        destination_node: str,
        *,
        step_free_only: bool = False,
        public_access_only: bool = True,
    ) -> dict[str, Any]:
        """Route to a destination and move the player there when a path exists."""
        current = self._ensure_inside()
        route = self._route_layout().find_route(
            current,
            destination_node,
            language=self.language,
            step_free_only=step_free_only,
            public_access_only=public_access_only,
        )
        self.current_node = destination_node
        return route

    def open_door(self, target_node: str) -> dict[str, Any]:
        """Open the doorway between the player and an adjacent node."""
        self._ensure_inside()
        self._adjacent_door(target_node)
        key = self._door_key(self.current_node, target_node)
        changed = key in self.closed_doors
        self.closed_doors.discard(key)
        target = self.layout.nodes[target_node]
        return {
            "node_id": target_node,
            "name": target.name_fa if self.language == "fa" else target.name_en,
            "is_open": True,
            "changed": changed,
        }

    def close_door(self, target_node: str) -> dict[str, Any]:
        """Close the doorway between the player and an adjacent node."""
        self._ensure_inside()
        self._adjacent_door(target_node)
        key = self._door_key(self.current_node, target_node)
        changed = key not in self.closed_doors
        self.closed_doors.add(key)
        target = self.layout.nodes[target_node]
        return {
            "node_id": target_node,
            "name": target.name_fa if self.language == "fa" else target.name_en,
            "is_open": False,
            "changed": changed,
        }

    def exit(self) -> dict[str, str]:
        """Leave the building from a designated public entrance node."""
        current = self._ensure_inside()
        node = self.layout.nodes[current]
        if node.kind != "entrance" or not node.public_access:
            raise IndoorSessionError(
                "Move to a public building entrance before exiting"
            )
        name = node.name_fa if self.language == "fa" else node.name_en
        building_name = self.layout.name_fa if self.language == "fa" else self.layout.name_en
        self.current_node = None
        self.exited = True
        return {"building_name": building_name, "entrance_name": name}
