"""Section H: Indoor Spatial Audio & Keyboard Navigation — BFS routing, acoustics, commands."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional, Tuple

from .architecture import BuildingPlan, NavigationEdge
from .core import LocalizedAnnouncement, localize


class SpatialNavigator:
    """Graph-based indoor navigator with spatial acoustic descriptors and zero graphics."""

    def __init__(self, building: BuildingPlan, start_room_id: Optional[str] = None) -> None:
        self.building = building
        if start_room_id and start_room_id in building.rooms:
            self.current_room_id = start_room_id
        elif building.entrance_room_id and building.entrance_room_id in building.rooms:
            self.current_room_id = building.entrance_room_id
        else:
            self.current_room_id = next(iter(building.rooms.keys()))

    def get_current_room(self):
        return self.building.rooms[self.current_room_id]

    def find_shortest_path(
        self,
        start_room_id: str,
        target_room_id: str,
        accessible_only: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """BFS shortest-path routing (fewest hops, tracking exact cumulative indoor distance)."""
        if start_room_id not in self.building.rooms or target_room_id not in self.building.rooms:
            return None
        if start_room_id == target_room_id:
            return {
                "path": [start_room_id],
                "edges": [],
                "hops": 0,
                "distance_m": 0.0,
                "audio_cues": [],
            }

        queue: deque[Tuple[str, List[str], List[NavigationEdge]]] = deque(
            [(start_room_id, [start_room_id], [])]
        )
        visited = {start_room_id}
        while queue:
            curr, path, edges = queue.popleft()
            for edge in self.building.get_neighbors(curr, accessible_only=accessible_only):
                nxt = edge.to_room_id
                if nxt in visited:
                    continue
                new_path = path + [nxt]
                new_edges = edges + [edge]
                if nxt == target_room_id:
                    total_dist = round(sum(e.distance_m for e in new_edges), 2)
                    return {
                        "path": new_path,
                        "edges": [e.to_dict() for e in new_edges],
                        "hops": len(new_edges),
                        "distance_m": total_dist,
                        "audio_cues": [e.audio_cue_tag for e in new_edges],
                    }
                visited.add(nxt)
                queue.append((nxt, new_path, new_edges))
        return None

    def get_distance(self, room_a: str, room_b: str, accessible_only: bool = False) -> Optional[float]:
        route = self.find_shortest_path(room_a, room_b, accessible_only=accessible_only)
        return route["distance_m"] if route is not None else None

    def list_adjacent_rooms(self, accessible_only: bool = False) -> List[Dict[str, Any]]:
        edges = self.building.get_neighbors(self.current_room_id, accessible_only=accessible_only)
        result: List[Dict[str, Any]] = []
        for idx, e in enumerate(edges, start=1):
            rm = self.building.rooms[e.to_room_id]
            result.append({
                "index": idx,
                "room_id": rm.room_id,
                "name_en": rm.name_en,
                "name_fa": rm.name_fa,
                "floor": rm.floor,
                "distance_m": e.distance_m,
                "edge_type": e.edge_type,
                "accessible": e.accessible,
                "audio_cue_tag": e.audio_cue_tag,
            })
        return result

    def announce_current_room(self, lang: str = "en", aria_live: str = "polite") -> LocalizedAnnouncement:
        room = self.get_current_room()
        prof = room.audio_profile
        adj = self.list_adjacent_rooms()
        cue_tags = [c.cue_id for c in (prof.ambient_cues if prof else [])]
        reverb_en = prof.reverb_descriptor_en if prof else "neutral room tone"
        reverb_fa = prof.reverb_descriptor_fa if prof else "آکوستیک متعادل"
        enclosed_en = "enclosed" if (prof and prof.is_enclosed) else "open-air"
        enclosed_fa = "بسته" if (prof and prof.is_enclosed) else "باز"

        exits_en = ", ".join(
            f"{a['index']}: {a['name_en']} ({a['distance_m']}m via {a['edge_type']})"
            for a in adj
        )
        exits_fa = "، ".join(
            f"{a['index']}: {a['name_fa']} ({a['distance_m']} متر از طریق {a['edge_type']})"
            for a in adj
        )
        text_en = (
            f"You are in {room.name_en} (ID: {room.room_id}, floor {room.floor}, {room.area_sqm}m2, {enclosed_en}). "
            f"Acoustics: {reverb_en}. Exits: {exits_en or 'none'}."
        )
        text_fa = (
            f"شما در {room.name_fa} (شناسه: {room.room_id}، طبقه {room.floor}، {room.area_sqm} مترمربع، فضای {enclosed_fa}) هستید. "
            f"آکوستیک: {reverb_fa}. خروجی‌ها: {exits_fa or 'ندارد'}."
        )
        return LocalizedAnnouncement(text_en=text_en, text_fa=text_fa, aria_live=aria_live, cue_tags=cue_tags)

    def where_am_i(self, lang: str = "en") -> LocalizedAnnouncement:
        """Dedicated 'where am I?' location query."""
        return self.announce_current_room(lang=lang, aria_live="assertive")

    def move_to_room(
        self, target_room_id: str, accessible_only: bool = False
    ) -> Tuple[bool, LocalizedAnnouncement]:
        """Move player along BFS route to target room."""
        route = self.find_shortest_path(
            self.current_room_id, target_room_id, accessible_only=accessible_only
        )
        if route is None:
            return False, LocalizedAnnouncement(
                text_en=f"No accessible path found to '{target_room_id}'.",
                text_fa=f"مسیر دسترسی به '{target_room_id}' پیدا نشد.",
                aria_live="assertive",
                cue_tags=["nav.error.blocked"],
            )
        prev_id = self.current_room_id
        self.current_room_id = target_room_id
        room = self.get_current_room()
        dist = route["distance_m"]
        cues = route["audio_cues"]
        if room.audio_profile:
            cues = cues + [c.cue_id for c in room.audio_profile.ambient_cues]
        reverb_en = room.audio_profile.reverb_descriptor_en if room.audio_profile else ""
        reverb_fa = room.audio_profile.reverb_descriptor_fa if room.audio_profile else ""
        ann = LocalizedAnnouncement(
            text_en=(
                f"Moved from {prev_id} to {room.name_en} ({room.room_id}), "
                f"distance {dist}m ({route['hops']} step(s)). Acoustics: {reverb_en}."
            ),
            text_fa=(
                f"از {prev_id} به {room.name_fa} ({room.room_id}) جابه‌جا شدید؛ "
                f"مسافت {dist} متر ({route['hops']} گام). آکوستیک: {reverb_fa}."
            ),
            aria_live="polite",
            cue_tags=cues,
        )
        return True, ann

    def resolve_target(self, token: str) -> Optional[str]:
        """Resolve keyboard input token (index, room_id, or partial English/Persian name)."""
        clean = token.strip().lower()
        if not clean:
            return None
        if clean.isdigit():
            idx = int(clean)
            for adj in self.list_adjacent_rooms():
                if adj["index"] == idx:
                    return adj["room_id"]
        if clean in self.building.rooms:
            return clean
        for rid, rm in self.building.rooms.items():
            if clean in rm.name_en.lower() or clean in rm.name_fa.lower() or clean in rid.lower():
                return rid
        return None

    def execute_command(self, command: str, lang: str = "en") -> LocalizedAnnouncement:
        """Process keyboard-first navigation command."""
        raw = command.strip()
        lower = raw.lower()

        if lower in ("where", "w", "location", "کجا", "where am i", "where am i?"):
            return self.where_am_i(lang)

        if lower in ("look", "l", "describe", "توصیف"):
            return self.announce_current_room(lang)

        if lower in ("exits", "e", "adj", "خروجی"):
            adj = self.list_adjacent_rooms()
            en = "Adjacent rooms: " + ", ".join(
                f"[{a['index']}] {a['name_en']} ({a['distance_m']}m)" for a in adj
            )
            fa = "اتاق‌های مجاور: " + "، ".join(
                f"[{a['index']}] {a['name_fa']} ({a['distance_m']} متر)" for a in adj
            )
            return LocalizedAnnouncement(en, fa, "polite", ["nav.list.exits"])

        if lower.startswith("go ") or lower.startswith("g "):
            target_token = raw.split(None, 1)[1]
            target_id = self.resolve_target(target_token)
            if not target_id:
                return LocalizedAnnouncement(
                    f"Unknown room '{target_token}'.",
                    f"اتاق '{target_token}' شناخته نشد.",
                    "assertive",
                    ["nav.error.not_found"],
                )
            _, ann = self.move_to_room(target_id)
            return ann

        if lower.startswith("route ") or lower.startswith("r "):
            target_token = raw.split(None, 1)[1]
            target_id = self.resolve_target(target_token)
            if not target_id:
                return LocalizedAnnouncement(
                    f"Unknown destination '{target_token}'.",
                    f"مقصد '{target_token}' شناخته نشد.",
                    "assertive",
                    ["nav.error.not_found"],
                )
            route = self.find_shortest_path(self.current_room_id, target_id)
            if route is None:
                return LocalizedAnnouncement(
                    f"No route found to {target_id}.",
                    f"مسیری به {target_id} پیدا نشد.",
                    "assertive",
                    ["nav.error.blocked"],
                )
            path_str = " -> ".join(route["path"])
            return LocalizedAnnouncement(
                f"Shortest route ({route['distance_m']}m, {route['hops']} steps): {path_str}.",
                f"کوتاه‌ترین مسیر ({route['distance_m']} متر، {route['hops']} گام): {path_str}.",
                "polite",
                route["audio_cues"],
            )

        if lower in ("help", "h", "?", "راهنما"):
            return LocalizedAnnouncement(
                "Commands: where (w), look (l), exits (e), go <num|room_id|name>, route <room_id>, help (h).",
                "دستورات: where (w)، look (l)، exits (e)، go <شماره|شناسه|نام>، route <شناسه>، help (h).",
                "polite",
                ["ui.help"],
            )

        return LocalizedAnnouncement(
            localize(f"Unrecognized command: '{raw}'. Type 'help' for options.",
                     f"دستور نامعتبر: '{raw}'. برای راهنما 'help' را وارد کنید.", lang),
            f"دستور نامعتبر: '{raw}'. برای راهنما 'help' را وارد کنید.",
            "assertive",
            ["ui.error"],
        )
