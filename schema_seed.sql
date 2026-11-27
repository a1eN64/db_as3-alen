-- ============================================================================
-- CSCI 341 Database Systems — Fall 2026 — Assignment 3
-- Complete Schema, Constraints, Seed Data, and Schedule View (PostgreSQL)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 0. CLEANUP (Repeatable reset)
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS accepted_paper_schedule CASCADE;
DROP TABLE IF EXISTS review CASCADE;
DROP TABLE IF EXISTS paper_version CASCADE;
DROP TABLE IF EXISTS paper_author CASCADE;
DROP TABLE IF EXISTS paper_keyword CASCADE;
DROP TABLE IF EXISTS paper CASCADE;
DROP TABLE IF EXISTS conference_session CASCADE;
DROP TABLE IF EXISTS track CASCADE;
DROP TABLE IF EXISTS conference_reviewer CASCADE;
DROP TABLE IF EXISTS conference_host CASCADE;
DROP TABLE IF EXISTS conference CASCADE;
DROP TABLE IF EXISTS reviewer_expertise CASCADE;
DROP TABLE IF EXISTS reviewer CASCADE;
DROP TABLE IF EXISTS author_research_area CASCADE;
DROP TABLE IF EXISTS author CASCADE;
DROP TABLE IF EXISTS app_user CASCADE;

-- ----------------------------------------------------------------------------
-- 1. SCHEMA CREATION (15 Tables)
-- ----------------------------------------------------------------------------

CREATE TABLE app_user (
    user_id SERIAL PRIMARY KEY,
    given_name VARCHAR(100) NOT NULL,
    surname VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    affiliation VARCHAR(200) NOT NULL,
    country VARCHAR(100) NOT NULL,
    phone_number VARCHAR(50) NOT NULL
);

CREATE TABLE author (
    author_id INTEGER PRIMARY KEY REFERENCES app_user(user_id) ON DELETE CASCADE,
    orcid VARCHAR(50)
);

CREATE TABLE author_research_area (
    author_id INTEGER NOT NULL REFERENCES author(author_id) ON DELETE CASCADE,
    area_label VARCHAR(100) NOT NULL,
    PRIMARY KEY (author_id, area_label)
);

CREATE TABLE reviewer (
    reviewer_id INTEGER PRIMARY KEY REFERENCES app_user(user_id) ON DELETE CASCADE,
    years_experience INTEGER NOT NULL CHECK (years_experience >= 0)
);

CREATE TABLE reviewer_expertise (
    reviewer_id INTEGER NOT NULL REFERENCES reviewer(reviewer_id) ON DELETE CASCADE,
    area_label VARCHAR(100) NOT NULL,
    PRIMARY KEY (reviewer_id, area_label)
);

CREATE TABLE conference (
    conference_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    acronym VARCHAR(50) NOT NULL,
    description TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    country VARCHAR(100) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL CHECK (end_date >= start_date),
    submission_deadline DATE NOT NULL,
    review_deadline DATE NOT NULL
);

CREATE TABLE conference_host (
    conference_id INTEGER NOT NULL REFERENCES conference(conference_id) ON DELETE CASCADE,
    host_name VARCHAR(200) NOT NULL,
    PRIMARY KEY (conference_id, host_name)
);

CREATE TABLE conference_reviewer (
    conference_id INTEGER NOT NULL REFERENCES conference(conference_id) ON DELETE CASCADE,
    reviewer_id INTEGER NOT NULL REFERENCES reviewer(reviewer_id) ON DELETE CASCADE,
    PRIMARY KEY (conference_id, reviewer_id)
);

