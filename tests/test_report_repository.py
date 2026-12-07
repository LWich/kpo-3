import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from analysis_service.adapters.sqlite import ReportRepository
from analysis_service.application.builds import build_report
from common.contracts import Submission


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_concurrent_saves_return_the_same_persisted_report(tmp_path):
    repository = ReportRepository(tmp_path / "reports.sqlite3")
    await repository.initialize()
    submission = Submission(
        id=uuid4(),
        student="Анна",
        assignment_id="hw-3",
        filename="main.py",
        submitted_at=datetime.now(UTC),
    )
    candidates = [build_report(submission, b"print(1)"), build_report(submission, b"def")]

    first, second = await asyncio.gather(*(repository.save(report) for report in candidates))

    assert first in candidates
    assert first == second
    assert await repository.list(submission.assignment_id) == [first]
