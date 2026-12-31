"""World DevTools (Package I) for omidbadv/life-in-paradise.

Grand Autonomous World Expansion — Chapters 15–16 & 18, Sections 44–47 & 50–52:
- Content Pack Manager & Template Validator (`content_packs.py`)
- Developer Diagnostics Dashboard & Profiler (`diagnostics_dashboard.py`)
- Sandboxed Multi-Year Scenario Simulator (`scenario_simulator.py`)
- Bilingual (`fa`/`en`) NVDA-friendly CLI (`cli.py`)

Pure Python standard library, zero external dependencies, Decimal economic precision.
"""

from .content_packs import (
    ENTITY_TYPES,
    SCHEMA_VERSION,
    ContentPack,
    ContentPackManager,
    EntityTemplateRegistry,
    ValidationIssue,
    ValidationReport,
    apply_delta_state,
    compute_delta_state,
    validate_world_data,
)
from .diagnostics_dashboard import (
    DiagnosticReport,
    ProfileMetrics,
    build_diagnostic_report,
    export_report_json,
    export_report_markdown,
    format_diagnostic_text,
)
from .scenario_simulator import (
    SCENARIO_NAMES,
    ScenarioComparison,
    ScenarioResult,
    YearlySnapshot,
    run_scenario_simulation,
    save_scenario_report,
)

__all__ = [
    "SCHEMA_VERSION",
    "ENTITY_TYPES",
    "SCENARIO_NAMES",
    "ContentPack",
    "ContentPackManager",
    "EntityTemplateRegistry",
    "ValidationIssue",
    "ValidationReport",
    "validate_world_data",
    "compute_delta_state",
    "apply_delta_state",
    "ProfileMetrics",
    "DiagnosticReport",
    "build_diagnostic_report",
    "format_diagnostic_text",
    "export_report_json",
    "export_report_markdown",
    "YearlySnapshot",
    "ScenarioResult",
    "ScenarioComparison",
    "run_scenario_simulation",
    "save_scenario_report",
]
