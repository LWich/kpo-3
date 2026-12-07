from pathlib import Path
from uuid import UUID

from common.contracts import Report
from common.database import database


class ReportRepository:
    def __init__(self, path: Path):
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with database(self.path) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    submission_id TEXT PRIMARY KEY,
                    assignment_id TEXT NOT NULL,
                    report TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS reports_assignment ON reports(assignment_id)")

    def get(self, submission_id: UUID) -> Report | None:
        with database(self.path) as db:
            row = db.execute(
                "SELECT report FROM reports WHERE submission_id = ?", (str(submission_id),)
            ).fetchone()
        return None if row is None else Report.model_validate_json(row["report"])

    def save(self, report: Report) -> Report:
        with database(self.path) as db:
            db.execute(
                "INSERT INTO reports VALUES (?, ?, ?) ON CONFLICT(submission_id) DO NOTHING",
                (
                    str(report.submission.id),
                    report.submission.assignment_id,
                    report.model_dump_json(),
                ),
            )
            row = db.execute(
                "SELECT report FROM reports WHERE submission_id = ?", (str(report.submission.id),)
            ).fetchone()
        return Report.model_validate_json(row["report"])

    def list(self, assignment_id: str) -> list[Report]:
        with database(self.path) as db:
            rows = db.execute(
                "SELECT report FROM reports WHERE assignment_id = ?", (assignment_id,)
            ).fetchall()
        return [Report.model_validate_json(row["report"]) for row in rows]
