# Conference & Paper Review Management System

A full-stack CRUD web application and CLI tool built with **FastAPI**, **SQLAlchemy**, and **PostgreSQL (Neon)** for managing academic conferences, tracks, users (authors & reviewers), paper submissions, versions, peer reviews, and presentation sessions.

- **Live Web App:** https://db-as3-alen.onrender.com/
- **Interactive API Docs (Swagger UI):** https://db-as3-alen.onrender.com/docs

---

## Notes

- **Initial Cold-Start Delay (~30–40s):** The web service is hosted on Render's free tier, which spins down after 15 minutes of inactivity. If the site has been idle, the first page load takes roughly 30–40 seconds to wake up; subsequent requests respond immediately.
- **Persistent Cloud Database:** Both the hosted web service and the local CLI (`main.py`) connect to the same Neon PostgreSQL database. Any changes made through the web interface persist across reloads.
- **UI Input Behavior:**
  - When clicking **`+Ver`** on a paper row to register a new revision, enter a plain integer (e.g., `2` for `v2`).
  - Comma-separated fields (such as **Author IDs** and **Keywords**) automatically trim whitespace; the first Author ID listed is marked as the corresponding author.

---

## Business Rules & Constraints

In addition to database-level foreign keys, `CHECK` constraints, and unique constraints (such as preventing duplicate reviews by the same reviewer on the same paper), the application enforces two domain-specific validation rules (`400 Bad Request`):

1. **Self-Review Prevention:** A reviewer cannot submit or update a review for a paper if their `user_id` is listed among that paper's authors.
2. **Session-Conference Compatibility:** A paper can only be assigned to a presentation session if its status is `accepted`, and the chosen session's `conference_id` must match the `conference_id` of the paper's track.

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `schema_seed.sql` | PostgreSQL DDL (`CREATE TABLE`, constraints, indexes) and initial seed data. |
| `main.py` | SQLAlchemy ORM models, CLI application (CRUD, transactions, analytical queries), and database reset utility. |
| `api.py` | FastAPI backend endpoints and embedded HTML/CSS/JS frontend dashboard. |
| `requirements.txt` | Python dependencies (`fastapi`, `uvicorn`, `sqlalchemy`, `psycopg2-binary`). |

---

## Running Locally

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure the database connection:**
   By default, `main.py` and `api.py` connect to the configured PostgreSQL instance. To override it with another database:
   ```bash
   export DATABASE_URL="postgresql+psycopg2://<user>:<password>@<host>/<dbname>?sslmode=require"
   ```
   *(On Windows PowerShell: `$env:DATABASE_URL="postgresql+psycopg2://..."`)*

3. **Start the web server:**
   ```bash
   uvicorn api:app --reload
   ```
   Open `[http://127.0.0.1:8000/](http://127.0.0.1:8000/)` in your browser.

4. **Run the CLI tool / Reset seed data:**
   ```bash
   python main.py
   ```
   *(Select option `9` in the CLI menu to re-run `schema_seed.sql` and restore the initial dataset.)*