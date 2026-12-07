import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from common.contracts import AssignmentID, Label, Submission
from common.upload import read_upload
from store.adapters.sqlite import ArtifactRepository
from store.application.submissions import register

repository = ArtifactRepository(Path(os.environ.get("STORE_DB", "data/store.sqlite3")))


@asynccontextmanager
async def lifespan(app: FastAPI):
    repository.initialize()
    yield


app = FastAPI(title="ВышBuild · File Storing Service", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/submissions", status_code=201)
async def create_submission(
    student: Annotated[Label, Form()],
    assignment_id: Annotated[AssignmentID, Form()],
    file: Annotated[UploadFile, File()],
) -> Submission:
    content = await read_upload(file)
    filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not filename or len(filename) > 120 or any(ord(char) < 32 for char in filename):
        raise HTTPException(422, "Имя файла должно содержать от 1 до 120 символов")
    return await run_in_threadpool(register, repository, student, assignment_id, filename, content)


def find(submission_id: UUID) -> tuple[Submission, bytes]:
    artifact = repository.get(submission_id)
    if artifact is None:
        raise HTTPException(404, "Сдача не найдена")
    return artifact


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: UUID) -> Submission:
    return find(submission_id)[0]


@app.get("/submissions/{submission_id}/artifact")
def get_artifact(submission_id: UUID) -> Response:
    submission, content = find(submission_id)
    filename = quote(submission.filename)
    return Response(
        content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@app.get("/assignments/{assignment_id}/submissions")
def list_submissions(assignment_id: AssignmentID) -> list[Submission]:
    return repository.list(assignment_id)
