
"""Database layer for Smart Learning Ecosystem."""
import sqlite3
import random
from datetime import datetime, date

from questions_data import QUESTIONS
from concepts_data import concept_for

DB_NAME = "database.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


ASSESSMENT_ONLY = (
    "AND COALESCE(topic, '') != 'Spaced Revision' "
    "AND COALESCE(topic, '') NOT LIKE 'Practice:%'"
)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today_str():
    return date.today().isoformat()


def add_column(conn, table, column_def):
    name = column_def.split()[0]
    existing = [
        row[1] for row in conn.execute(f"PRAGMA table_info({table})")
    ]
    if name not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")


def init_db():
    conn = get_db()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            attendance REAL,
            attendance_set INTEGER DEFAULT 0
        );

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

        CREATE TABLE IF NOT EXISTS quiz_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT,
            score INTEGER DEFAULT 0,
            total INTEGER DEFAULT 0,
            date TEXT DEFAULT CURRENT_TIMESTAMP,
            kind TEXT DEFAULT 'pre'
        );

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

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            box INTEGER DEFAULT 0,
            due_date TEXT NOT NULL,
            UNIQUE(user_id, question_id)
        );

        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            ip TEXT,
            success INTEGER,
            ts REAL
        );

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

        CREATE TABLE IF NOT EXISTS tutor_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            concept TEXT NOT NULL,
            asked INTEGER DEFAULT 1,
            last_date TEXT,
            UNIQUE(user_id, concept)
        );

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

        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            date TEXT
        );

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

    # Migrations for older databases.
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

    # Keep existing quiz records as normal pre/regular quizzes.
    conn.execute("""
        UPDATE quiz_sessions
        SET kind = 'pre'
        WHERE kind IS NULL OR kind = ''
    """)

    # Add built-in questions without duplicating existing questions.
    existing = {
        row[0]
        for row in conn.execute("SELECT question FROM questions")
    }

    letters = ["A", "B", "C", "D"]

    for topic, diff, question, correct, *wrong in QUESTIONS:
        if question in existing:
            continue

        options = [correct] + wrong
        random.shuffle(options)
        correct_letter = letters[options.index(correct)]

        conn.execute(
            """
            INSERT INTO questions (
                topic, difficulty, question,
                option_a, option_b, option_c, option_d,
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

    # Assign concepts to built-in questions.
    rows = conn.execute("""
        SELECT id, topic, question
        FROM questions
        WHERE subtopic IS NULL OR subtopic = ''
    """).fetchall()

    for row in rows:
        concept = concept_for(row["topic"], row["question"])
        if concept:
            conn.execute(
                "UPDATE questions SET subtopic = ? WHERE id = ?",
                (concept, row["id"])
            )

    conn.commit()
    conn.close()
