"""Minimal keyboard-first command line shell."""

from life_in_paradise.simulation.clock import SimulationClock


MESSAGES = {
    "fa": {
        "welcome": "به Life in Paradise خوش آمدید.",
        "help": "فرمان‌ها: help، status، advance <minutes>، quit",
        "status": "روز {day}، ساعت {time}",
        "advanced": "زمان جهان جلو رفت. روز {day}، ساعت {time}",
        "invalid": "فرمان نامعتبر است. برای راهنما help را وارد کنید.",
        "bad_minutes": "تعداد دقیقه باید یک عدد صحیح نامنفی باشد.",
        "bye": "تا دیدار بعد. بدرود!",
    },
    "en": {
        "welcome": "Welcome to Life in Paradise.",
        "help": "Commands: help, status, advance <minutes>, quit",
        "status": "Day {day}, time {time}",
        "advanced": "World time advanced. Day {day}, time {time}",
        "invalid": "Unknown command. Type help for available commands.",
        "bad_minutes": "Minutes must be a non-negative whole number.",
        "bye": "Until next time. Goodbye!",
    },
}


def run_cli(language: str = "fa") -> int:
    """Run the initial text interface; audio backends will be added separately."""
    messages = MESSAGES.get(language, MESSAGES["fa"])
    clock = SimulationClock()

    print(messages["welcome"])
    print(messages["help"])

    while True:
        try:
            command = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print(messages["bye"])
            return 0

        if not command:
            continue

        parts = command.split()
        action = parts[0].casefold()

        if action in {"quit", "exit"}:
            print(messages["bye"])
            return 0
        if action == "help" and len(parts) == 1:
            print(messages["help"])
            continue
        if action == "status" and len(parts) == 1:
            print(messages["status"].format(day=clock.day, time=clock.time_label))
            continue
        if action == "advance" and len(parts) == 2:
            try:
                minutes = int(parts[1])
                clock.advance(minutes)
            except (ValueError, TypeError):
                print(messages["bad_minutes"])
                continue
            print(messages["advanced"].format(day=clock.day, time=clock.time_label))
            continue

        print(messages["invalid"])


def main() -> int:
    """Console script entry point."""
    return run_cli()
