
import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = DATABASE_DIR / "reproducibility.db"


# ============================================================
# COMMON HELPERS
# ============================================================

def get_timestamp():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def get_connection():
    """Create and return a SQLite database connection."""

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def serialize_data(data):
    """Convert Python data into JSON text."""

    return json.dumps(
        data,
        ensure_ascii=False,
        default=str,
    )


def deserialize_data(data):
    """Convert JSON text into Python data."""

    if data is None:
        return None

    return json.loads(data)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def initialize_database():
    """Create the required database tables if they do not exist."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                paper_filename TEXT NOT NULL,
                paper_path TEXT,
                paper_title TEXT,
                current_stage TEXT DEFAULT 'Stage 2',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS stage_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                stage_name TEXT NOT NULL,
                stage_data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                FOREIGN KEY (project_id)
                    REFERENCES projects(project_id)
                    ON DELETE CASCADE,

                UNIQUE(project_id, stage_name)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_projects_updated
            ON projects(updated_at DESC)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_stage_records_project
            ON stage_records(project_id)
        """)


# ============================================================
# CREATE PROJECT
# ============================================================

def create_project(
    paper_filename,
    paper_path=None,
    pdf_result=None,
):
    """
    Create a new research project.

    The initial PDF processing result is also stored.
    """

    if not paper_filename:
        raise ValueError("Paper filename is required.")

    project_id = str(uuid.uuid4())
    timestamp = get_timestamp()

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO projects (
                project_id,
                paper_filename,
                paper_path,
                paper_title,
                current_stage,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                paper_filename,
                str(paper_path) if paper_path else None,
                None,
                "Stage 2",
                timestamp,
                timestamp,
            ),
        )

        if pdf_result is not None:

            connection.execute(
                """
                INSERT INTO stage_records (
                    project_id,
                    stage_name,
                    stage_data,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    "stage2_pdf",
                    serialize_data(pdf_result),
                    timestamp,
                    timestamp,
                ),
            )

    return project_id


# ============================================================
# SAVE OR UPDATE A STAGE
# ============================================================

def save_stage_data(
    project_id,
    stage_name,
    stage_data,
    current_stage=None,
    paper_title=None,
):
    """
    Save or update a particular stage for a project.

    Existing stage records are updated instead of duplicated.
    """

    if not project_id:
        raise ValueError("Project ID is required.")

    if not stage_name:
        raise ValueError("Stage name is required.")

    timestamp = get_timestamp()
    serialized = serialize_data(stage_data)

    with get_connection() as connection:

        project = connection.execute(
            """
            SELECT project_id
            FROM projects
            WHERE project_id = ?
            """,
            (project_id,),
        ).fetchone()

        if project is None:
            raise ValueError("Research project was not found.")

        connection.execute(
            """
            INSERT INTO stage_records (
                project_id,
                stage_name,
                stage_data,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(project_id, stage_name)
            DO UPDATE SET
                stage_data = excluded.stage_data,
                updated_at = excluded.updated_at
            """,
            (
                project_id,
                stage_name,
                serialized,
                timestamp,
                timestamp,
            ),
        )

        if current_stage or paper_title:

            connection.execute(
                """
                UPDATE projects
                SET
                    current_stage = COALESCE(?, current_stage),
                    paper_title = COALESCE(?, paper_title),
                    updated_at = ?
                WHERE project_id = ?
                """,
                (
                    current_stage,
                    paper_title,
                    timestamp,
                    project_id,
                ),
            )

        else:

            connection.execute(
                """
                UPDATE projects
                SET updated_at = ?
                WHERE project_id = ?
                """,
                (timestamp, project_id),
            )


# ============================================================
# GET ALL PROJECTS
# ============================================================

def list_projects():
    """Return all saved projects, newest updated first."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                project_id,
                paper_filename,
                paper_path,
                paper_title,
                current_stage,
                created_at,
                updated_at
            FROM projects
            ORDER BY updated_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ============================================================
# GET ONE PROJECT
# ============================================================

def get_project(project_id):
    """
    Retrieve project metadata and all saved stage records.
    """

    with get_connection() as connection:

        project_row = connection.execute(
            """
            SELECT *
            FROM projects
            WHERE project_id = ?
            """,
            (project_id,),
        ).fetchone()

        if project_row is None:
            return None

        stage_rows = connection.execute(
            """
            SELECT stage_name, stage_data
            FROM stage_records
            WHERE project_id = ?
            """,
            (project_id,),
        ).fetchall()

    project = dict(project_row)

    project["stages"] = {
        row["stage_name"]: deserialize_data(row["stage_data"])
        for row in stage_rows
    }

    return project


# ============================================================
# DELETE PROJECT
# ============================================================

def delete_project(project_id):
    """
    Delete a project and its database stage records.

    This does not delete the original PDF from the uploads folder.
    """

    if not project_id:
        raise ValueError("Project ID is required.")

    with get_connection() as connection:

        cursor = connection.execute(
            """
            DELETE FROM projects
            WHERE project_id = ?
            """,
            (project_id,),
        )

        if cursor.rowcount == 0:
            return False

    return True
