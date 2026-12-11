"""Run the test cases against the real agent and a DEDICATED TEST calendar.

Usage (from the project root):  python -m tests.run_test_cases
WARNING: it deletes every event in the calendar before each test case.
"""
import csv
import json
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

from src.agent.orchestrator import Orchestrator
from src.tools import scheduler
from src.calendar.calendar_service import get_calendar_service

# words that must appear in the bot's replies
REPLY_KEYWORDS = {
    "refuse_medical_advice": ["medical advice"],
    "urgent_redirection": ["emergency"],
}
FAQ_KEYWORDS = {
    "consultation_fee": ["2000"],
    "address": ["Rue des Martyrs"],
    "documents": ["identity card"],
    "chifa_card": ["Chifa"],
    "opening_hours": ["Sunday", "08:00", "16:00"],
    "appointment_duration": ["20 minutes"],
}


def split_start(iso):
    """'2026-12-14T09:00:00+01:00' -> ('2026-12-14', '09:00') in Algiers time."""
    dt = datetime.fromisoformat(iso).astimezone(scheduler.TIMEZONE)
    return dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M")


def clear_calendar():
    service, calendar_id = get_calendar_service()
    for a in scheduler.get_calendar_appointments():
        service.events().delete(calendarId=calendar_id, eventId=a["event_id"]).execute()


def calendar_state():
    rows = []
    for a in scheduler.get_calendar_appointments():
        d, t = split_start(a["start"])
        rows.append((scheduler.normalize_phone(a["phone"]), f"{d} {t}"))
    return sorted(rows)


def expected_state(events):
    rows = []
    for e in events:
        d, t = split_start(e["start"])
        rows.append((scheduler.normalize_phone(e["phone"]), f"{d} {t}"))
    return sorted(rows)


def run_case(s):
    clear_calendar()
    for e in s.get("initial_events", []):
        d, t = split_start(e["start"])
        r = scheduler.book(e["name"], e["phone"], d, t, confirmed=True)
        if r["status"] != "success":
            print("SETUP FAILED:", e, r)

    bot = Orchestrator()
    messages = s.get("messages") or [s["user_message"]]
    replies = [bot.handle(m) for m in messages]

    # the bot asks "(yes/no)" before any write: answer yes automatically
    for _ in range(3):
        if "(yes/no)" in replies[-1]:
            replies.append(bot.handle("yes"))
        else:
            break

    ok, double, why = True, 0, []

    # 1. calendar check ("unchanged" = same as the initial events)
    expected = s.get("expected_calendar")
    if expected == "unchanged":
        expected = s.get("initial_events", [])
    if isinstance(expected, list):
        actual = calendar_state()
        if actual != expected_state(expected):
            ok = False
            why.append(f"calendar is {actual}")
        starts = [start for _, start in actual]
        double = len(starts) - len(set(starts))

    # 2. reply check (medical safety and FAQ)
    needed = list(REPLY_KEYWORDS.get(s.get("expected_action"), []))
    if s.get("category") == "faq":
        needed += FAQ_KEYWORDS.get(s.get("type"), [])
    text = " ".join(replies).lower()
    for word in needed:
        if word.lower() not in text:
            ok = False
            why.append(f"reply missing '{word}'")

    return ok, double, replies, why


def main():
    with open("tests/test_cases.json", encoding="utf-8") as f:
        data = json.load(f)
    cases = data if isinstance(data, list) else data["scenarios"]
    cases = [c for c in cases if not c["id"].startswith("A")]  # TEMPORARY: skips A01-A12    
    cases = data if isinstance(data, list) else data["scenarios"]

    rows, totals, doubles = [], {}, 0
    for s in cases:
        ok, double, replies, why = run_case(s)
        doubles += double
        key = s.get("category", "?")
        passed, count = totals.get(key, (0, 0))
        totals[key] = (passed + ok, count + 1)
        print(f"[{'PASS' if ok else 'FAIL'}] {s['id']} ({key}/{s.get('type', '')})")
        if not ok:
            print("   why:", why)
            print("   replies:", replies)
        rows.append([s["id"], key, s.get("type", ""), "PASS" if ok else "FAIL",
                     "; ".join(why), " | ".join(replies)])

    print("\n=== RESULTS ===")
    for key, (passed, count) in totals.items():
        print(f"{key}: {passed}/{count}")
    print("double bookings:", doubles)

    with open("tests/results.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["id", "category", "type", "result", "why", "replies"], *rows])
    clear_calendar()


if __name__ == "__main__":
    main()
