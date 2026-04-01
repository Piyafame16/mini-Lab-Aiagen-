import uuid
from datetime import datetime, date

from sqlalchemy import String, Integer, Float, Text, DateTime, Date, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PatientRecord(Base):
    __tablename__ = "patient_records"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)
    attending_physician: Mapped[str] = mapped_column(String(200), nullable=False)
    collection_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Analysis results — populated after pipeline completes
    rbc_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    original_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    annotated_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    report_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
