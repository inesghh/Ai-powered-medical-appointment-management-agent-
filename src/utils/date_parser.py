import re
from datetime import date, time, timedelta

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday"]


def parse_date(text, today=None):
    """'tomorrow', 'monday', '2026-12-15', '15/12' -> date or None"""
    if not text:
        return None
    text = str(text).strip().lower()
    today = today or date.today()

    if text == "today":
        return today
    if text == "tomorrow":
        return today + timedelta(days=1)

    # 2026-12-15
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None

    # 15/12 or 15/12/2026 (day first)
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?", text)
    if m:
        try:
            d = date(int(m[3] or today.year), int(m[2]), int(m[1]))
            if not m[3] and d < today:
                d = d.replace(year=today.year + 1)
            return d
        except ValueError:
            return None

    # monday, next monday
    name = text.replace("next ", "").strip()
    if name in WEEKDAYS:
        days_ahead = (WEEKDAYS.index(name) - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        return today + timedelta(days=days_ahead)

    return None


def parse_time(text):
    """'10', '10:30', '10am', '3pm', '15h30' -> time or None"""
    if not text:
        return None
    text = str(text).strip().lower().replace(" ", "")

    m = re.fullmatch(r"(\d{1,2})(?:[:h](\d{2}))?(am|pm)?", text)
    if not m:
        return None
    hour, minute, ampm = int(m[1]), int(m[2] or 0), m[3]

    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0

    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)