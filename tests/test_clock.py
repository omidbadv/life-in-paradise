import pytest

from life_in_paradise.simulation.clock import SimulationClock


def test_clock_starts_at_first_day_midnight():
    clock = SimulationClock()
    assert clock.day == 1
    assert clock.time_label == "00:00"


def test_clock_advances_across_hour_and_day_boundaries():
    clock = SimulationClock()
    clock.advance(1500)
    assert clock.day == 2
    assert clock.time_label == "01:00"


def test_clock_rejects_negative_minutes():
    with pytest.raises(ValueError):
        SimulationClock().advance(-1)


def test_clock_rejects_non_integer_minutes():
    with pytest.raises(TypeError):
        SimulationClock().advance(1.5)
