# Tech Stack Document: Red Blood Cell (RBC) Counter

## Overview

This document explains every technology selected for the RBC Counter system, why it was chosen over alternatives, and exactly how it contributes to the system's features and constraints.

---

## Stack at a Glance

| Layer | Selected Technology | Deployment |
|-------|---------------------|------------|
| Frontend | React + Vite | Docker container |
| Backend API | FastAPI (Python) | Host |
| RBC Detection | OpenCV + YOLOv8 | Host |
| Local LLM Runtime | Ollama | Host |
| LLM Model | LLaMA 3 (8B) | Host (via Ollama) |
| Database | PostgreSQL | Host |
| Image Storage | Local filesystem (host-mounted) | Host |
| Containerization | Docker + Docker Compose | Frontend only |

---

## 1. Frontend — React + Vite

### What it does in this system
- Renders the patient profile form and image upload interface
- Sends the patient data and blood cell image to the backend REST API
- Displays the annotated RBC result image, cell count, and LLM-generated report
- Allows retrieval and viewing of historical patient records

### Why React
| Criterion | Reason |
|-----------|--------|
| Component model | Form inputs, image preview, report display, and history list map cleanly to reusable components |
| Ecosystem | Large library ecosystem (React Hook Form, Axios, TanStack Query) accelerates development |
| Docker fit | Builds to a static bundle served by Nginx — ideal for a lightweight container image |
| Developer familiarity | Widest adoption in modern web development; lower onboarding friction |

### Why Vite (over Create React App / Webpack)
- Significantly faster dev-server startup and hot module replacement
- Produces optimized production bundles with minimal configuration
- `VITE_API_BASE_URL` environment variable is natively supported, satisfying the spec requirement for a configurable API endpoint in the container

### Containerization
The React app is compiled to static files and served by **Nginx** inside a Docker container. This keeps the container image small (typically < 50 MB) and stateless — the container holds no business logic.

---

## 2. Backend API — FastAPI (Python)

### What it does in this system
- Receives patient profile data and blood cell image from the frontend
- Orchestrates the RBC counting pipeline (calls the CV/ML module)
- Calls the local Ollama LLM endpoint to generate the diagnostic report
- Persists all artifacts (profile, images, count, report) to PostgreSQL
- Exposes REST endpoints for result retrieval and patient record history

### Why FastAPI over alternatives

| Criterion | FastAPI | Node.js / Express | Flask |
|-----------|---------|-------------------|-------|
| Python-native | Yes — same language as OpenCV / YOLOv8 | No — requires IPC or subprocess calls to Python | Yes |
| Async support | Native (`async/await`) | Native | Limited (requires extensions) |
| Auto-generated docs | OpenAPI (Swagger UI) built-in | Manual | Manual |
| Performance | High (ASGI / Uvicorn) | High | Lower (WSGI) |
| Type safety | Pydantic models for request/response validation | TypeScript optional | None built-in |

FastAPI's Python-native environment means the CV pipeline and the API server share the same process space, eliminating cross-process overhead for image analysis.

### Key libraries
| Library | Role |
|---------|------|
| `uvicorn` | ASGI server that runs FastAPI in production |
| `pydantic` | Validates patient profile input at the API boundary |
| `python-multipart` | Handles multipart form-data uploads (image + profile) |
| `httpx` | Calls the Ollama REST API to invoke the local LLM |
| `sqlalchemy` | ORM for PostgreSQL interaction |
| `alembic` | Database migration management |
| `Pillow` | Image loading and format validation before passing to CV pipeline |

---

## 3. RBC Detection — OpenCV + YOLOv8

### What it does in this system
- Receives the uploaded blood smear image
- Applies preprocessing: grayscale conversion, Gaussian blur, CLAHE contrast enhancement
- Detects and counts individual red blood cells
- Returns the total count, per-cell bounding boxes, and an annotated output image

### Two-stage approach