CREATE TABLE track (
    track_id SERIAL PRIMARY KEY,
    conference_id INTEGER NOT NULL REFERENCES conference(conference_id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    research_area VARCHAR(100) NOT NULL,
    coordinator_id INTEGER NOT NULL REFERENCES reviewer(reviewer_id)
);

CREATE TABLE conference_session (
    session_id SERIAL PRIMARY KEY,
    conference_id INTEGER NOT NULL REFERENCES conference(conference_id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    session_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL CHECK (end_time > start_time),
    room_label VARCHAR(100) NOT NULL,
    chair_id INTEGER NOT NULL REFERENCES reviewer(reviewer_id)
);

CREATE TABLE paper (
    paper_id SERIAL PRIMARY KEY,
    track_id INTEGER NOT NULL REFERENCES track(track_id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    abstract TEXT NOT NULL,
    submission_date DATE NOT NULL,
    status VARCHAR(30) NOT NULL CHECK (status IN ('submitted', 'under review', 'accepted', 'rejected', 'withdrawn')),
    session_id INTEGER REFERENCES conference_session(session_id) ON DELETE SET NULL
);

CREATE TABLE paper_keyword (
    paper_id INTEGER NOT NULL REFERENCES paper(paper_id) ON DELETE CASCADE,
    keyword VARCHAR(100) NOT NULL,
    PRIMARY KEY (paper_id, keyword)
);

CREATE TABLE paper_author (
    paper_id INTEGER NOT NULL REFERENCES paper(paper_id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES author(author_id) ON DELETE CASCADE,
    author_position INTEGER NOT NULL CHECK (author_position > 0),
    is_corresponding BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (paper_id, author_id),
    UNIQUE (paper_id, author_position)
);

CREATE TABLE paper_version (
    paper_id INTEGER NOT NULL REFERENCES paper(paper_id) ON DELETE CASCADE,
    version_no INTEGER NOT NULL CHECK (version_no > 0),
    file_location VARCHAR(500) NOT NULL,
    uploaded_at TIMESTAMP NOT NULL,
    change_note TEXT,
    PRIMARY KEY (paper_id, version_no)
);

CREATE TABLE review (
    review_id SERIAL PRIMARY KEY,
    paper_id INTEGER NOT NULL REFERENCES paper(paper_id) ON DELETE CASCADE,
    reviewer_id INTEGER NOT NULL REFERENCES reviewer(reviewer_id) ON DELETE CASCADE,
    overall_score INTEGER NOT NULL CHECK (overall_score BETWEEN 1 AND 5),
    recommendation VARCHAR(20) NOT NULL CHECK (recommendation IN ('accept', 'reject')),
    comments_for_authors TEXT NOT NULL,
    confidential_comments TEXT,
    review_submission_date DATE NOT NULL,
    UNIQUE (paper_id, reviewer_id)
);

-- ----------------------------------------------------------------------------
-- 2. SEED DATA
-- ----------------------------------------------------------------------------

-- 12 Users:
--   1-4: Author-only (includes Arman Armanov & Amina Aminova)
--   5-8: Both Author and Reviewer
--   9-12: Reviewer-only (User 12 has 0 reviews)
INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES
(1, 'Arman', 'Armanov', 'arman.armanov@example.com', 'Nazarbayev University', 'Kazakhstan', '+77011112233'),
(2, 'Amina', 'Aminova', 'amina.aminova@example.com', 'Nazarbayev University', 'Kazakhstan', '+77012223344'),
(3, 'Daniyar', 'Serikov', 'daniyar.serikov@example.com', 'KBTU', 'Kazakhstan', '+77013334455'),
(4, 'Madina', 'Kassymova', 'madina.kassymova@example.com', 'Astana IT University', 'Kazakhstan', '+77014445566'),
(5, 'Timur', 'Bekturov', 'timur.bekturov@example.com', 'Nazarbayev University', 'Kazakhstan', '+77015556677'),
(6, 'Elena', 'Smirnova', 'elena.smirnova@example.com', 'MSU', 'Russia', '+79161112233'),
(7, 'Alex', 'Johnson', 'alex.johnson@example.com', 'MIT', 'USA', '+16171112233'),
(8, 'Sara', 'Kim', 'sara.kim@example.com', 'KAIST', 'South Korea', '+82101112233'),
(9, 'Nurlan', 'Tulegenov', 'nurlan.tulegenov@example.com', 'Nazarbayev University', 'Kazakhstan', '+77016667788'),
(10, 'David', 'Miller', 'david.miller@example.com', 'Stanford University', 'USA', '+16501112233'),
(11, 'Aigerim', 'Sadykova', 'aigerim.sadykova@example.com', 'SDU', 'Kazakhstan', '+77017778899'),
(12, 'Liam', 'Chen', 'liam.chen@example.com', 'NUS', 'Singapore', '+6591112233');

SELECT setval('app_user_user_id_seq', 12);

-- Authors (Users 1-8)
INSERT INTO author (author_id, orcid) VALUES
(1, '0000-0001-0001-0001'),
(2, '0000-0001-0001-0002'),
(3, '0000-0001-0001-0003'),
(4, NULL),
(5, '0000-0001-0001-0005'),
(6, '0000-0001-0001-0006'),
(7, NULL),
(8, '0000-0001-0001-0008');

INSERT INTO author_research_area (author_id, area_label) VALUES
(1, 'Databases'), (1, 'Distributed Systems'),
(2, 'Machine Learning'), (2, 'Data Mining'),
(3, 'Databases'),
(4, 'Computer Vision'),
(5, 'Databases'), (5, 'Machine Learning'),
(6, 'Cloud Computing'),
(7, 'Artificial Intelligence'),
(8, 'Databases');

-- Reviewers (Users 5-12; User 12 has 0 reviews)
INSERT INTO reviewer (reviewer_id, years_experience) VALUES
(5, 5),
(6, 4),
(7, 2),
(8, 6),
(9, 8),
(10, 10),
(11, 3),
(12, 1);

INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES
(5, 'Databases'), (5, 'Machine Learning'),
(6, 'Databases'), (6, 'Cloud Computing'),
(7, 'Artificial Intelligence'),
(8, 'Databases'),
(9, 'Databases'), (9, 'Big Data'),
(10, 'Machine Learning'),
(11, 'Databases'),
(12, 'Networks');

-- 3 Conferences:
--   Conf 1 & Conf 2 in Astana; Conf 3 in Almaty (Conf 3 has NO papers)
INSERT INTO conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES
(1, 'Astana International Conference on Data Systems', 'AICDS 2026', 'Premier conference on databases and AI in Central Asia.', 'Astana', 'Kazakhstan', '2026-10-10', '2026-10-13', '2026-08-01', '2026-09-01'),
(2, 'Eurasian Symposium on Machine Learning', 'ESML 2026', 'Symposium on applied machine learning and data science.', 'Astana', 'Kazakhstan', '2026-11-05', '2026-11-07', '2026-08-15', '2026-09-15'),
(3, 'Almaty Workshop on Future Computing', 'AWFC 2026', 'Emerging trends in computing.', 'Almaty', 'Kazakhstan', '2026-12-01', '2026-12-02', '2026-09-10', '2026-10-10');

SELECT setval('conference_conference_id_seq', 3);

INSERT INTO conference_host (conference_id, host_name) VALUES
(1, 'Nazarbayev University'), (1, 'Astana IT University'),
(2, 'Nazarbayev University'),
(3, 'KBTU');

-- Conference Reviewer Pools
INSERT INTO conference_reviewer (conference_id, reviewer_id) VALUES
(1, 5), (1, 6), (1, 7), (1, 8), (1, 9), (1, 10),
(2, 8), (2, 9), (2, 10), (2, 11),
(3, 11), (3, 12);

-- 5 Tracks (Track 3 is an EMPTY track in Conf 1; Track 5 is in Conf 3 which has 0 papers)
INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES
(1, 1, 'Core Database Engines', 'Query optimization, storage, and indexing.', 'Databases', 9),
(2, 1, 'AI for Data Management', 'Machine learning applied to databases.', 'Machine Learning', 5),
(3, 1, 'Quantum Data Track', 'Experimental track with no submissions yet.', 'Quantum Computing', 6),
(4, 2, 'Deep Learning Systems', 'Scalable ML architectures.', 'Machine Learning', 10),
(5, 3, 'Next-Gen Networks', 'Networking workshop track.', 'Networks', 11);

SELECT setval('track_track_id_seq', 5);

-- 4 Sessions:
--   Sessions 1 & 2 have accepted papers; Session 3 is an EMPTY session in Astana; Session 4 is in Conf 2 (Astana)
INSERT INTO conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES
(1, 1, 'Modern Query Optimization', '2026-10-11', '09:00:00', '11:00:00', 'Hall A', 9),
(2, 1, 'ML-Driven Indexing', '2026-10-11', '14:00:00', '16:00:00', 'Hall B', 5),
(3, 1, 'Empty Astana Poster Session', '2026-10-12', '10:00:00', '11:30:00', 'Room 101', 6),
(4, 2, 'Neural Architectures Session', '2026-11-06', '10:00:00', '12:00:00', 'Main Auditorium', 10);

SELECT setval('conference_session_session_id_seq', 4);

-- 11 Papers:
--   Covers all 5 statuses ('accepted', 'rejected', 'under review', 'withdrawn', 'submitted')
--   Accepted papers both with sessions (1,2,3,5) and without a session (4)
--   Papers 9 & 10 are 'withdrawn' with Amina Aminova (user 2) as corresponding author
INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES
(1, 1, 'Adaptive B-Tree Indexing', 'We propose an adaptive B-tree structure for high-throughput OLTP workloads.', '2026-07-15', 'accepted', 1),
(2, 1, 'Distributed Consensus at Scale', 'A low-latency consensus protocol for geo-distributed relational databases.', '2026-07-18', 'accepted', 1),
(3, 2, 'Learned Cost Models for Joins', 'Using machine learning to predict join cardinalities accurately.', '2026-07-20', 'accepted', 2),
(4, 2, 'Automated Index Tuning', 'Reinforcement and machine learning techniques for index selection.', '2026-07-22', 'accepted', NULL),
(5, 4, 'Transformer Compression on Edge', 'Pruning large models for mobile inference.', '2026-08-01', 'accepted', 4),
(6, 1, 'Lock-Free Hash Tables', 'Memory-efficient concurrent hashing on modern CPUs.', '2026-07-25', 'rejected', NULL),
(7, 4, 'Federated Graph Learning', 'Privacy-preserving machine learning over distributed graphs.', '2026-08-05', 'rejected', NULL),
(8, 1, 'Streaming SQL Windows', 'Incremental view maintenance for real-time analytics.', '2026-07-28', 'under review', NULL),
(9, 2, 'Draft Neural Query Planner', 'Early prototype combining machine learning with query trees.', '2026-07-10', 'withdrawn', NULL),
(10, 4, 'Synthetic Tabular Generators', 'Generative models for benchmarking relational engines.', '2026-07-12', 'withdrawn', NULL),
(11, 2, 'Vector Search in Postgres', 'Hybrid dense-sparse retrieval inside relational storage.', '2026-07-30', 'submitted', NULL);

SELECT setval('paper_paper_id_seq', 11);

INSERT INTO paper_keyword (paper_id, keyword) VALUES
(1, 'Indexing'), (1, 'OLTP'),
(2, 'Distributed Databases'), (2, 'Consensus'),
(3, 'Machine Learning'), (3, 'Query Optimization'),
(4, 'Machine Learning'), (4, 'Index Tuning'),
(5, 'Transformers'), (5, 'Compression'),
(6, 'Concurrency'),
(7, 'Machine Learning'), (7, 'Graphs'),
(8, 'Streaming'),
(9, 'Machine Learning'),
(10, 'Synthetic Data'),
(11, 'Vector Search');

-- Paper Authors (Multi-author papers; Amina (2) is corresponding author on withdrawn papers 9 & 10)
INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) VALUES
(1, 1, 1, TRUE), (1, 3, 2, FALSE),
(2, 3, 1, TRUE), (2, 1, 2, FALSE),
(3, 5, 1, TRUE), (3, 2, 2, FALSE),
(4, 8, 1, TRUE), (4, 1, 2, FALSE),
(5, 6, 1, TRUE), (5, 7, 2, FALSE),
(6, 1, 1, TRUE),
(7, 7, 1, TRUE), (7, 4, 2, FALSE),
(8, 3, 1, TRUE),
(9, 2, 1, TRUE), (9, 1, 2, FALSE),
(10, 2, 1, TRUE),
(11, 4, 1, TRUE), (11, 8, 2, FALSE);

-- 14 Paper Versions (Includes multiple versions & version gap v1 -> v3 on Paper 1)
INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES
(1, 1, '/storage/papers/p1_v1.pdf', '2026-07-15 10:00:00', 'Initial submission'),
(1, 3, '/storage/papers/p1_v3.pdf', '2026-07-29 18:30:00', 'Camera-ready revision after feedback'),
(2, 1, '/storage/papers/p2_v1.pdf', '2026-07-18 11:15:00', 'Initial submission'),
(2, 2, '/storage/papers/p2_v2.pdf', '2026-07-31 14:20:00', 'Fixed benchmark plots'),
(3, 1, '/storage/papers/p3_v1.pdf', '2026-07-20 09:45:00', 'Initial submission'),
(4, 1, '/storage/papers/p4_v1.pdf', '2026-07-22 16:00:00', 'Initial submission'),
(5, 1, '/storage/papers/p5_v1.pdf', '2026-08-01 12:00:00', 'Initial submission'),
(6, 1, '/storage/papers/p6_v1.pdf', '2026-07-25 13:10:00', 'Initial submission'),
(7, 1, '/storage/papers/p7_v1.pdf', '2026-08-05 15:40:00', 'Initial submission'),
(8, 1, '/storage/papers/p8_v1.pdf', '2026-07-28 17:05:00', 'Initial submission'),
(9, 1, '/storage/papers/p9_v1.pdf', '2026-07-10 08:50:00', 'Initial draft'),
(9, 2, '/storage/papers/p9_v2.pdf', '2026-07-11 09:10:00', 'Updated abstract before withdrawal'),
(10, 1, '/storage/papers/p10_v1.pdf', '2026-07-12 10:30:00', 'Initial submission'),
(11, 1, '/storage/papers/p11_v1.pdf', '2026-07-30 20:00:00', 'Initial submission');

-- 12 Completed Reviews (No self-reviews; varied counts; Reviewer 12 has 0 reviews)
INSERT INTO review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES
(1, 1, 9, 5, 'accept', 'Strong theoretical and empirical results.', 'Top paper candidate.', '2026-08-20'),
(2, 1, 6, 4, 'accept', 'Well written, minor typos in Section 3.', NULL, '2026-08-21'),
(3, 2, 9, 5, 'accept', 'Impressive scalability benchmarks.', 'Solid accept.', '2026-08-22'),
(4, 2, 8, 4, 'accept', 'Clear presentation of consensus protocol.', NULL, '2026-08-23'),
(5, 3, 9, 5, 'accept', 'Novel ML cardinality estimator.', NULL, '2026-08-24'),
(6, 3, 10, 4, 'accept', 'Good experimental validation.', NULL, '2026-08-25'),
(7, 4, 9, 4, 'accept', 'Practical index tuning framework.', NULL, '2026-08-25'),
(8, 5, 10, 5, 'accept', 'Great compression ratios.', NULL, '2026-08-26'),
(9, 6, 6, 2, 'reject', 'Lacks comparison with modern baselines.', 'Below bar.', '2026-08-27'),
(10, 7, 11, 2, 'reject', 'Insufficient privacy guarantees.', NULL, '2026-08-28'),
(11, 8, 5, 3, 'accept', 'Promising streaming semantics.', NULL, '2026-08-29'),
(12, 9, 7, 3, 'reject', 'Needs deeper evaluation.', NULL, '2026-08-19');

SELECT setval('review_review_id_seq', 12);

-- ----------------------------------------------------------------------------
-- 3. VIEW OPERATION (Part 2 Item 8)
-- ----------------------------------------------------------------------------

CREATE VIEW accepted_paper_schedule AS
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
WHERE p.status = 'accepted';