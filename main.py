import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://neondb_owner:npg_1abyo7fxnBtp@ep-withered-smoke-bdl8y5hj.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require",
)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

TABLES = [
    "app_user",
    "author",
    "author_research_area",
    "reviewer",
    "reviewer_expertise",
    "conference",
    "conference_host",
    "conference_reviewer",
    "track",
    "conference_session",
    "paper",
    "paper_keyword",
    "paper_author",
    "paper_version",
    "review",
]


def run_sql_and_print(conn, label, sql_str, params=None):
    """Prints the SQL statement, bound parameters, and query rows cleanly."""
    print(f"\n--- {label} ---")
    print("SQL:")
    print(sql_str.strip())
    if params:
        print(f"Parameters: {params}")
    result = conn.execute(text(sql_str), params or {})
    if result.returns_rows:
        rows = result.fetchall()
        print(f"Result ({len(rows)} row(s)):")
        for row in rows:
            print(" ", tuple(row))
        return rows
    else:
        print(f"Rows affected: {result.rowcount}")
        return result.rowcount


def execute_schema_seed(section="all"):
    """Executes schema_seed.sql (tasks 1 & 2, or full reset between mutations)."""
    with open("schema_seed.sql", "r", encoding="utf-8") as f:
        full_sql = f.read()

    # Split schema vs seed data using the header marker in schema_seed.sql
    seed_marker = "-- 2. SEED DATA"
    view_marker = "-- 3. VIEW OPERATION (Part 2 Item 8)"

    schema_part = full_sql.split(seed_marker)[0]
    rest = full_sql.split(seed_marker)[1]
    seed_part = rest.split(view_marker)[0]
    view_part = view_marker + rest.split(view_marker)[1]

    raw_conn = engine.raw_connection()
    try:
        cur = raw_conn.cursor()
        if section == "schema":
            cur.execute(schema_part)
        elif section == "seed":
            cur.execute(seed_part)
        else:
            cur.execute(schema_part + "\n" + seed_part + "\n" + view_part)
        raw_conn.commit()
    finally:
        raw_conn.close()


def task_1_create_tables():
    print("\n==========================================")
    print("TASK 1: CREATE STATEMENTS")
    print("==========================================")
    execute_schema_seed(section="schema")
    print("All 15 tables and database constraints created from schema_seed.sql.")


def task_2_insert_data():
    print("\n==========================================")
    print("TASK 2: INSERT STATEMENTS & ROW COUNTS")
    print("==========================================")
    execute_schema_seed(section="seed")
    print("Seed data inserted successfully. Row counts per table:")
    with engine.connect() as conn:
        for table in TABLES:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            print(f"  {table:<24}: {count}")


def task_3_updates():
    print("\n==========================================")
    print("TASK 3: UPDATE STATEMENTS (WITH BEFORE/AFTER & RESTORE)")
    print("==========================================")

    # 3.1 Update Arman Armanov's phone number
    execute_schema_seed(section="all")
    with engine.connect() as conn:
        check_sql = """
        SELECT user_id, given_name, surname, email, phone_number
        FROM app_user
        WHERE email = :email
        """
        update_3_1 = """
        UPDATE app_user
        SET phone_number = :new_phone
        WHERE email = :email
        """
        params_3_1 = {
            "email": "arman.armanov@example.com",
            "new_phone": "+77773414141",
        }

        run_sql_and_print(conn, "3.1 BEFORE UPDATE", check_sql, {"email": params_3_1["email"]})
        run_sql_and_print(conn, "3.1 EXECUTE UPDATE", update_3_1, params_3_1)
        run_sql_and_print(conn, "3.1 AFTER UPDATE", check_sql, {"email": params_3_1["email"]})
        conn.commit()

    execute_schema_seed(section="all")
    print("Seed dataset restored after 3.1.")

    # 3.2 Conditional update on conference review_deadline
    with engine.connect() as conn:
        check_conf_sql = """
        SELECT conference_id, acronym, city, review_deadline
        FROM conference
        ORDER BY conference_id
        """
        update_3_2 = """
        UPDATE conference
        SET review_deadline = CASE
            WHEN city = :target_city THEN review_deadline + INTERVAL '7 days'
            ELSE review_deadline + INTERVAL '3 days'
        END
        """
        params_3_2 = {"target_city": "Astana"}

        run_sql_and_print(conn, "3.2 BEFORE UPDATE", check_conf_sql)
        run_sql_and_print(conn, "3.2 EXECUTE UPDATE", update_3_2, params_3_2)
        run_sql_and_print(conn, "3.2 AFTER UPDATE", check_conf_sql)
        conn.commit()

    execute_schema_seed(section="all")
    print("Seed dataset restored after 3.2.")


