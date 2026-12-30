"""Bridge outdoor facility routing with a live, accessible indoor visit session.

A visit only begins after the caller confirms that the outdoor movement system
has reached the record's schematic street-access node. The bridge deliberately
does not pretend that a frontage anchor is a surveyed physical doorway.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from life_in_paradise.indoor_navigation import (
    IndoorLayout,
    IndoorNavigationError,
    IndoorSession,
    IndoorSessionError,
    load_builtin_layout,
)

from .building_registry import (
    BuildingRecord,
    BuildingRegistry,
    BuildingRegistryError,
    find_paradise_route_to_building,
    load_paradise_building_registry,
)
from .street_network import load_paradise_street_network


class BuildingVisitSessionError(IndoorNavigationError):
    """Raised when a street-to-interior transition is not valid."""


class BuildingVisitSession:
    """Coordinate one player's outdoor location and current building visit.

    The outdoor movement system owns physical movement. This class plans an
    outdoor route and accepts its result back only after the caller has completed
    that route. It then opens the matching illustrative indoor template.

    The current data model has one schematic street-access anchor per record.
    Exiting therefore requires returning to the same indoor entrance used for
    entry, and restores the player to that same exterior anchor.
    """

    def __init__(
        self,
        repository_root: str | Path,
        starting_street_node_id: str,
        *,
        language: str = "fa",
        registry: BuildingRegistry | None = None,
        network: Mapping[str, Any] | None = None,
    ) -> None:
        if language not in {"fa", "en"}:
            raise BuildingVisitSessionError("language must be 'fa' or 'en'")
        if not isinstance(starting_street_node_id, str) or not starting_street_node_id.strip():
            raise BuildingVisitSessionError("starting_street_node_id must be a non-empty string")

        self.repository_root = Path(repository_root).expanduser().resolve()
        self.language = language
        self.registry = registry or load_paradise_building_registry(self.repository_root)
        self.network = network or load_paradise_street_network(self.repository_root)
        self.current_exterior_node_id = starting_street_node_id.strip()
        self._pending_record: BuildingRecord | None = None
        self._pending_route: dict[str, Any] | None = None
        self._arrived_record: BuildingRecord | None = None
        self._indoor_session: IndoorSession | None = None
        self._active_record: BuildingRecord | None = None
        self._entry_entrance_node: str | None = None

    @property
    def is_inside(self) -> bool:
        """Whether the player currently has an active indoor session."""
        return self._indoor_session is not None and not self._indoor_session.exited

    @property
    def active_building(self) -> BuildingRecord | None:
        """Return the building being visited, if any."""
        return self._active_record

    def _ensure_outside(self) -> None:
        if self.is_inside:
            raise BuildingVisitSessionError("Exit the current building before planning another outdoor route")

    def _get_enterable_record(self, identifier: str) -> BuildingRecord:
        try:
            record = self.registry.get(identifier)
        except BuildingRegistryError as exc:
            raise BuildingVisitSessionError(str(exc)) from exc
        if record.asset_kind != "building" or record.building_id is None:
            raise BuildingVisitSessionError(
                f"{record.facility_id} is a {record.asset_kind} site, not a walk-in building"
            )
        if record.indoor_template_type is None:
            raise BuildingVisitSessionError(
                f"No indoor template is assigned to {record.facility_id} ({record.category})"
            )
        return record

    def plan_route_to(
        self,
        building_or_facility_id: str,
        *,
        mode: str | list[str] = "walk",
    ) -> dict[str, Any]:
        """Plan an outdoor route to an enterable building's access anchor.

        Planning does not move the player. The caller must run the route through
        its outdoor movement system and then pass the completed result to
        :meth:`complete_outdoor_route`.
        """
        self._ensure_outside()
        record = self._get_enterable_record(building_or_facility_id)
        route = find_paradise_route_to_building(
            self.repository_root,
            self.current_exterior_node_id,
            record.facility_id,
            mode=mode,
            registry=self.registry,
            network=self.network,
        )
        self._pending_record = record
        self._pending_route = deepcopy(route)
        self._arrived_record = None
        return route

    def complete_outdoor_route(
        self,
        route: Mapping[str, Any],
        *,
        arrived_at_node_id: str,
    ) -> dict[str, Any]:
        """Confirm the movement controller reports arrival at the planned anchor."""
        self._ensure_outside()
        record = self._pending_record
        expected = self._pending_route
        if record is None or expected is None:
            raise BuildingVisitSessionError("Plan an outdoor route before confirming arrival")
        if not isinstance(route, Mapping):
            raise BuildingVisitSessionError("route must be a mapping returned by plan_route_to")
        if not isinstance(arrived_at_node_id, str) or not arrived_at_node_id.strip():
            raise BuildingVisitSessionError("arrived_at_node_id must be a non-empty string")

        node_ids = route.get("node_ids")
        destination = route.get("destination")
        if not isinstance(node_ids, (list, tuple)) or not node_ids:
            raise BuildingVisitSessionError("The completed route has no ordered node_ids")
        if not isinstance(destination, Mapping):
            raise BuildingVisitSessionError("The completed route has no destination record")

        expected_nodes = expected.get("node_ids")
        if (
            list(node_ids) != list(expected_nodes or [])
            or destination.get("facility_id") != record.facility_id
            or destination.get("route_node_id") != record.route_node_id
        ):
            raise BuildingVisitSessionError("The completed route does not match the pending building destination")
        if node_ids[0] != self.current_exterior_node_id:
            raise BuildingVisitSessionError("The completed route does not start at the player's current street node")
        if node_ids[-1] != record.route_node_id:
            raise BuildingVisitSessionError("The completed route does not end at this building's access anchor")
        if arrived_at_node_id.strip() != record.route_node_id:
            raise BuildingVisitSessionError("The movement controller has not reported arrival at this building's access anchor")

        self.current_exterior_node_id = record.route_node_id
        self._arrived_record = record
        self._pending_record = None
        self._pending_route = None
        return {
            "facility_id": record.facility_id,
            "building_id": record.building_id,
            "exterior_node_id": self.current_exterior_node_id,
            "access_geometry_status": record.route_access.placement_quality,
            "arrival_guidance_fa": (
                f"به نقطهٔ دسترسی شماتیک {record.name_fa} در "
                f"{record.street_name_fa} رسیدید؛ پلاک {record.building_number}."
            ),
            "arrival_guidance_en": (
                f"Reached the schematic access point for {record.name_en} on "
                f"{record.street_name_en}, building {record.building_number}."
            ),
        }

    def cancel_outdoor_route(self) -> None:
        """Discard a pending route without changing the player's exterior position."""
        self._ensure_outside()
        self._pending_record = None
        self._pending_route = None

    def enter(
        self,
        *,
        entrance_node: str | None = None,
        authorized: bool = False,
    ) -> dict[str, Any]:
        """Enter the building reached by the last confirmed outdoor route.

        Private assets such as residences require an explicit authorized=True
        decision from the game/ownership system.
        """
        self._ensure_outside()
        record = self._arrived_record
        if record is None:
            raise BuildingVisitSessionError(
                "Reach a building's street-access anchor and confirm the completed route before entering"
            )
        if type(authorized) is not bool:
            raise BuildingVisitSessionError("authorized must be a boolean")
        if not record.public_access and not authorized:
            raise BuildingVisitSessionError(
                f"{record.facility_id} is private; an authorized access decision is required"
            )

        template_type = record.indoor_template_type
        if template_type is None:
            raise BuildingVisitSessionError("This building has no supported indoor template")
        template = load_builtin_layout(self.repository_root, template_type)
        layout = IndoorLayout(
            building_id=record.building_id or record.facility_id,
            name_fa=record.name_fa,
            name_en=record.name_en,
            nodes=template.nodes.values(),
            connections=template.connections,
            building_type=template_type,
        )
        try:
            session = IndoorSession(
                layout,
                entrance_node,
                language=self.language,
            )
        except IndoorSessionError as exc:
            raise BuildingVisitSessionError(str(exc)) from exc

        self._indoor_session = session
        self._active_record = record
        self._entry_entrance_node = session.current_node
        self._arrived_record = None
        view = session.look()
        return {
            "facility_id": record.facility_id,
            "building_id": record.building_id,
            "building_name": record.name_fa if self.language == "fa" else record.name_en,
            "indoor_template_type": template_type,
            "entry_entrance_node": self._entry_entrance_node,
            "location": view["location"],
            "access_geometry_status": record.route_access.placement_quality,
            "access_notice_fa": (
                "نقطهٔ بیرونی شماتیک است و درِ واقعیِ نقشه‌برداری‌شده محسوب نمی‌شود. "
                "نقشهٔ داخل نیز الگوی نمونهٔ بازی است."
            ),
            "access_notice_en": (
                "The exterior point is schematic, not a surveyed physical doorway. "
                "The interior is an illustrative game template."
            ),
        }

    def _inside_session(self) -> IndoorSession:
        if not self.is_inside or self._indoor_session is None:
            raise BuildingVisitSessionError("The player is not inside a building")
        return self._indoor_session

    def look(self) -> dict[str, Any]:
        """Describe the current interior location and nearby public passages."""
        return self._inside_session().look()

    def go_to(
        self,
        destination_node: str,
        *,
        step_free_only: bool = False,
        public_access_only: bool = True,
    ) -> dict[str, Any]:
        """Move through the indoor layout using its accessibility filters."""
        return self._inside_session().go_to(
            destination_node,
            step_free_only=step_free_only,
            public_access_only=public_access_only,
        )

    def open_door(self, target_node: str) -> dict[str, Any]:
        """Open a doorway adjacent to the current indoor location."""
        return self._inside_session().open_door(target_node)

    def close_door(self, target_node: str) -> dict[str, Any]:
        """Close a doorway adjacent to the current indoor location."""
        return self._inside_session().close_door(target_node)

    def exit(self) -> dict[str, Any]:
        """Leave through the same entrance used for this visit.

        The single street anchor on each registry record cannot yet distinguish
        multiple real-world exterior doors, so alternate indoor entrances are
        not silently mapped to the same street point.
        """
        session = self._inside_session()
        if session.current_node != self._entry_entrance_node:
            raise BuildingVisitSessionError(
                "Return to the entrance used for this visit before exiting to the street"
            )
        result = session.exit()
        record = self._active_record
        if record is None:
            raise BuildingVisitSessionError("The active building record is unavailable")
        self._indoor_session = None
        self._active_record = None
        self._entry_entrance_node = None
        return {
            **result,
            "facility_id": record.facility_id,
            "building_id": record.building_id,
            "exterior_node_id": self.current_exterior_node_id,
            "access_geometry_status": record.route_access.placement_quality,
        }

    def snapshot(self) -> dict[str, Any]:
        """Return a JSON-compatible, in-memory session snapshot.

        This is a serialization boundary only; persistence and restoration are
        intentionally left to the game's future save-game subsystem.
        """
        if self.is_inside and self._indoor_session is not None and self._active_record is not None:
            return {
                "schema_version": 1,
                "location_mode": "inside",
                "exterior_node_id": self.current_exterior_node_id,
                "facility_id": self._active_record.facility_id,
                "building_id": self._active_record.building_id,
                "indoor_template_type": self._active_record.indoor_template_type,
                "current_indoor_node_id": self._indoor_session.current_node,
                "entry_entrance_node": self._entry_entrance_node,
                "closed_doors": [list(edge) for edge in sorted(self._indoor_session.closed_doors)],
                "language": self.language,
            }
        return {
            "schema_version": 1,
            "location_mode": "outside",
            "exterior_node_id": self.current_exterior_node_id,
            "pending_facility_id": (
                self._pending_record.facility_id if self._pending_record is not None else None
            ),
            "language": self.language,
        }
