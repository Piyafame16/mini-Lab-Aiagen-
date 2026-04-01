from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as v1_router

app = FastAPI(
    title="RBC Counter API",
    version="1.0.0",
    description="Red Blood Cell counting and LLM report generation API",
)

# ── CORS ───────────────────────────────────────────────────────────────────────
# Allow the containerised frontend (port 3000) and the Vite dev server (5173).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",   # Docker container (production)
        "http://localhost:5173",   # Vite dev server (development)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(v1_router, prefix="/api/v1")


# ── Health check ───────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
