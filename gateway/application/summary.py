from common.contracts import Report, Submission, Summary


def summarize(assignment_id: str, submissions: list[Submission], reports: list[Report]) -> Summary:
    by_id = {report.submission.id: report for report in reports}
    matching = [by_id[item.id] for item in submissions if item.id in by_id]
    passed = sum(report.success for report in matching)
    return Summary(
        assignment_id=assignment_id,
        total=len(submissions),
        passed=passed,
        failed=len(matching) - passed,
        pending=len(submissions) - len(matching),
        submissions=submissions,
        reports=matching,
    )
