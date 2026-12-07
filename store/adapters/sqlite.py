from pathlib import Path
from uuid import UUID

from common.contracts import Submission
from common.database import database


class ArtifactRepository:
    def __init__(self, path: Path):
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with database(self.path) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS artifacts (
                    id TEXT PRIMARY KEY, assignment_id TEXT NOT NULL,
                    submitted_at TEXT NOT NULL, metadata TEXT NOT NULL, content BLOB NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS artifacts_assignment
                ON artifacts(assignment_id, submitted_at, id)
            """)

    def save(self, submission: Submission, content: bytes) -> None:
        with database(self.path) as db:
            db.execute(
                "INSERT INTO artifacts VALUES (?, ?, ?, ?, ?)",
                (
                    str(submission.id),
                    submission.assignment_id,
                    submission.submitted_at.isoformat(),
                    submission.model_dump_json(),
                    content,
                ),
            )

    def get(self, submission_id: UUID) -> tuple[Submission, bytes] | None:
        with database(self.path) as db:
            row = db.execute(
                "SELECT metadata, content FROM artifacts WHERE id = ?", (str(submission_id),)
            ).fetchone()
        if row is None:
            return None
        return Submission.model_validate_json(row["metadata"]), row["content"]

    def list(self, assignment_id: str) -> list[Submission]:
        with database(self.path) as db:
            rows = db.execute(
                "SELECT metadata FROM artifacts WHERE assignment_id = ? ORDER BY submitted_at, id",
                (assignment_id,),
            ).fetchall()
        return [Submission.model_validate_json(row["metadata"]) for row in rows]
