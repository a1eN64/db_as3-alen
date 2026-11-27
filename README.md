# Conference & Paper Review Management System

A full-stack CRUD web application and CLI tool built with **FastAPI**, **SQLAlchemy**, and **PostgreSQL (Neon)** for managing academic conferences, tracks, users (authors & reviewers), paper submissions, versions, peer reviews, and presentation sessions.

- **Live Web App:** https://db-as3-alen.onrender.com/
- **Interactive API Docs (Swagger UI):** https://db-as3-alen.onrender.com/docs

---

## Software Versions

- **Python:** 3.13.6
- **PostgreSQL:** 16+ (hosted on Neon)
- **SQLAlchemy:** 2.0+
- **FastAPI:** 0.115+
- **Uvicorn:** 0.32+
- **psycopg2-binary:** 2.9+

---

## Notes

- **Initial Cold-Start Delay (~30–40s):** The web service is hosted on Render's free tier, which spins down after 15 minutes of inactivity. If the site has been idle, the first page load takes roughly 30–40 seconds to wake up; subsequent requests respond immediately.
- **Persistent Cloud Database:** Both the hosted web service and the local CLI (`main.py`) connect to the same Neon PostgreSQL database. Any changes made through the web interface persist across reloads.
- **UI Input Behavior:**
  - When clicking **`+Ver`** on a paper row to register a new revision, enter a plain integer (e.g., `2` for `v2`).
  - Comma-separated fields (such as **Author IDs** and **Keywords**) automatically trim whitespace; the first Author ID listed is marked as the corresponding author.

---

## Schema, Keys & View

The database consists of 15 normalized tables and 1 view (`accepted_paper_schedule`):

| Table | Primary Key | Foreign Keys & Referential Actions |
| :--- | :--- | :--- |
| `app_user` | `user_id` | — |
| `author` | `author_id` | `author_id` $\rightarrow$ `app_user(user_id)` (`ON DELETE CASCADE`) |
| `author_research_area` | `(author_id, area_label)` | `author_id` $\rightarrow$ `author(author_id)` (`ON DELETE CASCADE`) |
| `reviewer` | `reviewer_id` | `reviewer_id` $\rightarrow$ `app_user(user_id)` (`ON DELETE CASCADE`) |
| `reviewer_expertise` | `(reviewer_id, area_label)` | `reviewer_id` $\rightarrow$ `reviewer(reviewer_id)` (`ON DELETE CASCADE`) |
| `conference` | `conference_id` | — |
| `conference_host` | `(conference_id, host_name)` | `conference_id` $\rightarrow$ `conference(conference_id)` (`ON DELETE CASCADE`) |
| `conference_reviewer` | `(conference_id, reviewer_id)` | `conference_id` $\rightarrow$ `conference(conference_id)` (`ON DELETE CASCADE`), `reviewer_id` $\rightarrow$ `reviewer(reviewer_id)` (`ON DELETE CASCADE`) |
| `track` | `track_id` | `conference_id` $\rightarrow$ `conference(conference_id)` (`ON DELETE RESTRICT`), `coordinator_id` $\rightarrow$ `reviewer(reviewer_id)` (`ON DELETE RESTRICT`) |
| `conference_session` | `session_id` | `conference_id` $\rightarrow$ `conference(conference_id)` (`ON DELETE RESTRICT`), `chair_id` $\rightarrow$ `reviewer(reviewer_id)` (`ON DELETE RESTRICT`) |
| `paper` | `paper_id` | `track_id` $\rightarrow$ `track(track_id)` (`ON DELETE RESTRICT`), `session_id` $\rightarrow$ `conference_session(session_id)` (`ON DELETE SET NULL`) |
| `paper_keyword` | `(paper_id, keyword)` | `paper_id` $\rightarrow$ `paper(paper_id)` (`ON DELETE CASCADE`) |
| `paper_author` | `(paper_id, author_id)` | `paper_id` $\rightarrow$ `paper(paper_id)` (`ON DELETE CASCADE`), `author_id` $\rightarrow$ `author(author_id)` (`ON DELETE RESTRICT`) |
| `paper_version` | `(paper_id, version_no)` | `paper_id` $\rightarrow$ `paper(paper_id)` (`ON DELETE CASCADE`) |
| `review` | `review_id` | `paper_id` $\rightarrow$ `paper(paper_id)` (`ON DELETE CASCADE`), `reviewer_id` $\rightarrow$ `reviewer(reviewer_id)` (`ON DELETE RESTRICT`) |

