import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from analysis_service.adapters.sqlite import ReportRepository
from analysis_service.application.builds import build_report
from common.contracts import AssignmentID, Report, Submission
from common.http import call_service, http_lifespan

repository = ReportRepository(Path(os.environ.get("ANALYSIS_DB", "data/analysis.sqlite3")))
store_url = os.environ.get("STORE_URL", "http://127.0.0.1:8001")


@asynccontextmanager
async def lifespan(app: FastAPI):
    repository.initialize()
    async with http_lifespan(app):
        yield


app = FastAPI(title="ВышBuild · Build Service", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/reports/{submission_id}")
async def analyze(submission_id: UUID, request: Request) -> Report:
    existing = await run_in_threadpool(repository.get, submission_id)
    if existing is not None:
        return existing
    url = f"{store_url}/submissions/{submission_id}"
    metadata = await call_service(request, "Store", "GET", url)
    artifact = await call_service(request, "Store", "GET", f"{url}/artifact")
    submission = Submission.model_validate_json(metadata.content)
    report = await run_in_threadpool(build_report, submission, artifact.content)
    return await run_in_threadpool(repository.save, report)


@app.get("/reports/{submission_id}")
def get_report(submission_id: UUID) -> Report:
    report = repository.get(submission_id)
    if report is None:
        raise HTTPException(404, "Отчёт ещё не сформирован или сдача не существует")
    return report


@app.get("/assignments/{assignment_id}/reports")
def list_reports(assignment_id: AssignmentID) -> list[Report]:
    return repository.list(assignment_id)