#### Stage 1 — OpenCV preprocessing
OpenCV handles image normalization before detection. Blood smear images vary in staining intensity and brightness across different laboratory conditions. Contrast-limited adaptive histogram equalization (CLAHE) normalizes these variations, improving detection consistency. OpenCV is chosen here because it is lightweight, runs on CPU, and has no model weights to manage.

#### Stage 2 — YOLOv8 detection
| Criterion | YOLOv8 | Classical watershed (OpenCV only) | SAM (Segment Anything) |
|-----------|--------|-----------------------------------|------------------------|
| Accuracy on overlapping cells | High — anchor-free detection handles touching cells well | Low — watershed struggles with clumped cells | Very high |
| Inference speed | Fast (< 1 s/image on CPU for small models) | Very fast | Slow (GPU recommended) |
| Local deployment | Yes — weights bundled with deployment | Yes | Heavy model, large VRAM requirement |
| Training on custom data | Straightforward fine-tuning on RBC datasets | No learning | Requires SAM adaptation |
| Hardware requirement | CPU-capable (yolov8n) | CPU only | GPU strongly recommended |

YOLOv8 (nano or small variant) meets the ≥ 90% accuracy target on standard blood smear images while remaining deployable on host hardware without a dedicated GPU. Fine-tuning on a labeled RBC dataset (e.g., BCCD Dataset) further improves accuracy for this specific domain.

### Output artifacts
- `rbc_count` — integer total
- `confidence_score` — mean detection confidence across all detections
- `annotated_image` — PNG with bounding boxes drawn over detected cells

---

## 4. Local LLM Runtime — Ollama

### What it does in this system
- Runs the selected LLM model entirely on the host machine
- Exposes a local HTTP API (`http://localhost:11434`) that FastAPI calls
- Manages model loading, GPU/CPU offloading, and inference

### Why Ollama
The project specification explicitly requires the LLM to run **locally with no external API calls**. Ollama is the leading tool for this use case:

| Criterion | Ollama | llama.cpp (direct) | LM Studio |
|-----------|--------|-------------------|-----------|
| API surface | HTTP REST (OpenAI-compatible) | C++ library / CLI | GUI-focused, limited API |
| FastAPI integration | Simple `httpx` POST call | Requires subprocess or binding | Not suitable for server use |
| Model management | `ollama pull <model>` — simple | Manual GGUF download + config | GUI-based |
| Cross-platform | Windows / macOS / Linux | All platforms | Windows / macOS |
| Production suitable | Yes | Yes (with effort) | No |

Ollama's OpenAI-compatible API also means the integration code is minimal and well-documented.

---

## 5. LLM Model — LLaMA 3 (8B)

### What it does in this system
Receives a structured prompt containing:
- Patient profile (name, age, gender, physician, collection date)
- RBC count result and confidence score
- Normal reference ranges (male: 4.7–6.1 M/µL; female: 4.2–5.4 M/µL)

Generates a diagnostic report with:
- Summary of findings
- Comparison to reference ranges
- Clinical flags (e.g., possible anemia, polycythemia)
- Recommendation to consult a physician

### Why LLaMA 3 (8B) over alternatives

| Model | Size | Quality | Local hardware requirement |
|-------|------|---------|---------------------------|
| **LLaMA 3 8B** | ~5 GB (Q4) | High — strong instruction following, medical reasoning | 8 GB RAM minimum |
| Mistral 7B | ~4 GB (Q4) | Good — fast, efficient | 8 GB RAM minimum |
| Gemma 2B | ~1.5 GB | Moderate — limited reasoning depth | 4 GB RAM minimum |
| LLaMA 3 70B | ~40 GB | Excellent | 64 GB RAM / GPU |

LLaMA 3 8B provides the best balance of report quality and hardware accessibility. The 30-second latency target in the specification is achievable on CPU-only hardware at Q4 quantization. Mistral 7B is a drop-in fallback if hardware is more constrained.

---

## 6. Database — PostgreSQL

### What it does in this system
Stores the complete record for every analysis session:
- Patient profile fields
- File path reference to the original uploaded image
- File path reference to the annotated result image
- RBC count integer and confidence score float
- Full LLM report text
- Analysis timestamp

