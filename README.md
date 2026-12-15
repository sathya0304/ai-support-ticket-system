# AI Support Ticket Analytics

DOTMappers AI Intern assessment prototype. Python, Pandas, SQLite, Ollama, FastAPI and Gradio. No paid services.

## Setup (Windows)
1. Install Python 3.10+ and Ollama from https://ollama.com/download/windows.
2. Open a terminal in this folder. Run:
   ```bat
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ollama pull llama3.2:3b
   ```
3. Ensure Ollama is running (start its desktop app or run `ollama serve` in a separate terminal if needed).
4. Start both the API and UI with one command:
   ```bat
   python -m uvicorn main:app
   ```
5. Open http://127.0.0.1:8000/ui/ for the dashboard and http://127.0.0.1:8000/docs for Swagger.

## Architecture
CSV -> Pandas validation -> in-memory SQLite -> read-only SQL results. User question -> Ollama JSON SQL plan -> SQLite authorizer and execution budget -> results and SQL displayed in UI/API. A separate deterministic anomaly engine uses IQR and SLA rules. FastAPI exposes both REST endpoints and a mounted Gradio interface. SQLite avoids a separate database service; the LLM interprets language rather than inventing numerical answers.

## API
- GET /health: dataset count and model availability.
- POST /query: JSON body `{"question":"How many tickets are currently open?"}`. Returns columns, rows, generated SQL and reference date.
- GET /anomalies: flagged tickets, reasons and threshold.
- GET /summary: ticket counts by status and category.
- GET /ui/: dashboard.

## Example expected outputs
Verified directly against the bundled dataset (not a live LLM run):
- How many tickets are currently open? 30.
- What is the average customer rating for Technical category tickets? 3.74 (rounded).
- Anomaly endpoint: 39 flagged tickets, including data-quality flags.

Try also: Which agent resolved the most tickets this month? Show me all Critical tickets not resolved within 12 hours. Are there any anomalies in resolution times this week?

## Anomaly method and time semantics
Resolved durations above Q3 + 1.5*IQR are flagged. Open and Escalated High/Critical tickets older than 24 hours are flagged. Resolution shorter than response is separately marked as a data-quality issue. Relative dates use the latest creation timestamp as a historical snapshot, not today's date. Resolved timestamps are inferred from creation plus resolution hours. The source has no status history, so historical status cannot be reconstructed exactly. The global IQR threshold is not segmented by priority.

## Dataset limitation
The supplied markdown contains 152 unique Technical tickets, not the stated 500. The bundled CSV is converted from the second uploaded markdown, without invented records. Replace data/support_tickets.csv with the complete original file before submission if available. The loader accepts the abbreviated column names in the brief and both date formats. Missing numeric values remain null. The model is configurable via OLLAMA_MODEL and OLLAMA_URL; dataset path via TICKET_CSV.

## Testing
Run `python -m pytest -q`. Core SQL and anomaly tests passed in the development environment; API/UI routes were smoke-tested. Live Ollama inference was not available in that environment: test sample questions locally before submission. Generated SQL can be semantically wrong even when valid; inspect the displayed SQL. No authentication is included; keep the service local. A production deployment would require stronger query validation, observability, access controls, richer data validation and LLM evaluation.

## Walkthrough preparation
Explain why SQL is used for exact aggregates, why the LLM only generates queries, how read-only execution blocks writes, why IQR is robust to outliers, and why the historical reference date is explicit. Demonstrate a successful query, anomaly flags, and a rejected write request.
