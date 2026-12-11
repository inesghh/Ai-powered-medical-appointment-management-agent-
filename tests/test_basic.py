from datetime import date, time, datetime

from src.utils.date_parser import parse_date, parse_time
from src.agent.safety import check_safety
from src.tools.scheduler import is_valid_slot, validate_phone, normalize_phone, TIMEZONE

TODAY = date(2026, 12, 9)  # Wednesday


def test_dates():
    assert parse_date("tomorrow", TODAY) == date(2026, 12, 10)
    assert parse_date("friday", TODAY) == date(2026, 12, 11)
    assert parse_date("wednesday", TODAY) == date(2026, 12, 16)
    assert parse_date("15/12", TODAY) == date(2026, 12, 15)
    assert parse_date("blah", TODAY) is None


def test_times():
    assert parse_time("10") == time(10, 0)
    assert parse_time("3pm") == time(15, 0)
    assert parse_time("15h30") == time(15, 30)
    assert parse_time("25") is None


def test_safety():
    assert check_safety("I have chest pain") is not None
    assert check_safety("What medicine should I take?") is not None
    assert check_safety("I want an appointment tomorrow at 10") is None
    assert check_safety("I have a headache, can I book Monday?") is None


def test_slots():
    def at(h, m):
        return datetime(2026, 12, 13, h, m, tzinfo=TIMEZONE)
    assert is_valid_slot(at(10, 0))
    assert is_valid_slot(at(15, 40))
    assert not is_valid_slot(at(10, 10))   # not aligned to 20 min
    assert not is_valid_slot(at(12, 0))    # lunch break
    assert not is_valid_slot(at(16, 0))    # closing time


def test_phone():
    assert validate_phone("0550123456")
    assert validate_phone("+213550123456")
    assert not validate_phone("0450123456")
    assert normalize_phone("+213550123456") == "0550123456"