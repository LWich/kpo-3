import os
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import TypeAdapter

from common.contracts import AssignmentID, Label, Report, Submission, Summary
from common.http import call_service, http_lifespan
from common.upload import read_upload
from gateway.application.summary import summarize

store_url = os.environ.get("STORE_URL", "http://127.0.0.1:8001")
analysis_url = os.environ.get("ANALYSIS_URL", "http://127.0.0.1:8002")
static_dir = Path(__file__).resolve().parents[1] / "web"
app = FastAPI(
    title="ВышBuild",
    description="Приём и эвристическая проверка студенческих работ",
    lifespan=http_lifespan,
)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


async def request_report(request: Request, submission_id: UUID, method: str) -> Report:
    response = await call_service(
        request,
        "Analyze",
        method,
        f"{analysis_url}/reports/{submission_id}",
    )
    return Report.model_validate_json(response.content)


@app.post("/submissions", status_code=201, summary="Принять работу и проверить её")
async def submit(
    request: Request,
    student: Annotated[Label, Form()],
    assignment_id: Annotated[AssignmentID, Form()],
    file: Annotated[UploadFile, File()],
) -> Report:
    content = await read_upload(file)
    response = await call_service(
        request,
        "Store",
        "POST",
        f"{store_url}/submissions",
        data={"student": student, "assignment_id": assignment_id},
        files={"file": (file.filename or "upload", content)},
    )
    submission = Submission.model_validate_json(response.content)
    try:
        return await request_report(request, submission.id, "POST")
    except HTTPException as exc:
        raise HTTPException(
            exc.status_code,
            {
                "message": "Сдача сохранена. Запрос анализа завершился ошибкой.",
                "reason": exc.detail,
                "submission_id": str(submission.id),
            },
        ) from exc


@app.get("/submissions/{submission_id}/report", summary="Получить отчёт по сдаче")
async def report(submission_id: UUID, request: Request) -> Report:
    return await request_report(request, submission_id, "GET")


@app.post("/submissions/{submission_id}/analyze", summary="Повторить запрос анализа")
async def retry(submission_id: UUID, request: Request) -> Report:
    return await request_report(request, submission_id, "POST")


@app.get("/submissions/{submission_id}/artifact", summary="Скачать исходный файл")
async def artifact(submission_id: UUID, request: Request) -> Response:
    response = await call_service(
        request,
        "Store",
        "GET",
        f"{store_url}/submissions/{submission_id}/artifact",
    )
    return Response(
        response.content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": response.headers["Content-Disposition"]},
    )


@app.get("/assignments/{assignment_id}/reports", summary="Получить сводку по заданию")
async def assignment_reports(assignment_id: AssignmentID, request: Request) -> Summary:
    submissions = await call_service(
        request,
        "Store",
        "GET",
        f"{store_url}/assignments/{assignment_id}/submissions",
    )
    reports = await call_service(
        request,
        "Analyze",
        "GET",
        f"{analysis_url}/assignments/{assignment_id}/reports",
    )
    return summarize(
        assignment_id,
        TypeAdapter(list[Submission]).validate_json(submissions.content),
        TypeAdapter(list[Report]).validate_json(reports.content),
    )
