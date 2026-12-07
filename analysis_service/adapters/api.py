from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from analysis_service.adapters.sqlite import ReportRepository
from analysis_service.application.builds import build_report
from common.config import settings
from common.contracts import AssignmentID, Report, Submission
from common.http import call_service, http_lifespan

repository = ReportRepository(settings.analysis_db)
store_url = settings.store_url


@asynccontextmanager
async def lifespan(app: FastAPI):
    await repository.initialize()
    async with http_lifespan(app):
        yield


app = FastAPI(title="ВышBuild · Build Service", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/reports/{submission_id}")
async def analyze(submission_id: UUID, request: Request) -> Report:
    existing = await repository.get(submission_id)
    if existing is not None:
        return existing
    url = f"{store_url}/submissions/{submission_id}"
    metadata = await call_service(request, "Store", "GET", url)
    artifact = await call_service(request, "Store", "GET", f"{url}/artifact")
    submission = Submission.model_validate_json(metadata.content)
    report = await run_in_threadpool(build_report, submission, artifact.content)
    return await repository.save(report)


@app.get("/reports/{submission_id}")
async def get_report(submission_id: UUID) -> Report:
    report = await repository.get(submission_id)
    if report is None:
        raise HTTPException(404, "Отчёт ещё не сформирован или сдача не существует")
    return report


@app.get("/assignments/{assignment_id}/reports")
async def list_reports(assignment_id: AssignmentID) -> list[Report]:
    return await repository.list(assignment_id)
