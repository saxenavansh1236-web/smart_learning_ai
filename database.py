
"""Database layer for Smart Learning Ecosystem.

Supports:
- Local development with SQLite
- Render production with persistent disk
- SQLite WAL mode
- Automatic database initialization
- Safe schema migrations
"""

import os
import sqlite3
import random

from pathlib import Path
from datetime import datetime, date

from questions_data import QUESTIONS
from concepts_data import concept_for


import os
import sqlite3
import random
from pathlib import Path
from datetime import datetime, date

from questions_data import QUESTIONS
from concepts_data import concept_for

# Persistent database path on Render
DB_NAME = os.environ.get(
    "DATABASE_PATH",
    str(Path(__file__).resolve().parent / "database.db")
)

# Ensure database directory exists
Path(DB_NAME).parent.mkdir(parents=True, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = DELETE")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn



# ============================================================
# DATABASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Render:
# DATABASE_PATH=/var/data/database.db
#
# Local development:
# Uses database.db in the project directory.

DB_NAME = Path(
    os.environ.get(
        "DATABASE_PATH",
        str(BASE_DIR / "database.db")
    )
).expanduser().resolve()

# Create the database directory if it does not exist.
DB_NAME.parent.mkdir(parents=True, exist_ok=True)


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_db():
    """Create and return a SQLite database connection."""

    conn = sqlite3.connect(
        str(DB_NAME),
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    # Enable foreign key constraints.
    conn.execute("PRAGMA foreign_keys = ON")

    # Wait for database locks instead of immediately failing.
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn


# ============================================================
# CONSTANTS
# ============================================================

ASSESSMENT_ONLY = (
    "AND COALESCE(topic, '') != 'Spaced Revision' "
    "AND COALESCE(topic, '') NOT LIKE 'Practice:%'"
)


# ============================================================
# DATE AND TIME HELPERS
# ============================================================

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today_str():
    return date.today().isoformat()


# ============================================================
# DATABASE MIGRATION HELPER
# ============================================================

def add_column(conn, table, column_def):
    """Add a column only if it does not already exist."""

    name = column_def.split()[0]

    existing = [
        row[1]
        for row in conn.execute(
            f"PRAGMA table_info({table})"
        )
    ]

    if name not in existing:
        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN {column_def}"
        )


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def init_db():
    """Create database tables, indexes and migrate older schemas."""

    conn = get_db()

    try:

        # SQLite production configuration.
        # WAL improves concurrent read/write handling.
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")

        conn.executescript("""

        -- ==================================================
        -- USERS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            attendance REAL,
            attendance_set INTEGER DEFAULT 0
        );


        -- ==================================================
        -- QUESTIONS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT NOT NULL,
            subtopic TEXT,
            explanation TEXT
        );


        -- ==================================================
        -- QUIZ SESSIONS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS quiz_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT,
            score INTEGER DEFAULT 0,
            total INTEGER DEFAULT 0,
            date TEXT DEFAULT CURRENT_TIMESTAMP,
            kind TEXT DEFAULT 'pre'
        );


        -- ==================================================
        -- QUIZ ATTEMPTS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            chosen TEXT,
            is_correct INTEGER NOT NULL,
            time_taken REAL,
            date TEXT DEFAULT CURRENT_TIMESTAMP
        );


        -- ==================================================
        -- SPACED REPETITION
        -- ==================================================

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            box INTEGER DEFAULT 0,
            due_date TEXT NOT NULL,
            UNIQUE(user_id, question_id)
        );


        -- ==================================================
        -- LOGIN ATTEMPTS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            ip TEXT,
            success INTEGER,
            ts REAL
        );


        -- ==================================================
        -- SECURITY AUDIT LOG
        -- ==================================================

        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            user_id INTEGER,
            user_name TEXT,
            role TEXT,
            action TEXT,
            details TEXT,
            ip TEXT
        );


        -- ==================================================
        -- AI TUTOR MEMORY
        -- ==================================================

        CREATE TABLE IF NOT EXISTS tutor_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            concept TEXT NOT NULL,
            asked INTEGER DEFAULT 1,
            last_date TEXT,
            UNIQUE(user_id, concept)
        );


        -- ==================================================
        -- INTERVIEW SETS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS interview_sets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT,
            skills TEXT,
            created TEXT
        );


        CREATE TABLE IF NOT EXISTS interview_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            set_id INTEGER NOT NULL,
            pos INTEGER NOT NULL,
            level TEXT,
            skill TEXT,
            question TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT,
            explanation TEXT,
            example TEXT
        );


        CREATE TABLE IF NOT EXISTS interview_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            set_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            chosen TEXT,
            is_correct INTEGER,
            date TEXT,
            UNIQUE(user_id, question_id)
        );


        -- ==================================================
        -- CHAT MESSAGES
        -- ==================================================

        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            date TEXT
        );


        -- ==================================================
        -- LEARNING ROADMAPS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS roadmaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            goal TEXT NOT NULL,
            source TEXT DEFAULT 'expert',
            summary TEXT DEFAULT '',
            created TEXT
        );


        CREATE TABLE IF NOT EXISTS roadmap_stages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadmap_id INTEGER NOT NULL,
            pos INTEGER NOT NULL DEFAULT 0,
            title TEXT NOT NULL,
            why TEXT DEFAULT '',
            topics TEXT DEFAULT '[]',
            weeks INTEGER DEFAULT 1,
            prerequisites TEXT DEFAULT '[]',
            done INTEGER DEFAULT 0,
            done_date TEXT
        );


        -- ==================================================
        -- LEARNING GROWTH
        -- ==================================================

        CREATE TABLE IF NOT EXISTS learning_cycles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            concept TEXT NOT NULL,
            topic TEXT,
            pre_accuracy REAL DEFAULT 0,
            pre_attempts INTEGER DEFAULT 0,
            start_attempt_id INTEGER DEFAULT 0,
            started TEXT,
            post_accuracy REAL,
            post_attempts INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            closed TEXT
        );


        -- ==================================================
        -- TEACHER INTERVENTIONS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS teacher_interventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER,
            teacher_name TEXT,
            concept TEXT,
            action TEXT,
            reason TEXT,
            priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'planned',
            note TEXT,
            created TEXT,
            updated TEXT,
            baseline_avg REAL,
            baseline_concept REAL,
            baseline_risk TEXT,
            baseline_session_id INTEGER DEFAULT 0
        );


        -- ==================================================
        -- NOTES HELPER
        -- ==================================================

        CREATE TABLE IF NOT EXISTS note_guides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            source_type TEXT DEFAULT 'text',
            summary_en TEXT DEFAULT '',
            summary_hinglish TEXT DEFAULT '',
            important_json TEXT DEFAULT '[]',
            topics_json TEXT DEFAULT '[]',
            pages_read INTEGER DEFAULT 0,
            syllabus_note TEXT DEFAULT '',
            created TEXT
        );


        -- ==================================================
        -- AI MOCK INTERVIEWS
        -- ==================================================

        CREATE TABLE IF NOT EXISTS mock_interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            interview_type TEXT DEFAULT 'mixed',
            difficulty TEXT DEFAULT 'entry',
            skills TEXT DEFAULT '',
            total_main INTEGER DEFAULT 5,
            status TEXT DEFAULT 'active',
            overall_score REAL,
            verdict TEXT DEFAULT '',
            summary TEXT DEFAULT '',
            strengths_json TEXT DEFAULT '[]',
            improvements_json TEXT DEFAULT '[]',
            created TEXT,
            completed TEXT
        );


        CREATE TABLE IF NOT EXISTS mock_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            interview_id INTEGER NOT NULL,
            pos INTEGER NOT NULL,
            is_followup INTEGER DEFAULT 0,
            parent_turn_id INTEGER,
            category TEXT DEFAULT 'Technical',
            question TEXT NOT NULL,
            answer TEXT DEFAULT '',
            answer_mode TEXT DEFAULT 'typed',
            duration_sec INTEGER DEFAULT 0,
            word_count INTEGER DEFAULT 0,
            filler_count INTEGER DEFAULT 0,
            wpm INTEGER DEFAULT 0,
            score_content REAL,
            score_comm REAL,
            score_clarity REAL,
            score_overall REAL,
            feedback TEXT DEFAULT '',
            strengths TEXT DEFAULT '',
            improvements TEXT DEFAULT '',
            better_answer TEXT DEFAULT '',
            answered_at TEXT
        );


        -- ==================================================
        -- INDEXES
        -- ==================================================

        CREATE INDEX IF NOT EXISTS idx_attempts_user
            ON attempts(user_id);

        CREATE INDEX IF NOT EXISTS idx_questions_topic
            ON questions(topic);

        CREATE INDEX IF NOT EXISTS idx_quiz_user
            ON quiz_sessions(user_id);

        CREATE INDEX IF NOT EXISTS idx_cycles_user
            ON learning_cycles(user_id);

        CREATE INDEX IF NOT EXISTS idx_interventions_student
            ON teacher_interventions(student_id);

        CREATE INDEX IF NOT EXISTS idx_note_guides_user
            ON note_guides(user_id);

        CREATE INDEX IF NOT EXISTS idx_mock_interviews_user
            ON mock_interviews(user_id);

        CREATE INDEX IF NOT EXISTS idx_mock_turns_interview
            ON mock_turns(interview_id);

        """)

        # ==================================================
        # MIGRATIONS FOR OLDER DATABASES
        # ==================================================

        add_column(conn, "questions", "subtopic TEXT")
        add_column(conn, "questions", "explanation TEXT")

        add_column(conn, "quiz_sessions", "topic TEXT")
        add_column(conn, "quiz_sessions", "kind TEXT DEFAULT 'pre'")

        add_column(conn, "attempts", "chosen TEXT")

        add_column(conn, "users", "attendance REAL")
        add_column(conn, "users", "attendance_set INTEGER DEFAULT 0")

        add_column(conn, "roadmaps", "source TEXT DEFAULT 'expert'")
        add_column(conn, "roadmaps", "summary TEXT DEFAULT ''")

        add_column(conn, "roadmap_stages", "pos INTEGER DEFAULT 0")
        add_column(conn, "roadmap_stages", "why TEXT DEFAULT ''")
        add_column(conn, "roadmap_stages", "topics TEXT DEFAULT '[]'")
        add_column(conn, "roadmap_stages", "prerequisites TEXT DEFAULT '[]'")
        add_column(conn, "roadmap_stages", "done_date TEXT")

        add_column(conn, "note_guides", "pages_read INTEGER DEFAULT 0")
        add_column(conn, "note_guides", "syllabus_note TEXT DEFAULT ''")


        # ==================================================
        # DEFAULT QUIZ SESSION TYPE
        # ==================================================

        conn.execute("""
            UPDATE quiz_sessions
            SET kind = 'pre'
            WHERE kind IS NULL OR kind = ''
        """)


        # ==================================================
        # INSERT BUILT-IN QUESTIONS
        # ==================================================

        existing = {
            row[0]
            for row in conn.execute(
                "SELECT question FROM questions"
            )
        }

        letters = ["A", "B", "C", "D"]

        for topic, diff, question, correct, *wrong in QUESTIONS:

            if question in existing:
                continue

            options = [correct] + wrong

            random.shuffle(options)

            correct_letter = letters[
                options.index(correct)
            ]

            conn.execute(
                """
                INSERT INTO questions (
                    topic,
                    difficulty,
                    question,
                    option_a,
                    option_b,
                    option_c,
                    option_d,
                    correct_answer
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic,
                    diff,
                    question,
                    *options,
                    correct_letter
                )
            )

            # Prevent duplicate questions within this initialization.
            existing.add(question)


        # ==================================================
        # ASSIGN CONCEPTS TO BUILT-IN QUESTIONS
        # ==================================================

        rows = conn.execute("""
            SELECT id, topic, question
            FROM questions
            WHERE subtopic IS NULL OR subtopic = ''
        """).fetchall()

        for row in rows:

            concept = concept_for(
                row["topic"],
                row["question"]
            )

            if concept:

                conn.execute(
                    """
                    UPDATE questions
                    SET subtopic = ?
                    WHERE id = ?
                    """,
                    (
                        concept,
                        row["id"]
                    )
                )


        # ==================================================
        # COMMIT DATABASE CHANGES
        # ==================================================

        conn.commit()

        print(
            f"Database initialized successfully: {DB_NAME}"
        )

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


# ============================================================
# DATABASE INFORMATION
# ============================================================

def database_info():
    """Return basic database information for diagnostics."""

    conn = get_db()

    try:

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        user_count = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        question_count = conn.execute(
            "SELECT COUNT(*) FROM questions"
        ).fetchone()[0]

        return {
            "database_path": str(DB_NAME),
            "database_exists": DB_NAME.exists(),
            "tables": [row["name"] for row in tables],
            "user_count": user_count,
            "question_count": question_count
        }

    finally:

        conn.close()