- **Database View (`accepted_paper_schedule`):** Joins `paper`, `track`, `conference`, `conference_session`, `app_user` (chair), and `paper_author` (`is_corresponding = TRUE`) to display all session-assigned accepted papers ordered by `conference_id`, `session_date`, `start_time`, `session_id`, and `paper_id`.

---

## Business Rules & Constraints

### Required Database-Level Constraints (`schema_seed.sql`)
- **Uniqueness:** `app_user(email)`, `paper_author(paper_id, author_position)`, and `review(paper_id, reviewer_id)` (at most one completed review per reviewer per paper).
- **Value & Domain Checks:**
  - `paper.status` $\in$ `{'submitted', 'under review', 'accepted', 'rejected', 'withdrawn'}`
  - `review.overall_score` $\in [1, 5]$ and `review.recommendation` $\in$ `{'accept', 'reject'}`
  - `paper_author.author_position > 0` and `paper_version.version_no > 0`
  - `reviewer.years_experience >= 0`
  - `conference.end_date >= conference.start_date` and `conference_session.end_time > conference_session.start_time`

### Required Application-Level Checks (`api.py`)
Both rules are enforced transactionally in the FastAPI backend and return `400 Bad Request` on violation:
1. **Self-Review Prevention:** Rejects creating/updating a review if `reviewer_id` matches any `author_id` on that paper, and rejects updating a paper's authors if an existing reviewer would become an author.
2. **Session-Conference Compatibility:** Rejects assigning a session (or changing a paper's status/track/session) unless `paper.status == 'accepted'` and the session's `conference_id` matches the track's `conference_id`.

### Optional Business Rules & Enforcement Status
| Optional Business Rule | Enforced in App? | Details |
| :--- | :--- | :--- |
| Every user has at least an Author or Reviewer role | **Yes** | `api.py` rejects creating/updating a user unless Author and/or Reviewer is selected; satisfied in seed data. |
| Exactly one corresponding author per paper | **Yes** | `api.py` assigns `is_corresponding = TRUE` to the first listed author (`author_position = 1`) and `FALSE` to all others; satisfied in seed data. |
| Track coordinators & session chairs belong to the conference's reviewer pool | **Data-only** | Maintained across all seed records in `schema_seed.sql`; not restricted via composite foreign keys in the web form so any valid reviewer can be selected. |
| Completed reviews only (`overall_score` & `recommendation` required) | **Yes** | Enforced via `NOT NULL` and `CHECK` constraints in PostgreSQL and required fields in FastAPI. |

---

## Design Assumptions

- **Overlapping Subtypes:** Users may act simultaneously as Authors and Reviewers (`author` and `reviewer` share `user_id` as PK/FK).
- **Multivalued Attributes:** Author research areas, reviewer expertise areas, conference hosts, and paper keywords are normalized into separate child tables rather than comma-separated columns.
- **Paper File Storage:** Actual PDF uploads are omitted; `paper_version.file_location` stores logical storage paths (e.g., `/storage/papers/paper1_v1.pdf`).
- **Deletion Semantics:** Deleting a paper cascades to its versions, keywords, authorship rows, and reviews (`ON DELETE CASCADE`). Deleting a conference or track with dependent papers is blocked (`ON DELETE RESTRICT`), preventing orphaned records or accidental deletion of independent users.
- **Alternative CLI Database Restoration:** Besides running `python main.py` and selecting option `9`, the database can be restored directly via `psql "$DATABASE_URL" -f schema_seed.sql`.

---

## Part 2 Query Parameter Values (`main.py`)

All mutations and queries in `main.py` execute with bound SQLAlchemy parameters (`text()`):

| Task | Operation | Bound Parameter Values |
| :--- | :--- | :--- |
| **3.1** | Update Arman Armanov's phone number | `email = 'arman.armanov@example.com'`, `new_phone = '+77773414141'` |
| **3.2** | Conditional review deadline extension | `city = 'Astana'` (`+7 days`), otherwise (`+3 days`) |
| **4.1** | Delete withdrawn papers by Amina Aminova | `email = 'amina.aminova@example.com'`, `status = 'withdrawn'` |
| **4.2** | Delete empty sessions in Astana | `city = 'Astana'` |
| **5.2** | Case-insensitive abstract keyword search | `pattern = '%machine learning%'` |
| **5.3** | Versions for a selected paper (descending) | `paper_id = 1` |
| **5.4** | Qualified reviewers in a conference pool | `conference_id = 1`, `expertise = 'Databases'`, `min_years = 3` |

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