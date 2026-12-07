from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
AssignmentID = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
MAX_UPLOAD = 5 * 1024 * 1024


class Submission(BaseModel):
    id: UUID
    student: Label
    assignment_id: AssignmentID
    filename: Label
    submitted_at: datetime


class Check(BaseModel):
    name: str
    passed: bool
    detail: str


class Report(BaseModel):
    submission: Submission
    analyzed_at: datetime
    status: Literal["passed", "failed"]
    success: bool
    checks: list[Check]


class Summary(BaseModel):
    assignment_id: AssignmentID
    total: int
    passed: int
    failed: int
    pending: int
    submissions: list[Submission]
    reports: list[Report]
