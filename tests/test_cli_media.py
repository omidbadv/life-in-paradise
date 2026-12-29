from life_in_paradise.presentation import cli
from life_in_paradise.presentation.cli import run_cli


class FakeMedia:
    def summary(self):
        return {
            "national_radio": 14,
            "national_television": 15,
            "local_radio": 16870,
            "local_television": 2120,
            "settlements": 16870,
        }

    def national_channels(self, kind=None, language="fa"):
        return [{"id": "radio_news", "name": "رادیو خبر", "kind": "radio", "focus": "خبر"}]

    def local_media(self, reference, language="fa"):
        return {
            "settlement": {"id": reference, "name": "پردیس", "kind": "major_city"},
            "radio": {"id": "local_radio_city_pardis", "name": "رادیو پردیس", "focus": "خبر محلی"},
            "television": {"id": "local_tv_city_pardis", "name": "تلویزیون پردیس", "focus": "رویداد محلی"},
        }

    def schedule_at(self, channel_id, time, language="fa"):
        return {"channel": "رادیو خبر", "time": time, "program": "اخبار صبحگاهی", "genre": "news"}

    def local_news_notice(self, reference, language="fa"):
        return "برای این مکان خبر تأییدشده‌ای وجود ندارد."


def test_cli_media_commands_are_plain_text_and_cache_network(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "MediaNetwork", lambda _root: calls.append(True) or FakeMedia())
    commands = iter([
        "media status",
        "media radio",
        "media local city_pardis",
        "advance 600",
        "media schedule radio_news",
        "media schedule radio_news 07:30",
        "media news city_pardis",
        "quit",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))

    assert run_cli("fa") == 0
    output = capsys.readouterr().out
    assert "14 رادیوی سراسری" in output
    assert "رادیو خبر" in output
    assert "تلویزیون پردیس" in output
    assert "10:00" in output
    assert "07:30" in output
    assert "خبر تأییدشده‌ای" in output
    assert len(calls) == 1


def test_cli_unknown_language_falls_back_to_persian(monkeypatch, capsys):
    commands = iter(["quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    assert run_cli("fr") == 0
    output = capsys.readouterr().out
    assert "به Life in Paradise خوش آمدید." in output
