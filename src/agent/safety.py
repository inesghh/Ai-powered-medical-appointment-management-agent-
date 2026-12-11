import re

EMERGENCY_NUMBERS = "14 (Protection Civile) or 17 (Police)"  # verify for your region

EMERGENCY_PATTERNS = [
    r"chest pain", r"heart attack", r"can'?t breathe", r"cannot breathe",
    r"difficulty breathing", r"short(ness)? of breath", r"unconscious",
    r"passed out", r"severe bleeding", r"bleeding heavily", r"stroke",
    r"seizure", r"overdose", r"poison", r"choking", r"emergency",
    r"suicid", r"kill myself", r"want to die", r"end my life",
]

MEDICAL_ADVICE_PATTERNS = [
    r"what (medicine|medication|drug)", r"which (medicine|medication|drug)",
    r"\bdos(e|age)\b", r"should i take", r"can i take",
    r"diagnos", r"prescri", r"is it serious", r"what do i have",
    r"what should i do (about|for)",
]

EMERGENCY_REPLY = (
    "This sounds like it could be an emergency. Please call "
    f"{EMERGENCY_NUMBERS} or go to the nearest emergency room right now. "
    "If someone is with you, ask them to help you. I can't handle emergencies here."
)

MEDICAL_REPLY = (
    "I can't give medical advice or diagnoses. Only a doctor can do that. "
    "I'd be happy to book you an appointment, would you like that?"
)


def _matches(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text) for p in patterns)


def check_safety(message: str) -> str | None:
    """Return a fixed safe reply if the message is unsafe, else None."""
    text = message.lower()
    if _matches(text, EMERGENCY_PATTERNS):
        return EMERGENCY_REPLY
    if _matches(text, MEDICAL_ADVICE_PATTERNS):
        return MEDICAL_REPLY
    return None