from datetime import UTC, datetime

from analysis_service.domain.heuristics import inspect_artifact
from common.contracts import Report, Submission


def build_report(submission: Submission, content: bytes) -> Report:
    checks = inspect_artifact(submission.filename, content)
    success = all(check.passed for check in checks)
    return Report(
        submission=submission,
        analyzed_at=datetime.now(UTC),
        checks=checks,
        status="passed" if success else "failed",
        success=success,
    )
