"""Developer Diagnostics Dashboard & Profiler (Section 46).

Aggregates population, cities, households, NPCs, companies, businesses, jobs,
locations, transit lines, active events/missions, infrastructure status, economy
(Decimal), unemployment (Decimal), production/consumption (Decimal), RAM/CPU
profiling via ``tracemalloc`` / ``perf_counter``, event queue depth, and data
validation errors. Exports structured JSON and Markdown reports with bilingual
``fa``/``en``, ``dir="rtl"``/``"ltr"``, and ``aria-live`` metadata.
"""

from __future__ import annotations

import json
import time
import tracemalloc
from dataclasses import asdict, dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List

from .content_packs import (
    SCHEMA_VERSION,
    ValidationReport,
    normalize_world_data,
    to_decimal,
    validate_world_data,
)

Q2 = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Q2, rounding=ROUND_HALF_UP)


@dataclass
class ProfileMetrics:
    """RAM and CPU timing collected via stdlib ``tracemalloc`` and ``perf_counter``."""

    cpu_elapsed_ms: Decimal
    ram_current_bytes: int
    ram_peak_bytes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_elapsed_ms": str(self.cpu_elapsed_ms),
            "ram_current_bytes": self.ram_current_bytes,
            "ram_peak_bytes": self.ram_peak_bytes,
        }


@dataclass
class DiagnosticReport:
    """Aggregated world diagnostic snapshot."""

    schema_version: int
    lang: str
    direction: str
    aria_live: str
    population: int
    cities: int
    households: int
    npcs: int
    companies: int
    businesses: int
    jobs: int
    locations: int
    transit_lines: int
    active_events: int
    active_missions: int
    infrastructure_status: Dict[str, int]
    economy_total_capital: Decimal
    economy_total_revenue: Decimal
    unemployment_rate_pct: Decimal
    production_total: Decimal
    consumption_total: Decimal
    event_queue_size: int
    data_error_count: int
    data_warning_count: int
    validation_issues: List[Dict[str, str]] = field(default_factory=list)
    profile: ProfileMetrics = field(
        default_factory=lambda: ProfileMetrics(Decimal("0.00"), 0, 0)
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "lang": self.lang,
            "direction": self.direction,
            "aria_live": self.aria_live,
            "population": self.population,
            "cities": self.cities,
            "households": self.households,
            "npcs": self.npcs,
            "companies": self.companies,
            "businesses": self.businesses,
            "jobs": self.jobs,
            "locations": self.locations,
            "transit_lines": self.transit_lines,
            "active_events": self.active_events,
            "active_missions": self.active_missions,
            "infrastructure_status": dict(self.infrastructure_status),
            "economy_total_capital": str(self.economy_total_capital),
            "economy_total_revenue": str(self.economy_total_revenue),
            "unemployment_rate_pct": str(self.unemployment_rate_pct),
            "production_total": str(self.production_total),
            "consumption_total": str(self.consumption_total),
            "event_queue_size": self.event_queue_size,
            "data_error_count": self.data_error_count,
            "data_warning_count": self.data_warning_count,
            "validation_issues": list(self.validation_issues),
            "profile": self.profile.to_dict(),
        }


def build_diagnostic_report(
    raw_world: Dict[str, Any],
    lang: str = "en",
) -> DiagnosticReport:
    """Build a profiled developer diagnostic report from a world state dict."""
    norm_lang = "fa" if lang == "fa" else "en"
    direction = "rtl" if norm_lang == "fa" else "ltr"

    started_trace_here = not tracemalloc.is_tracing()
    if started_trace_here:
        tracemalloc.start()
    t0 = time.perf_counter()

    world = normalize_world_data(raw_world)
    entities = world["entities"]
    validation: ValidationReport = validate_world_data(world)

    cities = entities["cities"]
    population = sum(int(c.get("population", 0)) for c in cities)
    households = len(entities["families"])
    npcs = entities["npcs"]
    companies = entities["companies"]
    businesses = entities["businesses"]
    jobs = entities["jobs"]

    # Locations aggregate hierarchical spatial entities
    locations = (
        len(entities["provinces"])
        + len(cities)
        + len(entities["districts"])
        + len(entities["neighborhoods"])
        + len(entities["streets"])
        + len(entities["buildings"])
    )
    transit_lines = sum(1 for t in entities["transport"] if t.get("active", True))
    active_events = sum(1 for ev in entities["events"] if ev.get("status") == "active")
    active_missions = sum(1 for m in entities["missions"] if m.get("status") == "active")

    infra_status: Dict[str, int] = {}
    for inf in entities["infra"]:
        st = str(inf.get("status", "unknown"))
        infra_status[st] = infra_status.get(st, 0) + 1

    total_capital = sum((to_decimal(c.get("capital")) for c in companies), Decimal("0.00"))
    total_revenue = sum((to_decimal(b.get("revenue")) for b in businesses), Decimal("0.00"))
    total_production = (
        sum((to_decimal(c.get("production")) for c in companies), Decimal("0.00"))
        + sum((to_decimal(b.get("production")) for b in businesses), Decimal("0.00"))
    )
    total_consumption = sum((to_decimal(b.get("consumption")) for b in businesses), Decimal("0.00"))

    if npcs:
        unemployed = sum(1 for n in npcs if not n.get("job_id"))
        unemployment_pct = _q2((Decimal(unemployed) / Decimal(len(npcs))) * Decimal("100"))
    else:
        unemployment_pct = Decimal("0.00")

    event_queue_size = len(world.get("event_queue", []))

    elapsed_ms = _q2(Decimal(str((time.perf_counter() - t0) * 1000.0)))
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    if started_trace_here:
        tracemalloc.stop()

    return DiagnosticReport(
        schema_version=SCHEMA_VERSION,
        lang=norm_lang,
        direction=direction,
        aria_live="polite",
        population=population,
        cities=len(cities),
        households=households,
        npcs=len(npcs),
        companies=len(companies),
        businesses=len(businesses),
        jobs=len(jobs),
        locations=locations,
        transit_lines=transit_lines,
        active_events=active_events,
        active_missions=active_missions,
        infrastructure_status=infra_status,
        economy_total_capital=_q2(total_capital),
        economy_total_revenue=_q2(total_revenue),
        unemployment_rate_pct=unemployment_pct,
        production_total=_q2(total_production),
        consumption_total=_q2(total_consumption),
        event_queue_size=event_queue_size,
        data_error_count=validation.error_count,
        data_warning_count=validation.warning_count,
        validation_issues=[i.to_dict() for i in validation.issues],
        profile=ProfileMetrics(
            cpu_elapsed_ms=elapsed_ms,
            ram_current_bytes=current_mem,
            ram_peak_bytes=peak_mem,
        ),
    )


