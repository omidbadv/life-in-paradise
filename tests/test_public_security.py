from pathlib import Path

import pytest

from life_in_paradise.presentation import cli
from life_in_paradise.systems.security import PublicSecurity, SecurityError

ROOT = Path(__file__).resolve().parents[1]


def test_offence_is_recorded_as_allegation():
    security = PublicSecurity(ROOT)
    record = security.record_offence("p1", "theft", "city_paradise", minute=10)
    assert record["status"] == "alleged_pending_review"
    assert security.records_for("p1") == [record]


def test_unknown_references_are_rejected():
    security = PublicSecurity(ROOT)
    with pytest.raises(SecurityError):
        security.record_offence("p1", "nothing", "city_paradise", minute=0)
    with pytest.raises(SecurityError):
        security.station_at("nowhere")


def test_three_military_branches():
    assert [item["id"] for item in PublicSecurity(ROOT).branches] == ["army", "air_force", "navy"]


@pytest.mark.parametrize("language", ["fa", "en"])
def test_cli_commands(monkeypatch, capsys, language):
    commands = iter([
        "police laws", "police station city_paradise", "police report p1 theft city_paradise",
        "police records p1", "military status", "flights city_paradise", "quit",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    assert cli.run_cli(language) == 0
    output = capsys.readouterr().out
    assert "case_00001" in output
    assert ("خطا:" not in output) and ("Error:" not in output)
