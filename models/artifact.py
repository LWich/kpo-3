import sqlalchemy as sa

from models.base import Base


class ArtifactModel(Base):
    __tablename__ = "artifacts"
    __table_args__ = (sa.Index("artifacts_assignment", "assignment_id", "submitted_at", "id"),)

    id = sa.Column("id", sa.Text, primary_key=True)
    assignment_id = sa.Column("assignment_id", sa.Text, nullable=False)
    submitted_at = sa.Column("submitted_at", sa.Text, nullable=False)
    submission_metadata = sa.Column("metadata", sa.Text, nullable=False)
    content = sa.Column("content", sa.LargeBinary, nullable=False)
