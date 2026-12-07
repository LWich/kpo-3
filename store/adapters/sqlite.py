from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from common.contracts import Submission
from common.database import initialize_table, sqlite_engine
from models.artifact import ArtifactModel


class ArtifactRepository:
    def __init__(self, path: Path):
        self._path = path
        self._engine = sqlite_engine(path)
        self._sessions = async_sessionmaker(self._engine)

    async def initialize(self) -> None:
        await initialize_table(self._engine, self._path, ArtifactModel.__table__)

    async def save(self, submission: Submission, content: bytes) -> None:
        artifact = ArtifactModel(
            id=str(submission.id),
            assignment_id=submission.assignment_id,
            submitted_at=submission.submitted_at.isoformat(),
            submission_metadata=submission.model_dump_json(),
            content=content,
        )
        async with self._sessions.begin() as session:
            session.add(artifact)

    async def get(self, submission_id: UUID) -> tuple[Submission, bytes] | None:
        statement = select(ArtifactModel.submission_metadata, ArtifactModel.content).where(
            ArtifactModel.id == str(submission_id)
        )
        async with self._sessions() as session:
            row = (await session.execute(statement)).one_or_none()
        if row is None:
            return None
        metadata, content = row
        return Submission.model_validate_json(metadata), content

    async def list(self, assignment_id: str) -> list[Submission]:
        statement = (
            select(ArtifactModel.submission_metadata)
            .where(ArtifactModel.assignment_id == assignment_id)
            .order_by(ArtifactModel.submitted_at, ArtifactModel.id)
        )
        async with self._sessions() as session:
            rows = await session.scalars(statement)
        return [Submission.model_validate_json(metadata) for metadata in rows]