def format_diagnostic_text(report: DiagnosticReport) -> str:
    """Render a text-first, NVDA-friendly diagnostic dashboard."""
    if report.lang == "fa":
        lines = [
            f"[گزارش تشخیصی جهان | dir=\"{report.direction}\" | aria-live=\"{report.aria_live}\"]",
            f"نسخه طرحواره: {report.schema_version}",
            f"جمعیت: {report.population} | شهرها: {report.cities} | خانوارها: {report.households} | شخصیت‌ها (NPC): {report.npcs}",
            f"شرکت‌ها: {report.companies} | کسب‌وکارها: {report.businesses} | مشاغل: {report.jobs} | مکان‌ها: {report.locations}",
            f"خطوط حمل‌ونقل فعال: {report.transit_lines} | رویدادهای فعال: {report.active_events} | ماموریت‌های فعال: {report.active_missions}",
            f"وضعیت زیرساخت: {report.infrastructure_status or {'none': 0}}",
            f"سرمایه کل اقتصاد: {report.economy_total_capital} | درآمد کل: {report.economy_total_revenue}",
            f"نرخ بیکاری: {report.unemployment_rate_pct}%",
            f"تولید کل: {report.production_total} | مصرف کل: {report.consumption_total}",
            f"صف رویدادها: {report.event_queue_size}",
            f"خطاهای داده: {report.data_error_count} | هشدارها: {report.data_warning_count}",
            f"پروفایل اجرا: CPU {report.profile.cpu_elapsed_ms} ms | RAM جاری {report.profile.ram_current_bytes} B | اوج RAM {report.profile.ram_peak_bytes} B",
        ]
    else:
        lines = [
            f"[World Diagnostics Dashboard | dir=\"{report.direction}\" | aria-live=\"{report.aria_live}\"]",
            f"Schema Version: {report.schema_version}",
            f"Population: {report.population} | Cities: {report.cities} | Households: {report.households} | NPCs: {report.npcs}",
            f"Companies: {report.companies} | Businesses: {report.businesses} | Jobs: {report.jobs} | Locations: {report.locations}",
            f"Active Transit Lines: {report.transit_lines} | Active Events: {report.active_events} | Active Missions: {report.active_missions}",
            f"Infrastructure Status: {report.infrastructure_status or {'none': 0}}",
            f"Economy Total Capital: {report.economy_total_capital} | Total Revenue: {report.economy_total_revenue}",
            f"Unemployment Rate: {report.unemployment_rate_pct}%",
            f"Production Total: {report.production_total} | Consumption Total: {report.consumption_total}",
            f"Event Queue Size: {report.event_queue_size}",
            f"Data Errors: {report.data_error_count} | Warnings: {report.data_warning_count}",
            f"Profiler: CPU {report.profile.cpu_elapsed_ms} ms | RAM Current {report.profile.ram_current_bytes} B | RAM Peak {report.profile.ram_peak_bytes} B",
        ]
    return "\n".join(lines)


def export_report_json(report: DiagnosticReport, path: str | Path) -> Path:
    """Export the diagnostic report as formatted JSON."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def export_report_markdown(report: DiagnosticReport, path: str | Path) -> Path:
    """Export the diagnostic report as accessible Markdown."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    title = "گزارش تشخیصی جهان" if report.lang == "fa" else "World Diagnostics Report"
    md = "\n".join(
        [
            f"# {title}",
            "",
            f"- `schema_version`: `{report.schema_version}`",
            f"- `lang`: `{report.lang}` | `dir`: `\"{report.direction}\"` | `aria-live`: `\"{report.aria_live}\"`",
            "",
            "```text",
            format_diagnostic_text(report),
            "```",
            "",
        ]
    )
    out.write_text(md, encoding="utf-8")
    return out
