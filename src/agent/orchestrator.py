import re
from datetime import date, timedelta

from src.agent.llm_client import get_llm
from src.agent.conversation import Conversation
from src.agent.safety import check_safety, EMERGENCY_REPLY, MEDICAL_REPLY
from src.tools import scheduler

CLINIC_INFO = (
    "Clinic Demo, 12 Rue des Martyrs, Batna. "
    "Consultation fee: 2000 DZD. The Chifa card is accepted. "
    "Please bring your identity card and any previous medical documents. "
    "Open Sunday to Thursday, 08:00-12:00 and 13:00-16:00 (Africa/Algiers time). "
    "Each appointment lasts 20 minutes."
)



HELP_REPLY = (
    "I can check availability, book, cancel or reschedule an appointment. "
    "What would you like to do?"
)

YES = {"yes", "y", "yeah", "yep", "ok", "okay", "confirm", "sure", "correct"}
NO = {"no", "n", "nope", "stop"}

PROMPTS = {
    "name": "What is your full name?",
    "phone": "What is your phone number?",
    "date": "Which date?",
    "time": "At what time?",
    "new_date": "Which new date would you like?",
    "new_time": "At what new time?",
}
MOVE_PROMPTS = {
    "date": "What is the date of your current appointment?",
    "time": "What is the time of your current appointment?",
}

def build_system_prompt():
    today = date.today()
    tomorrow = (today + timedelta(days=1)).isoformat()
    upcoming = "\n".join(
        (today + timedelta(days=i)).strftime("%A %Y-%m-%d") for i in range(15)
    )   
    return f"""You extract information from a patient's messages for a clinic appointment system.
Today is {today.strftime('%A %Y-%m-%d')}.
Calendar of the next days:
{upcoming}
A weekday name alone means the next upcoming one. Copy the date from this calendar.77
Reply ONLY with a JSON object, no other text:
{{"intent": "book|cancel|move|availability|info|medical|emergency|other", "name": null, "phone": null, "date": null, "time": null, "new_date": null, "new_time": null}}

Rules:
- Use null for anything the patient did not say.
- Use the earlier messages to understand short answers (e.g. "10" after "At what time?" means time).
- "date" and "time" are the appointment date/time. For rescheduling, "date"/"time" are the CURRENT appointment and "new_date"/"new_time" are the NEW one.
- Always return dates as YYYY-MM-DD and times as HH:MM (24 hours). Work out words like "tomorrow" or "next Monday" from today's date.
- Never invent a name or phone number.
- "info" = questions about the clinic (fees, address, documents to bring, Chifa card, hours, appointment length).
- "medical" = asking for a diagnosis, medicine, treatment, exercises, or what symptoms or test results mean.
- "emergency" = urgent symptoms or someone in danger.

Example: "book me tomorrow at 10" -> {{"intent": "book", "name": null, "phone": null, "date": "{tomorrow}", "time": "10:00", "new_date": null, "new_time": null}}"""
def yes_or_no(message):
    words = re.sub(r"[^a-z ]", "", message.lower()).split()
    if not words or len(words) > 3:
        return None
    if words[0] in YES:
        return True
    if words[0] in NO:
        return False
    return None


class Orchestrator:
    def __init__(self):
        self.llm = get_llm()
        self.conv = Conversation()
        self.asked = None

    # ---------- main entry ----------
    def handle(self, message):
        reply = self._handle(message)
        self.conv.add_message("user", message)
        self.conv.add_message("assistant", reply)
        return reply

    def _handle(self, message):
        conv = self.conv

        # 1. Safety first (plain Python, no LLM)
        safe_reply = check_safety(message)
        if safe_reply:
            return safe_reply

        # 2. Waiting for yes/no?
        if conv.awaiting_confirmation:
            answer = yes_or_no(message)
            if answer is True:
                return self._execute(confirmed=True)
            if answer is False:
                conv.reset()
                return "Okay, I did not change anything. How else can I help?"

        # 3. Ask the LLM to extract info
        history = conv.history + [{"role": "user", "content": message}]
        extracted = self.llm.chat_json(build_system_prompt(), history)
        invalid = conv.update(extracted)
        print("LLM:", extracted)  # debug, remove later

        # Python fallbacks: don't trust a small LLM for phone and name
        digits = re.sub(r"[\s.-]", "", message)
        m = re.search(r"(\+213|0)[567]\d{8}", digits)
        if m:
            extracted["phone"] = m.group(0)
        if not extracted:
            return "Sorry, I didn't understand that. Could you rephrase?"
        #safety answers from the llm 
        if extracted.get("intent") == "emergency":
            return EMERGENCY_REPLY
        if extracted.get("intent") == "medical":
            return MEDICAL_REPLY
        
        if self.asked == "name" and not extracted.get("name"):
            if re.fullmatch(r"[A-Za-z' -]{2,40}", message.strip()):
                extracted["name"] = message.strip()
        # 4. Decide what to say
        if invalid:
            return "Sorry, I did not understand the " + " and ".join(
                f.replace("_", " ") for f in invalid
            ) + ". Could you write it again?"

        if extracted.get("intent") == "info":
            return CLINIC_INFO

        if conv.intent is None:
            return HELP_REPLY

        missing = conv.missing()
        if missing:
            field = missing[0]
            self.asked = field
            if conv.intent == "move" and field in MOVE_PROMPTS:
                return MOVE_PROMPTS[field]
            return PROMPTS[field]
        self.asked = None

        return self._execute(confirmed=False)

    # ---------- call the scheduler ----------
    def _execute(self, confirmed):
        conv = self.conv
        d = conv.data

        if conv.intent == "availability":
            slots = scheduler.free_slots(d["date"])
            conv.intent = None  # keep the date, so "book 10:00" works next
            if not slots:
                return f"No free slots on {d['date']} (closed or fully booked)."
            return f"Free slots on {d['date']}: " + ", ".join(slots)

        if conv.intent == "book":
            result = scheduler.book(
                d["name"], d["phone"], d["date"], d["time"], confirmed=confirmed
            )
            summary = f"book an appointment for {d['name']} on {d['date']} at {d['time']}"

        elif conv.intent == "cancel":
            result = scheduler.cancel(
                d["name"], d["phone"], d["date"], d["time"], confirmed=confirmed
            )
            summary = f"cancel the appointment of {d['name']} on {d['date']} at {d['time']}"

        else:  # move
            result = scheduler.move(
                d["name"], d["phone"], d["date"], d["time"],
                d["new_date"], d["new_time"], confirmed=confirmed,
            )
            summary = (
                f"move the appointment of {d['name']} from {d['date']} at {d['time']} "
                f"to {d['new_date']} at {d['new_time']}"
            )

        status = result["status"]

        if status == "confirmation_required":
            conv.awaiting_confirmation = True
            return f"Please confirm: {summary}. (yes/no)"

        if status == "success":
            conv.reset()
            return result["message"]

        # error: show the reason and start fresh
        conv.reset()
        return f"{result['message']} Please tell me what you would like to do."