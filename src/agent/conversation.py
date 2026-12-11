from src.utils.date_parser import parse_date, parse_time

FIELDS = ["name", "phone", "date", "time", "new_date", "new_time"]

REQUIRED = {
    "availability": ["date"],
    "book":   ["name", "phone", "date", "time"],
    "cancel": ["name", "phone", "date", "time"],
    "move":   ["name", "phone", "date", "time", "new_date", "new_time"],
}


class Conversation:
    def __init__(self):
        self.history = []   # chat messages sent to the LLM
        self.reset()

    def reset(self):
        self.intent = None
        self.data = {f: None for f in FIELDS}
        self.awaiting_confirmation = False

    def add_message(self, role, content):
        self.history.append({"role": role, "content": content})
        self.history = self.history[-10:]   # keep only recent messages

    def update(self, extracted):
        """Store what the LLM found. Returns fields Python couldn't understand."""
        invalid = []

        intent = extracted.get("intent")
        if intent in REQUIRED:
            self.intent = intent

        for field in FIELDS:
            value = extracted.get(field)
            if not value:
                continue

            if field in ("date", "new_date"):
                parsed = parse_date(value)
                value = parsed.isoformat() if parsed else None
            elif field in ("time", "new_time"):
                parsed = parse_time(value)
                value = parsed.strftime("%H:%M") if parsed else None
            else:
                value = str(value).strip()

            if value is None:
                invalid.append(field)
            elif value != self.data[field]:
                self.data[field] = value
                self.awaiting_confirmation = False   # info changed, ask again

        return invalid

    def missing(self):
        return [f for f in REQUIRED.get(self.intent, []) if not self.data[f]]