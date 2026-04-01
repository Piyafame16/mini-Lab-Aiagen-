from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, Field


class PatientProfileIn(BaseModel):
    patient_id: str = Field(..., min_length=1, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=200)
    date_of_birth: date
    gender: str = Field(..., pattern="^(male|female|other)$")
    attending_physician: str = Field(..., min_length=1, max_length=200)
    collection_datetime: datetime
    notes: Optional[str] = None


class AnalysisResultOut(BaseModel):
    id: str
    patient_id: str
    full_name: str
    date_of_birth: date
    gender: str
    attending_physician: str
    collection_datetime: datetime
    notes: Optional[str]
    rbc_count: Optional[int]
    confidence_score: Optional[float]
    original_image_path: Optional[str]
    annotated_image_path: Optional[str]
    report_text: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PatientRecordOut(BaseModel):
    id: str
    patient_id: str
    full_name: str
    collection_datetime: datetime
    rbc_count: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}
