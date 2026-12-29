from life_in_paradise.presentation import cli
from life_in_paradise.presentation.cli import run_cli
from life_in_paradise.systems.national_services import NationalServicesError


def test_cli_help_status_advance_and_quit(monkeypatch, capsys):
    commands = iter(["status", "advance 90", "status", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    assert run_cli("en") == 0
    output = capsys.readouterr().out
    assert "Day 1, time 00:00" in output
    assert "Day 1, time 01:30" in output
    assert "Goodbye" in output


def test_cli_defaults_unknown_language_to_persian(monkeypatch, capsys):
    commands = iter(["quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    run_cli("xx")
    assert "به Life in Paradise خوش آمدید." in capsys.readouterr().out


def test_cli_exposes_national_health_status_and_caches_service_facade(monkeypatch, capsys):
    class FakeServices:
        def summary(self):
            return {
                "settlements": 16870,
                "hospitals": 174,
                "health_facilities": 17000,
                "airports": 60,
                "airlines": 6,
                "air_routes": 60,
                "islands": 30,
                "insurance_plans": 5,
            }

    calls = []
    monkeypatch.setattr(cli, "_service_system", lambda: calls.append(True) or FakeServices())
    commands = iter(["health status", "health status", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    run_cli("en")
    output = capsys.readouterr().out
    assert "16870 settlements" in output
    assert "174 hospitals" in output
    assert len(calls) == 1


def test_cli_reports_bad_service_command_without_crashing(monkeypatch, capsys):
    class FakeServices:
        def care_at(self, _location):
            raise NationalServicesError("Unknown location")

    monkeypatch.setattr(cli, "_service_system", lambda: FakeServices())
    commands = iter(["health at unknown-place", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    run_cli("en")
    assert "Error: Unknown location" in capsys.readouterr().out