Supports querying historical records by patient ID or date range.

### Why PostgreSQL over alternatives

| Criterion | PostgreSQL | SQLite | MongoDB |
|-----------|------------|--------|---------|
| Concurrent writes | Handles multiple simultaneous sessions | Single-writer limitation | Yes |
| Structured patient data | Strong — enforced schema via SQL | Strong | Flexible but no schema enforcement |
| Full-text search on reports | Built-in `tsvector` / `pg_trgm` | Limited | Yes (but schema-less) |
| Production readiness | Industry standard for medical records | Suitable for single-user prototype only | Yes |
| SQLAlchemy support | First-class | First-class | Not supported by SQLAlchemy |

PostgreSQL's enforced relational schema ensures patient records maintain referential integrity — important for a medical data system. Images are stored on the **host filesystem** with only the file path persisted in the database, avoiding large binary objects in the DB.

---

## 7. Containerization — Docker + Docker Compose

### What it does in this system
- Packages the React frontend and Nginx into a single portable Docker image
- `docker-compose.yml` orchestrates the frontend container startup
- Environment variable `VITE_API_BASE_URL` is injected at container runtime to point the frontend at the correct backend host

### Why Docker for the frontend only
The specification constrains containerization to the **frontend only**. This constraint exists because:
- The RBC detection and LLM components require direct access to host GPU/CPU resources for acceptable performance
- Ollama manages model files on the host filesystem and is not designed to run efficiently inside a container in this context
- PostgreSQL is managed directly on the host for persistent, reliable storage

### Docker image design
```
Base image:    node:20-alpine   (build stage)
               nginx:alpine     (serve stage)
Build output:  /usr/share/nginx/html
Exposed port:  80 (Nginx inside container)
Host port:     3000 → 80  (avoids conflicts with services on port 80)
Config:        nginx.conf with proxy-friendly settings
```

A multi-stage Dockerfile is used: the Node build stage compiles the React app, and the Nginx serve stage copies only the static output — keeping the final image under 50 MB.

---

## Component Interaction Summary

```
┌─────────────────────────────────────┐
│         Docker Container            │
│  React (Vite) + Nginx               │
│  Host 3000 → Container 80           │
└──────────────┬──────────────────────┘
               │ HTTP REST (VITE_API_BASE_URL)
               ▼
┌──────────────────────────────────────────────┐
│              Host Machine                    │
│                                              │
│  ┌─────────────────────────────────────┐     │
│  │  FastAPI  (Uvicorn, port 8000)      │     │
│  │  - Validates input (Pydantic)       │     │
│  │  - Orchestrates pipeline            │     │
│  └────┬──────────────┬─────────────────┘     │
│       │              │                       │
│       ▼              ▼                       │
│  ┌──────────┐  ┌─────────────────────┐       │
│  │ OpenCV + │  │ Ollama              │       │
│  │ YOLOv8   │  │ LLaMA 3 8B          │       │
│  │ (CV/ML)  │  │ port 11434          │       │
│  └────┬─────┘  └──────────┬──────────┘       │
│       │                   │                  │
│       └──────┬────────────┘                  │
│              ▼                               │
│       ┌─────────────┐  ┌──────────────────┐  │
│       │ PostgreSQL  │  │ Filesystem       │  │
│       │ (records)   │  │ (image files)    │  │
│       └─────────────┘  └──────────────────┘  │
└──────────────────────────────────────────────┘
```

---

## Dependency Summary

```
Frontend (container)
  react ^18
  vite ^5
  axios ^1
  react-hook-form ^7
  nginx:alpine (serve)

Backend (host)
  python ^3.13
  fastapi ^0.115
  uvicorn ^0.32
  pydantic ^2.10
  python-multipart ^0.0.20
  httpx ^0.28
  sqlalchemy ^2.0
  alembic ^1.14
  Pillow ^11.1
  opencv-python ^4.9
  ultralytics (YOLOv8) ^8

LLM Runtime (host)
  ollama (latest)
  model: llama3:8b

Database (host)
  postgresql ^16
```
