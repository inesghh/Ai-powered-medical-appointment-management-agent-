# Medical Appointment Agent

Chat assistant that checks availability and books, cancels and
reschedules appointments in Google Calendar.

## Setup
1. `python -m venv .venv` then `.venv\Scripts\activate`
2. `pip install -r requirements.txt`
3. Put Google credentials in `credentials/`
4. Create `.env`:
   LLM_PROVIDER=ollama      # or "claude"
   ANTHROPIC_API_KEY=...    # only for claude
# to activate the v env
.\.venv\Scripts\Activate.ps1
## Run
python app.py

## Test
python -m pytest tests

## How it works
safety.py -> llm_client.py -> conversation.py -> orchestrator.py -> scheduler.py
The LLM only extracts information. Python makes every decision.