def task_4_deletes():
    print("\n==========================================")
    print("TASK 4: DELETE STATEMENTS (WITH BEFORE/AFTER & RESTORE)")
    print("==========================================")

    # 4.1 Delete withdrawn papers where Amina Aminova is corresponding author
    execute_schema_seed(section="all")
    with engine.connect() as conn:
        check_papers_sql = """
        SELECT p.paper_id, p.title, p.status, u.email AS corresponding_author
        FROM paper p
        JOIN paper_author pa ON p.paper_id = pa.paper_id AND pa.is_corresponding = TRUE
        JOIN app_user u ON pa.author_id = u.user_id
        ORDER BY p.paper_id
        """
        delete_4_1 = """
        DELETE FROM paper
        WHERE status = :status
          AND paper_id IN (
              SELECT pa.paper_id
              FROM paper_author pa
              JOIN app_user u ON pa.author_id = u.user_id
              WHERE pa.is_corresponding = TRUE
                AND u.email = :email
          )
        """
        params_4_1 = {
            "status": "withdrawn",
            "email": "amina.aminova@example.com",
        }

        run_sql_and_print(conn, "4.1 BEFORE DELETE", check_papers_sql)
        run_sql_and_print(conn, "4.1 EXECUTE DELETE", delete_4_1, params_4_1)
        run_sql_and_print(conn, "4.1 AFTER DELETE", check_papers_sql)
        conn.commit()

    execute_schema_seed(section="all")
    print("Seed dataset restored after 4.1.")

    # 4.2 Delete empty sessions in Astana conferences
    with engine.connect() as conn:
        check_sessions_sql = """
        SELECT s.session_id, s.title, c.acronym, c.city, COUNT(p.paper_id) AS assigned_papers
        FROM conference_session s
        JOIN conference c ON s.conference_id = c.conference_id
        LEFT JOIN paper p ON s.session_id = p.session_id
        GROUP BY s.session_id, s.title, c.acronym, c.city
        ORDER BY s.session_id
        """
        delete_4_2 = """
        DELETE FROM conference_session
        WHERE conference_id IN (
            SELECT conference_id
            FROM conference
            WHERE city = :city
        )
        AND session_id NOT IN (
            SELECT session_id
            FROM paper
            WHERE session_id IS NOT NULL
        )
        """
        params_4_2 = {"city": "Astana"}

        run_sql_and_print(conn, "4.2 BEFORE DELETE", check_sessions_sql)
        run_sql_and_print(conn, "4.2 EXECUTE DELETE", delete_4_2, params_4_2)
        run_sql_and_print(conn, "4.2 AFTER DELETE", check_sessions_sql)
        conn.commit()

    execute_schema_seed(section="all")
    print("Seed dataset restored after 4.2.")


def task_5_simple_queries():
    print("\n==========================================")
    print("TASK 5: SIMPLE QUERIES")
    print("==========================================")
    execute_schema_seed(section="all")

    with engine.connect() as conn:
        # 5.1 Accepted papers with corresponding author, track, and conference
        q_5_1 = """
        SELECT
            p.paper_id,
            p.title,
            u.given_name || ' ' || u.surname AS corresponding_author,
            u.email AS corresponding_email,
            t.name AS track_name,
            c.conference_id,
            c.acronym
        FROM paper p
        JOIN paper_author pa ON p.paper_id = pa.paper_id AND pa.is_corresponding = TRUE
        JOIN app_user u ON pa.author_id = u.user_id
        JOIN track t ON p.track_id = t.track_id
        JOIN conference c ON t.conference_id = c.conference_id
        WHERE p.status = :status
        ORDER BY p.paper_id
        """
        run_sql_and_print(conn, "5.1 ACCEPTED PAPERS", q_5_1, {"status": "accepted"})

        # 5.2 Papers whose abstract contains 'machine learning' (case-insensitive)
        q_5_2 = """
        SELECT paper_id, title
        FROM paper
        WHERE abstract ILIKE :pattern
        ORDER BY paper_id
        """
        run_sql_and_print(conn, "5.2 ABSTRACT CONTAINS 'machine learning'", q_5_2, {"pattern": "%machine learning%"})

        # 5.3 Versions for a selected paper ordered from highest to lowest
        q_5_3 = """
        SELECT version_no, file_location, uploaded_at
        FROM paper_version
        WHERE paper_id = :paper_id
        ORDER BY version_no DESC
        """
        run_sql_and_print(conn, "5.3 VERSIONS FOR SELECTED PAPER", q_5_3, {"paper_id": 1})

        # 5.4 Reviewers in selected conference pool with Databases expertise and >= 3 years experience
        q_5_4 = """
        SELECT DISTINCT
            u.user_id,
            u.given_name || ' ' || u.surname AS full_name,
            u.email
        FROM conference_reviewer cr
        JOIN reviewer r ON cr.reviewer_id = r.reviewer_id
        JOIN app_user u ON r.reviewer_id = u.user_id
        JOIN reviewer_expertise re ON r.reviewer_id = re.reviewer_id
        WHERE cr.conference_id = :conference_id
          AND re.area_label = :expertise
          AND r.years_experience >= :min_experience
        ORDER BY u.user_id
        """
        run_sql_and_print(
            conn,
            "5.4 QUALIFIED CONFERENCE REVIEWERS",
            q_5_4,
            {"conference_id": 1, "expertise": "Databases", "min_experience": 3},
        )


