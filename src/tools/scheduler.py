from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
import re

from src.calendar.calendar_service import (
    get_calendar_service,
    get_events,
    convert_events_to_appointments,
    create_event,
)

# ==========================================
# CONFIGURATION
# ==========================================

TIMEZONE = ZoneInfo("Africa/Algiers")

# Python weekday: Monday=0 ... Sunday=6 -> Sun to Thu
WORKING_DAYS = {6, 0, 1, 2, 3}

SLOT_DURATION = timedelta(minutes=20)

WORKING_PERIODS = [
    (time(8, 0), time(12, 0)),
    (time(13, 0), time(16, 0)),
]


# ==========================================
# HELPERS
# ==========================================

def validate_name(name):
    return isinstance(name, str) and len(name.strip()) >= 2


def normalize_phone(phone):
    """+213550123456 -> 0550123456"""
    phone = phone.strip().replace(" ", "")
    return "0" + phone[4:] if phone.startswith("+213") else phone


def validate_phone(phone):
    if not isinstance(phone, str):
        return False
    return re.fullmatch(r"0[567]\d{8}", normalize_phone(phone)) is not None


def is_valid_slot(start):
    """True if start is inside working hours and aligned to 20-min slots."""
    for opening, closing in WORKING_PERIODS:
        o = datetime.combine(start.date(), opening, tzinfo=TIMEZONE)
        c = datetime.combine(start.date(), closing, tzinfo=TIMEZONE)
        if (
            o <= start
            and start + SLOT_DURATION <= c
            and (start - o) % SLOT_DURATION == timedelta(0)
        ):
            return True
    return False


def overlaps(start, appointment):
    """True if a slot starting at `start` overlaps an existing appointment."""
    existing_start = datetime.fromisoformat(appointment["start"])
    if existing_start.tzinfo is None:
        raise ValueError("Appointment start must include a timezone")
    existing_end = existing_start + SLOT_DURATION
    return start < existing_end and start + SLOT_DURATION > existing_start


def make_start(date_str, time_str):
    """'2026-12-15', '10:00' -> timezone-aware datetime (raises ValueError)."""
    return datetime.combine(
        date.fromisoformat(date_str),
        time.fromisoformat(time_str),
        tzinfo=TIMEZONE,
    )


def error(message):
    return {"status": "error", "message": message}


def get_calendar_appointments():
    service, calendar_id = get_calendar_service()
    events = get_events(service, calendar_id)
    return convert_events_to_appointments(events)


def same_patient(appointment, name, phone):
    return (
        appointment.get("name", "").strip().casefold() == name.strip().casefold()
        and normalize_phone(appointment.get("phone", "")) == normalize_phone(phone)
    )


# ==========================================
# FREE SLOTS
# ==========================================

def free_slots(date_str, appointments=None, now=None):
    requested_date = date.fromisoformat(date_str)

    if now is None:
        now = datetime.now(TIMEZONE)
    elif now.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    if requested_date.weekday() not in WORKING_DAYS:
        return []

    if appointments is None:
        appointments = get_calendar_appointments()

    available = []

    for opening, closing in WORKING_PERIODS:
        current = datetime.combine(requested_date, opening, tzinfo=TIMEZONE)
        end = datetime.combine(requested_date, closing, tzinfo=TIMEZONE)

        while current + SLOT_DURATION <= end:
            if current > now and not any(overlaps(current, a) for a in appointments):
                available.append(current.strftime("%H:%M"))
            current += SLOT_DURATION

    return available


# ==========================================
# BOOK
# ==========================================

