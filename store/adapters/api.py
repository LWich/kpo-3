from contextlib import asynccontextmanager
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from common.config import settings
from common.contracts import AssignmentID, Label, Submission
from common.upload import read_upload
from store.adapters.sqlite import ArtifactRepository
from store.application.submissions import register

repository = ArtifactRepository(settings.store_db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await repository.initialize()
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
    return await register(repository, student, assignment_id, filename, content)


async def find(submission_id: UUID) -> tuple[Submission, bytes]:
    artifact = await repository.get(submission_id)
    if artifact is None:
        raise HTTPException(404, "Сдача не найдена")
    return artifact


@app.get("/submissions/{submission_id}")
async def get_submission(submission_id: UUID) -> Submission:
    submission, _ = await find(submission_id)
    return submission


@app.get("/submissions/{submission_id}/artifact")
async def get_artifact(submission_id: UUID) -> Response:
    submission, content = await find(submission_id)
    filename = quote(submission.filename)
    return Response(
        content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@app.get("/assignments/{assignment_id}/submissions")
async def list_submissions(assignment_id: AssignmentID) -> list[Submission]:
    return await repository.list(assignment_id)
