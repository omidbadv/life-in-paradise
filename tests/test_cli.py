from life_in_paradise.presentation.cli import run_cli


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