def book(name, phone, date_str, time_str, confirmed=False):
    if not validate_name(name):
        return error("Please provide a valid patient name.")
    if not validate_phone(phone):
        return error("Please provide a valid Algerian mobile number.")

    try:
        start = make_start(date_str, time_str)
    except (ValueError, TypeError):
        return error("Invalid date or time format.")

    if start <= datetime.now(TIMEZONE):
        return error("You cannot book an appointment in the past.")
    if start.weekday() not in WORKING_DAYS:
        return error("The practice is closed on this day.")
    if not is_valid_slot(start):
        return error("This time is outside valid appointment slots.")

    try:
        appointments = get_calendar_appointments()
        if any(overlaps(start, a) for a in appointments):
            return error("This appointment slot is already occupied.")
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not check current appointments.")

    if not confirmed:
        return {
            "status": "confirmation_required",
            "message": f"Please confirm your appointment on {date_str} at {time_str}.",
        }

    new_appointment = {
        "name": name.strip(),
        "phone": normalize_phone(phone),
        "start": start.isoformat(),
        "duration_minutes": 20,
    }

    try:
        service, calendar_id = get_calendar_service()
        created_event = create_event(service, calendar_id, new_appointment)
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not save the appointment to Google Calendar.")

    new_appointment["event_id"] = created_event["id"]

    return {
        "status": "success",
        "message": "Appointment successfully booked!",
        "appointment": new_appointment,
    }


# ==========================================
# CANCEL
# ==========================================

def cancel(name, phone, date_str, time_str, confirmed=False):
    if not validate_name(name):
        return error("Invalid patient name.")
    if not validate_phone(phone):
        return error("Invalid phone number.")

    try:
        start = make_start(date_str, time_str)
    except (ValueError, TypeError):
        return error("Invalid date or time.")

    try:
        appointments = get_calendar_appointments()
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not retrieve current appointments.")

    found = None
    for a in appointments:
        if same_patient(a, name, phone) and datetime.fromisoformat(a["start"]) == start:
            found = a
            break

    if found is None:
        return error("No matching appointment was found.")

    if not confirmed:
        return {
            "status": "confirmation_required",
            "message": "Please confirm cancellation.",
            "appointment": found,
        }

    event_id = found.get("event_id")
    if not event_id:
        return error("Google Calendar event ID is missing.")

    try:
        service, calendar_id = get_calendar_service()
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not cancel the appointment in Google Calendar.")

    return {
        "status": "success",
        "message": "Appointment successfully cancelled!",
        "appointment": found,
    }


# ==========================================
# MOVE
# ==========================================

def move(name, phone, old_date_str, old_time_str,
         new_date_str, new_time_str, confirmed=False):
    if not validate_name(name):
        return error("Invalid patient name.")
    if not validate_phone(phone):
        return error("Invalid phone number.")

    try:
        old_start = make_start(old_date_str, old_time_str)
        new_start = make_start(new_date_str, new_time_str)
    except (ValueError, TypeError):
        return error("Invalid date or time.")

    if new_start <= datetime.now(TIMEZONE):
        return error("Cannot book a past time.")
    if new_start.weekday() not in WORKING_DAYS:
        return error("The clinic is closed on this day.")
    if not is_valid_slot(new_start):
        return error("The requested time is outside valid appointment slots.")

    try:
        appointments = get_calendar_appointments()
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not check current appointments.")

    old_appointment = None
    for a in appointments:
        if same_patient(a, name, phone) and datetime.fromisoformat(a["start"]) == old_start:
            old_appointment = a
            break

    if old_appointment is None:
        return error("Existing appointment not found.")

    try:
        for a in appointments:
            if a is old_appointment:
                continue
            if overlaps(new_start, a):
                return error("The requested time is already occupied.")
    except Exception as e:
        print("Appointment check error:", e)
        return error("Could not check current appointments.")

    if not confirmed:
        return {
            "status": "confirmation_required",
            "message": "Please confirm the appointment change.",
            "old_appointment": old_appointment,
            "new_start": new_start.isoformat(),
        }

    event_id = old_appointment.get("event_id")
    if not event_id:
        return error("Google Calendar event ID is missing.")

    try:
        service, calendar_id = get_calendar_service()
        event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()

        event["start"] = {"dateTime": new_start.isoformat(), "timeZone": "Africa/Algiers"}
        event["end"] = {
            "dateTime": (new_start + SLOT_DURATION).isoformat(),
            "timeZone": "Africa/Algiers",
        }

        service.events().update(
            calendarId=calendar_id, eventId=event_id, body=event
        ).execute()
    except Exception as e:
        print("Google Calendar error:", e)
        return error("Could not reschedule the appointment in Google Calendar.")

    updated = {**old_appointment, "start": new_start.isoformat()}

    return {
        "status": "success",
        "message": "Appointment successfully rescheduled!",
        "appointment": updated,
    }
