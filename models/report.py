import sqlalchemy as sa

from models.base import Base


class ReportModel(Base):
    __tablename__ = "reports"
    __table_args__ = (sa.Index("reports_assignment", "assignment_id"),)

    submission_id = sa.Column("submission_id", sa.Text, primary_key=True)
    assignment_id = sa.Column("assignment_id", sa.Text, nullable=False)
    report = sa.Column("report", sa.Text, nullable=False)
