from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from common.contracts import Report
from common.database import initialize_table, sqlite_engine
from models.report import ReportModel


class ReportRepository:
    def __init__(self, path: Path):
        self._path = path
        self._engine = sqlite_engine(path)
        self._sessions = async_sessionmaker(self._engine)

    async def initialize(self) -> None:
        await initialize_table(self._engine, self._path, ReportModel.__table__)

    async def get(self, submission_id: UUID) -> Report | None:
        statement = select(ReportModel.report).where(
            ReportModel.submission_id == str(submission_id)
        )
        async with self._sessions() as session:
            report_json = (await session.execute(statement)).scalar_one_or_none()
        return None if report_json is None else Report.model_validate_json(report_json)

    async def save(self, report: Report) -> Report:
        submission_id = str(report.submission.id)
        statement = (
            insert(ReportModel)
            .values(
                submission_id=submission_id,
                assignment_id=report.submission.assignment_id,
                report=report.model_dump_json(),
            )
            .on_conflict_do_nothing(index_elements=[ReportModel.submission_id])
        )
        query = select(ReportModel.report).where(ReportModel.submission_id == submission_id)
        async with self._sessions.begin() as session:
            await session.execute(statement)
            report_json = (await session.execute(query)).scalar_one()
        return Report.model_validate_json(report_json)

    async def list(self, assignment_id: str) -> list[Report]:
        statement = select(ReportModel.report).where(ReportModel.assignment_id == assignment_id)
        async with self._sessions() as session:
            rows = await session.scalars(statement)
        return [Report.model_validate_json(report_json) for report_json in rows]