def task_6_complex_queries():
    print("\n==========================================")
    print("TASK 6: COMPLEX QUERIES")
    print("==========================================")
    execute_schema_seed(section="all")

    with engine.connect() as conn:
        # 6.1 Track paper count and distinct author count (including 0-paper tracks)
        q_6_1 = """
        SELECT
            t.track_id,
            t.name AS track_name,
            t.conference_id,
            COUNT(DISTINCT p.paper_id) AS distinct_papers,
            COUNT(DISTINCT pa.author_id) AS distinct_authors
        FROM track t
        LEFT JOIN paper p ON t.track_id = p.track_id
        LEFT JOIN paper_author pa ON p.paper_id = pa.paper_id
        GROUP BY t.track_id, t.name, t.conference_id
        ORDER BY t.track_id
        """
        run_sql_and_print(conn, "6.1 TRACK PAPER & DISTINCT AUTHOR COUNTS", q_6_1)

        # 6.2 Reviewer completed review count and average overall score
        q_6_2 = """
        SELECT
            r.reviewer_id,
            u.given_name || ' ' || u.surname AS full_name,
            COUNT(rev.review_id) AS review_count,
            ROUND(AVG(rev.overall_score), 2) AS avg_overall_score
        FROM reviewer r
        JOIN app_user u ON r.reviewer_id = u.user_id
        LEFT JOIN review rev ON r.reviewer_id = rev.reviewer_id
        GROUP BY r.reviewer_id, u.given_name, u.surname
        ORDER BY r.reviewer_id
        """
        run_sql_and_print(conn, "6.2 REVIEWER COUNTS & AVERAGE SCORES", q_6_2)

        # 6.3 Conference paper counts and average review score (no fan-out multiplication)
        q_6_3 = """
        WITH conf_papers AS (
            SELECT
                t.conference_id,
                COUNT(p.paper_id) AS total_papers,
                COUNT(CASE WHEN p.status = 'accepted' THEN 1 END) AS accepted_papers
            FROM track t
            LEFT JOIN paper p ON t.track_id = p.track_id
            GROUP BY t.conference_id
        ),
        conf_reviews AS (
            SELECT
                t.conference_id,
                ROUND(AVG(rev.overall_score), 2) AS avg_score
            FROM track t
            JOIN paper p ON t.track_id = p.track_id
            JOIN review rev ON p.paper_id = rev.paper_id
            GROUP BY t.conference_id
        )
        SELECT
            c.conference_id,
            c.acronym,
            COALESCE(cp.total_papers, 0) AS total_papers,
            COALESCE(cp.accepted_papers, 0) AS accepted_papers,
            cr.avg_score
        FROM conference c
        LEFT JOIN conf_papers cp ON c.conference_id = cp.conference_id
        LEFT JOIN conf_reviews cr ON c.conference_id = cr.conference_id
        ORDER BY c.conference_id
        """
        run_sql_and_print(conn, "6.3 CONFERENCE PAPER COUNTS & AVERAGE SCORE", q_6_3)

        # 6.4 Reviewers with above-average review counts (including 0-review reviewers in average)
        q_6_4 = """
        WITH reviewer_counts AS (
            SELECT
                r.reviewer_id,
                u.given_name || ' ' || u.surname AS full_name,
                COUNT(rev.review_id) AS review_count
            FROM reviewer r
            JOIN app_user u ON r.reviewer_id = u.user_id
            LEFT JOIN review rev ON r.reviewer_id = rev.reviewer_id
            GROUP BY r.reviewer_id, u.given_name, u.surname
        )
        SELECT
            reviewer_id,
            full_name,
            review_count,
            ROUND((SELECT AVG(review_count) FROM reviewer_counts), 2) AS overall_avg_reviews
        FROM reviewer_counts
        WHERE review_count > (SELECT AVG(review_count) FROM reviewer_counts)
        ORDER BY review_count DESC, reviewer_id
        """
        run_sql_and_print(conn, "6.4 ABOVE-AVERAGE REVIEWERS", q_6_4)


