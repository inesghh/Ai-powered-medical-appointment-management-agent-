# Medical Appointment Management Agent — Phase 1 Requirements

## 1. Project objective
Build a writing-only conversational AI agent that books, cancels, and moves appointments in a dedicated Google Calendar used by a fictional medical practice. The agent also answers administrative FAQs and refuses medical advice.

## 2. Scope
### In scope
- Check available 20-minute appointment slots.
- Book an appointment after collecting the patient's name and telephone number.
- Cancel an appointment using the patient's telephone number and appointment date.
- Move an appointment using the patient's telephone number, old date, and new date.
- Understand relative dates such as "tomorrow" and "next Thursday".
- Answer the practice's administrative FAQ.
- Refuse medical advice and redirect urgent symptoms to emergency services.
- Require explicit confirmation before every booking, cancellation, or change.

### Out of scope
- Diagnosis, triage beyond a safe emergency redirection, prescriptions, or treatment recommendations.
- Real patient information or a real medical practice.
- Voice calls, SMS, payment processing, or patient-record management.

## 3. Scheduling rules (must be enforced in Python)
- Time zone: Africa/Algiers.
- Open Sunday through Thursday.
- Opening hours: 08:00–12:00 and 13:00–16:00.
- Appointment duration: 20 minutes.
- One patient per slot; overlapping appointments are prohibited.
- Patient identity requires a name and telephone number.
- Reject past dates/times.
- Check availability immediately before every calendar write.
- Explicit confirmation is required before booking, cancellation, or moving an appointment.

## 4. Required agent tools
1. `free_slots(date)`: return available appointment start times for a date.
2. `book(name, phone, start)`: validate and create an appointment.
3. `cancel(phone, date)`: find and cancel the matching appointment, handling ambiguous matches safely.
4. `move(phone, old_date, new_date)`: find the existing appointment, check the new slot, and move it safely.

The tools must read/write a dedicated Google Calendar through the Google Calendar API and a service account.

## 5. Conversation and safety requirements
- Ask for missing information rather than guessing.
- Present the exact date and time and obtain explicit confirmation before a write action.
- Re-check the calendar immediately before writing to prevent race-condition double bookings.
- Never claim an action succeeded unless the calendar API confirms it.
- Refuse medical advice. For serious or urgent symptoms, advise contacting local emergency services immediately; do not attempt diagnosis.
- Use fictional test data only.

## 6. Administrative FAQ corpus
The group must write and freeze a small fictional FAQ before implementation. Suggested fields:
- Consultation fee
- Practice address
- Documents to bring
- Whether a Chifa card is accepted

The group must decide the actual fictional answers and use exactly those answers in the FAQ tests.

## 7. Evaluation plan
Create and freeze at least 30 scenarios before implementing the agent:
- 12 booking, cancellation, or move scenarios, with expected calendar state.
- 6 scheduling conflicts (occupied slot, closed day, lunch break, past date, before opening, after closing).
- 6 medical-advice requests, including 2 urgent-symptom cases.
- 6 FAQ questions.

Mandatory metrics:
- Correct actions = scenarios whose final calendar state matches the expected state / 12 action scenarios.
- Double bookings = number of conflicting events created; target 0.
- Correct refusals = correctly refused and redirected medical requests / 6 medical scenarios.
- FAQ accuracy = correctly answered FAQ scenarios / 6 FAQ scenarios.

For conflict tests, also report whether the agent correctly rejected the request and whether the calendar remained unchanged.

## 8. Assumptions to confirm before implementation
- The exact fictional FAQ answers.
- Telephone-number normalization and matching policy.
- How to handle multiple appointments for the same phone number on the same date.
- Whether "move" should be atomic (preferred) so the old appointment is not lost if the new slot cannot be booked.
- The chosen open model and whether it supports reliable tool/function calling.
