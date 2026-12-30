"""Transactional SQLite storage. Browser credentials never appear in the database."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = """
CREATE TABLE IF NOT EXISTS learners (
  id TEXT PRIMARY KEY, credential TEXT UNIQUE NOT NULL, name TEXT NOT NULL, created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS progress (
  learner TEXT NOT NULL REFERENCES learners(id) ON DELETE CASCADE, skill TEXT NOT NULL,
  mastery REAL NOT NULL CHECK(mastery >= 0 AND mastery <= 1), total INTEGER NOT NULL,
  correct INTEGER NOT NULL, last_practice TEXT NOT NULL, PRIMARY KEY (learner, skill)
);
CREATE TABLE IF NOT EXISTS tickets (
  id TEXT PRIMARY KEY, learner TEXT NOT NULL REFERENCES learners(id) ON DELETE CASCADE,
  question TEXT NOT NULL, skill TEXT NOT NULL, created TEXT NOT NULL,
  result TEXT, choice INTEGER, graded TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS unique_open_ticket ON tickets(learner,skill) WHERE result IS NULL;
CREATE INDEX IF NOT EXISTS answers_by_learner ON tickets(learner,graded);
CREATE INDEX IF NOT EXISTS tickets_by_question ON tickets(learner,question,created);
"""

def db_path():
    default = Path(os.environ["DATA_DIR"]) / "skillpath.db" if os.environ.get("DATA_DIR") else ROOT / "var" / "skillpath.db"
    return Path(os.environ.get("SKILLPATH_DB_PATH", str(default))).expanduser()

def connect():
    db = sqlite3.connect(db_path(), timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    return db

def initialize():
    db_path().parent.mkdir(parents=True, exist_ok=True)
    db = connect()
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
    finally:
        db.close()

@contextmanager
def transaction(write=False):
    db = connect()
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()