def task_7_derived_attribute():
    print("\n==========================================")
    print("TASK 7: DERIVED ATTRIBUTE (ACCEPTANCE RATE)")
    print("==========================================")
    execute_schema_seed(section="all")

    with engine.connect() as conn:
        q_7 = """
        SELECT
            c.conference_id,
            c.acronym,
            COUNT(CASE WHEN p.status = 'accepted' THEN 1 END) AS accepted_count,
            COUNT(CASE WHEN p.status = 'rejected' THEN 1 END) AS rejected_count,
            ROUND(
                100.0 * COUNT(CASE WHEN p.status = 'accepted' THEN 1 END)
                / NULLIF(
                    COUNT(CASE WHEN p.status IN ('accepted', 'rejected') THEN 1 END),
                    0
                ),
                2
            ) AS acceptance_rate_pct
        FROM conference c
        LEFT JOIN track t ON c.conference_id = t.conference_id
        LEFT JOIN paper p ON t.track_id = p.track_id
        GROUP BY c.conference_id, c.acronym
        ORDER BY c.conference_id
        """
        run_sql_and_print(conn, "7. CONFERENCE ACCEPTANCE RATES", q_7)


def task_8_view_operation():
    print("\n==========================================")
    print("TASK 8: VIEW OPERATION (accepted_paper_schedule)")
    print("==========================================")
    execute_schema_seed(section="all")

    with engine.connect() as conn:
        create_view_sql = """
        CREATE OR REPLACE VIEW accepted_paper_schedule AS
        SELECT
            p.paper_id,
            p.title AS paper_title,
            c.conference_id,
            c.acronym AS conference_acronym,
            t.name AS track_name,
            s.session_id,
            s.title AS session_title,
            s.session_date,
            s.start_time,
            s.end_time,
            s.room_label,
            CONCAT(chair_u.given_name, ' ', chair_u.surname) AS chair_full_name,
            CONCAT(auth_u.given_name, ' ', auth_u.surname) AS corresponding_author_full_name,
            auth_u.email AS corresponding_author_email
        FROM paper p
        JOIN track t ON p.track_id = t.track_id
        JOIN conference c ON t.conference_id = c.conference_id
        JOIN conference_session s ON p.session_id = s.session_id
        JOIN app_user chair_u ON s.chair_id = chair_u.user_id
        JOIN paper_author pa ON p.paper_id = pa.paper_id AND pa.is_corresponding = TRUE
        JOIN app_user auth_u ON pa.author_id = auth_u.user_id
        WHERE p.status = 'accepted'
        """
        query_view_sql = """
        SELECT *
        FROM accepted_paper_schedule
        ORDER BY conference_id, session_date, start_time, session_id, paper_id
        """
        run_sql_and_print(conn, "8. CREATE OR REPLACE VIEW", create_view_sql)
        conn.commit()
        run_sql_and_print(conn, "8. QUERY VIEW", query_view_sql)


def run_all():
    task_1_create_tables()
    task_2_insert_data()
    task_3_updates()
    task_4_deletes()
    task_5_simple_queries()
    task_6_complex_queries()
    task_7_derived_attribute()
    task_8_view_operation()
    execute_schema_seed(section="all")
    print("\nAll Part 2 tasks completed and original seed dataset restored.")


def main():
    print("=== CSCI 341 Fall 2026 — Part 2 SQLAlchemy Control Panel ===")
    print("1   = Create tables")
    print("2   = Insert sample data & show row counts")
    print("3   = Update statements (3.1 & 3.2 with before/after + restore)")
    print("4   = Delete statements (4.1 & 4.2 with before/after + restore)")
    print("5   = Simple queries (5.1 - 5.4)")
    print("6   = Complex queries (6.1 - 6.4)")
    print("7   = Derived attribute (acceptance rate)")
    print("8   = View operation (accepted_paper_schedule)")
    print("9   = Reset full database from schema_seed.sql")
    print("all = Run all tasks (1 through 8) in order")
    print("exit = Quit\n")

    while True:
        cmd = input("Enter command: ").strip().lower()
        if cmd == "exit":
            print("Exiting program.")
            break
        elif cmd == "1":
            task_1_create_tables()
        elif cmd == "2":
            task_2_insert_data()
        elif cmd == "3":
            task_3_updates()
        elif cmd == "4":
            task_4_deletes()
        elif cmd == "5":
            task_5_simple_queries()
        elif cmd == "6":
            task_6_complex_queries()
        elif cmd == "7":
            task_7_derived_attribute()
        elif cmd == "8":
            task_8_view_operation()
        elif cmd == "9":
            execute_schema_seed(section="all")
            print("Database reset to original seed dataset.")
        elif cmd == "all":
            run_all()
        else:
            print("Invalid command. Please try again.")


if __name__ == "__main__":
    main()