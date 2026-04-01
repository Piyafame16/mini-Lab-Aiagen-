from fastapi import APIRouter

router = APIRouter()


# ── Stub endpoints — fully implemented in Phase 4 ─────────────────────────────

@router.post("/analyze", tags=["Analysis"])
async def analyze():
    """Receive patient profile + blood cell image, run full pipeline."""
    return {"message": "Not yet implemented — coming in Phase 4"}


@router.get("/patients", tags=["Patients"])
async def list_patients():
    """Return paginated list of all patient analysis records."""
    return {"message": "Not yet implemented — coming in Phase 4"}


@router.get("/patients/{record_id}", tags=["Patients"])
async def get_patient(record_id: str):
    """Return full details of a single analysis record."""
    return {"message": "Not yet implemented — coming in Phase 4"}


@router.get("/images/{filename}", tags=["Images"])
async def get_image(filename: str):
    """Serve stored image (original or annotated)."""
    return {"message": "Not yet implemented — coming in Phase 4"}
