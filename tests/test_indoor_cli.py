from pathlib import Path

from life_in_paradise.presentation import cli
from life_in_paradise.presentation.cli import run_cli


ROOT = Path(__file__).resolve().parents[1]


def test_cli_indoor_list_enter_look_move_and_exit(monkeypatch, capsys):
    monkeypatch.setattr(cli, "default_repository_root", lambda: ROOT)
    commands = iter([
        "indoor list",
        "indoor enter home",
        "indoor look",
        "indoor go bedroom",
        "indoor go main_entrance",
        "indoor exit",
        "quit",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    assert run_cli("fa") == 0
    output = capsys.readouterr().out

    assert "آپارتمان نمونه پردیس" in output
    assert "مسیرهای نزدیک" in output
    assert "به مقصد رسیدید" in output
    assert "از آپارتمان نمونه پردیس خارج شدید" in output


def test_cli_closing_a_door_blocks_movement_until_reopened(monkeypatch, capsys):
    monkeypatch.setattr(cli, "default_repository_root", lambda: ROOT)
    commands = iter([
        "indoor enter home",
        "indoor close foyer",
        "indoor go kitchen",
        "indoor open foyer",
        "indoor go kitchen",
        "quit",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    run_cli("fa")
    output = capsys.readouterr().out

    assert "درِ ورودی و کفش‌کن بسته شد" in output
    assert "No route exists" in output
    assert "درِ ورودی و کفش‌کن باز شد" in output
    assert "به مقصد رسیدید" in output


def test_cli_requires_explicit_entrance_for_shopping_mall(monkeypatch, capsys):
    monkeypatch.setattr(cli, "default_repository_root", lambda: ROOT)
    commands = iter(["indoor enter shopping_mall", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    run_cli("en")
    output = capsys.readouterr().out

    assert "Choose an entrance explicitly" in output
    assert "west_entrance" in output
    assert "east_entrance" in output
