from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from common.contracts import Submission


class ArtifactWriter(Protocol):
    def save(self, submission: Submission, content: bytes) -> None: ...


def register(
    repository: ArtifactWriter, student: str, assignment_id: str, filename: str, content: bytes
) -> Submission:
    submission = Submission(
        id=uuid4(),
        student=student,
        assignment_id=assignment_id,
        filename=filename,
        submitted_at=datetime.now(UTC),
    )
    repository.save(submission, content)
    return submission
