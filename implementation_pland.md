# Implementation Plan: Red Blood Cell (RBC) Counter

## Overview

This plan breaks the project into sequential phases. Each phase produces a working, testable increment and has clear entry/exit criteria. Phases must be completed in order because each phase's output is a dependency for the next.

---

## Repository Structure

```
rbc-counter/
├── frontend/                     # React + Vite app (containerized)
│   ├── public/
│   ├── src/
│   │   ├── api/                  # Axios API client
│   │   ├── components/           # Reusable UI components
│   │   ├── pages/                # Page-level components
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── .env.example
│   └── package.json
│
├── backend/                      # FastAPI application (host)
│   ├── app/
│   │   ├── api/                  # Route handlers
│   │   ├── core/                 # Config, settings
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── rbc_counter.py    # OpenCV + YOLOv8 pipeline
│   │   │   ├── llm_reporter.py   # Ollama integration
│   │   │   └── storage.py        # File save/retrieve helpers
│   │   └── main.py
│   ├── alembic/                  # DB migrations
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── model/                        # YOLOv8 weights and training scripts
│   ├── weights/
│   │   └── rbc_yolov8n.pt        # Fine-tuned model weights
│   └── train/                    # Training notebooks / scripts (optional)
│
├── storage/                      # Host-mounted image storage directory
│   ├── originals/
│   └── annotated/
│
├── docker-compose.yml            # Starts frontend container only
└── README.md
```

---

## Phase Overview

| Phase | Name | Deliverable |
|-------|------|-------------|
| 0 | Environment Setup | All tools installed and verified on host |
| 1 | Database & Backend Skeleton | FastAPI running, DB schema created, migrations applied |
| 2 | RBC Detection Service | OpenCV + YOLOv8 counting pipeline working end-to-end |
| 3 | LLM Report Service | Ollama integrated, report generation working |
| 4 | Backend API — Full Endpoints | All REST endpoints complete and tested |
| 5 | Frontend — UI Implementation | React app complete, talking to backend |
| 6 | Frontend Containerization | Docker image built, docker-compose running |
| 7 | Integration Testing & Validation | Full pipeline tested, NFRs verified |

---

## Phase 0 — Environment Setup

**Goal:** Every required tool is installed and reachable on the host before writing a single line of application code.

### Tasks

#### 0.1 — Install Python 3.11+
- Download and install Python 3.11 (or later) from python.org
- Verify: `python --version`
- Create a project virtual environment: `python -m venv .venv`
- Activate: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Linux/macOS)

#### 0.2 — Install Node.js 20+
- Download and install Node.js 20 LTS from nodejs.org
- Verify: `node --version` and `npm --version`

#### 0.3 — Install PostgreSQL 16
- Install PostgreSQL 16 from postgresql.org
- Create a database and user for the project:
  ```sql
  CREATE DATABASE rbc_counter;
  CREATE USER rbc_user WITH PASSWORD 'changeme';
  GRANT ALL PRIVILEGES ON DATABASE rbc_counter TO rbc_user;
  ```
- Verify connection: `psql -U rbc_user -d rbc_counter`

#### 0.4 — Install Ollama and Pull LLaMA 3 Model
- Download and install Ollama from ollama.com
- Pull the model:
  ```
  ollama pull llama3:8b
  ```
- Verify the Ollama API is running:
  ```
  curl http://localhost:11434/api/tags
  ```

#### 0.5 — Install Docker Desktop
- Install Docker Desktop (includes Docker Compose v2)
- Verify: `docker --version` and `docker compose version`

#### 0.6 — Create Project Directory Structure
- Create the repository root folder and all subdirectories as defined in the Repository Structure above
- Initialize a Git repository: `git init`
- Create `.gitignore` (exclude `.venv/`, `__pycache__/`, `*.pt` weights, `storage/`, `.env` files)

### Exit Criteria
- `python --version`, `node --version`, `psql --version`, `ollama list`, `docker --version` all return expected versions
- PostgreSQL `rbc_counter` database is accessible
- `ollama list` shows `llama3:8b` model downloaded

---

## Phase 1 — Database & Backend Skeleton

**Goal:** FastAPI server starts, connects to PostgreSQL, and the database schema exists via Alembic migrations.

### Tasks

#### 1.1 — Install Backend Dependencies
Create `backend/requirements.txt`:
```
fastapi==0.110.0
uvicorn[standard]==0.29.0
pydantic==2.7.0
pydantic-settings==2.2.1
python-multipart==0.0.9
httpx==0.27.0
sqlalchemy==2.0.29
alembic==1.13.1
psycopg2-binary==2.9.9
Pillow==10.3.0
python-dotenv==1.0.1
```
Install: `pip install -r requirements.txt`

#### 1.2 — Configure Application Settings
Create `backend/app/core/config.py` using `pydantic-settings`:
- `DATABASE_URL` — PostgreSQL connection string
- `OLLAMA_BASE_URL` — defaults to `http://localhost:11434`
- `OLLAMA_MODEL` — defaults to `llama3:8b`
- `STORAGE_PATH` — host path to image storage directory
- `MAX_IMAGE_SIZE_MB` — defaults to 20

Create `backend/.env` from `.env.example` and populate values.

#### 1.3 — Define Database Models
Create `backend/app/models/patient.py` — SQLAlchemy ORM model:

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID (PK) | Auto-generated |
| `patient_id` | VARCHAR(50) | Lab-assigned ID |
| `full_name` | VARCHAR(200) | |
| `date_of_birth` | DATE | |
| `gender` | VARCHAR(10) | male / female / other |
| `attending_physician` | VARCHAR(200) | |
| `collection_datetime` | TIMESTAMP | |
| `notes` | TEXT | Nullable |
| `rbc_count` | INTEGER | Result from CV pipeline |
| `confidence_score` | FLOAT | Mean detection confidence |
| `original_image_path` | VARCHAR(500) | Filesystem path |
| `annotated_image_path` | VARCHAR(500) | Filesystem path |
| `report_text` | TEXT | LLM-generated report |
| `created_at` | TIMESTAMP | Auto-set on insert |

#### 1.4 — Set Up Alembic Migrations
- Initialize Alembic: `alembic init alembic`
- Configure `alembic/env.py` to use the app's `DATABASE_URL` and import all models
- Generate initial migration: `alembic revision --autogenerate -m "create_patient_table"`
- Apply migration: `alembic upgrade head`
- Verify table exists in PostgreSQL: `\dt` in psql

#### 1.5 — Create FastAPI App Entry Point
Create `backend/app/main.py`:
- Initialize FastAPI app with title and version
- Configure CORS middleware to allow requests from the frontend origin
- Include router placeholders for `/api/v1/patients` and `/api/v1/analyze`
- Add a `/health` GET endpoint returning `{"status": "ok"}`

#### 1.6 — Verify Backend Starts
```
cd backend

# Create virtual environment (use 'py' launcher on Windows with Python 3.13)
py -m venv .venv
pip install -r requirements.txt   # installs into .venv automatically

copy .env.example .env   # then edit .env with your DB credentials

# Run uvicorn via the venv Python directly (avoids sys.path issues on Windows)
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --app-dir .
```
- Visit `http://localhost:8000/health` — expect `{"status": "ok"}`
- Visit `http://localhost:8000/docs` — Swagger UI loads

### Exit Criteria
- `uvicorn` starts without errors
- `/health` returns 200
- PostgreSQL `patient` table exists with all expected columns
- Swagger UI is accessible at `/docs`

---

## Phase 2 — RBC Detection Service

**Goal:** Given a blood smear image file, the detection service returns an RBC count, confidence score, and an annotated image.

### Tasks

#### 2.1 — Install Computer Vision Dependencies
Add to `requirements.txt` and install:
```
opencv-python==4.9.0.80
ultralytics==8.2.0
numpy==1.26.4
```

#### 2.2 — Obtain YOLOv8 Weights
- Option A (pre-trained, fast start): Use `yolov8n.pt` (general COCO weights) as a baseline.
- Option B (recommended for accuracy): Fine-tune on the BCCD (Blood Cell Count and Detection) dataset:
  - Download BCCD dataset from Roboflow or GitHub
  - Run fine-tuning: `yolo train model=yolov8n.pt data=bccd.yaml epochs=50 imgsz=640`
  - Save best weights to `model/weights/rbc_yolov8n.pt`

#### 2.3 — Implement the RBC Counter Service
Create `backend/app/services/rbc_counter.py`:

```
Function: preprocess_image(image_path) -> np.ndarray
  - Load image with OpenCV
  - Convert to grayscale
  - Apply Gaussian blur (kernel 5x5)
  - Apply CLAHE (clipLimit=2.0, tileGridSize=8x8)
  - Return preprocessed image

Function: count_rbc(image_path, model_path) -> dict
  - Call preprocess_image
  - Load YOLOv8 model from model_path
  - Run inference on the image
  - Filter detections to RBC class only
  - Count detections
  - Calculate mean confidence score
  - Draw bounding boxes on original image
  - Save annotated image to storage/annotated/
  - Return { rbc_count, confidence_score, annotated_image_path }
```

#### 2.4 — Write Unit Tests for the Detection Service
Create `backend/tests/test_rbc_counter.py`:
- Test with a known sample image (include 2–3 test images in `tests/fixtures/`)
- Assert returned `rbc_count` is a positive integer
- Assert `confidence_score` is between 0.0 and 1.0
- Assert annotated image file is created on disk

#### 2.5 — Validate Detection Accuracy
- Run the counter on a set of labeled test images
- Compare predicted counts to ground-truth counts
- Target: ≥ 90% accuracy (within ±5 cells of ground truth per image)
- If accuracy is below target: fine-tune the model (Phase 2.2 Option B)

### Exit Criteria
- `count_rbc()` runs without error on a sample blood smear image
- Unit tests pass
- Accuracy validation shows ≥ 90% on test set
- Annotated image is saved to `storage/annotated/`

---

## Phase 3 — LLM Report Generation Service

**Goal:** Given a patient profile dict and RBC count result, the service returns a structured diagnostic report text by calling the local Ollama instance.

### Tasks

#### 3.1 — Verify Ollama is Running
- Ensure Ollama service is started: `ollama serve` (or it starts automatically)
- Confirm model is available: `curl http://localhost:11434/api/tags`

#### 3.2 — Implement the LLM Reporter Service
Create `backend/app/services/llm_reporter.py`:

```
Function: build_prompt(patient_profile, rbc_count, confidence_score) -> str
  - Embed patient data (name, age, gender, physician, collection date)
  - Include RBC count and confidence score
  - Include reference ranges:
      Male:   4.7–6.1 million cells/µL
      Female: 4.2–5.4 million cells/µL
      Child:  age-appropriate range
  - Instruct the LLM to produce:
      1. Summary of findings
      2. Comparison to reference range (normal / low / high)
      3. Clinical flags if applicable
      4. Disclaimer that this is not a clinical diagnosis

Function: generate_report(patient_profile, rbc_count, confidence_score) -> str
  - Build the prompt
  - POST to http://localhost:11434/api/generate with:
      model: llama3:8b
      prompt: <built prompt>
      stream: false
  - Extract and return the response text
  - Handle connection errors and timeout (raise meaningful exceptions)
```

#### 3.3 — Write Unit Tests for the Report Service
Create `backend/tests/test_llm_reporter.py`:
- Mock the `httpx` POST call to Ollama
- Test that the prompt contains patient name, count, and reference range values
- Test that the function returns a non-empty string response
- Test timeout and connection error handling

#### 3.4 — Manual Validation of Report Quality
- Run `generate_report()` with sample patient data and RBC counts (normal, low, high)
- Review generated reports for:
  - Correct clinical flag (anemia if low, polycythemia if high, normal otherwise)
  - Presence of disclaimer
  - Coherent and professional language
- Adjust prompt template if quality is insufficient

### Exit Criteria
- `generate_report()` returns a non-empty report string
- Unit tests pass (with mocked Ollama)
- Manual review confirms clinically appropriate report content for normal, low, and high RBC count scenarios
- Response time ≤ 30 seconds on host hardware

---

## Phase 4 — Backend API — Full Endpoints

**Goal:** All REST endpoints are implemented, connected to Phase 2 and Phase 3 services, and persisting data to PostgreSQL.

### Tasks

#### 4.1 — Implement the Storage Helper
Create `backend/app/services/storage.py`:
```
Function: save_uploaded_image(upload_file, patient_id) -> str
  - Validate file extension (JPEG, PNG, TIFF only)
  - Validate file size ≤ 20 MB
  - Save file to storage/originals/<patient_id>_<timestamp>.<ext>
  - Return the saved file path
```

#### 4.2 — Define Pydantic Schemas
Create `backend/app/schemas/patient.py`:
- `PatientProfileIn` — validates all input fields from the form
- `AnalysisResultOut` — response schema containing profile + count + report + image URLs
- `PatientRecordOut` — schema for history list items

#### 4.3 — Implement POST /api/v1/analyze
This is the main pipeline endpoint:
1. Receive `multipart/form-data` with patient profile fields + image file
2. Validate input with `PatientProfileIn` schema
3. Save image to filesystem via `storage.save_uploaded_image()`
4. Call `rbc_counter.count_rbc()` → count, confidence, annotated path
5. Call `llm_reporter.generate_report()` → report text
6. Save complete record to PostgreSQL via SQLAlchemy
7. Return `AnalysisResultOut` with all fields including image URLs

#### 4.4 — Implement GET /api/v1/patients
- Returns a paginated list of all patient records (summary fields only)
- Supports query parameters: `patient_id`, `date_from`, `date_to`

#### 4.5 — Implement GET /api/v1/patients/{record_id}
- Returns full details of a single analysis record by UUID

#### 4.6 — Implement GET /api/v1/images/{filename}
- Serves stored images (original and annotated) from the filesystem
- Validates filename to prevent path traversal (only alphanumeric, `-`, `_`, `.`)

#### 4.7 — Write API Integration Tests
Create `backend/tests/test_api.py` using FastAPI's `TestClient`:
- Test POST `/analyze` with valid form data and image → expect 200 and result fields
- Test POST `/analyze` with oversized image → expect 413
- Test POST `/analyze` with invalid file type → expect 422
- Test GET `/patients` → expect list response
- Test GET `/patients/{id}` with known UUID → expect full record
- Test GET `/patients/{id}` with unknown UUID → expect 404
- Test GET `/images/{filename}` with path traversal attempt → expect 400

### Exit Criteria
- All endpoints return correct HTTP status codes
- Integration tests pass
- POST `/analyze` produces a complete record in the database and files on disk
- Image serving endpoint rejects path traversal attempts

---

## Phase 5 — Frontend UI Implementation

**Goal:** The React app implements all user-facing features and communicates correctly with the backend API.

### Tasks

#### 5.1 — Scaffold the Vite + React Project
```
cd frontend
npm create vite@latest . -- --template react
npm install
npm install axios react-hook-form @tanstack/react-query react-router-dom
```
Configure `vite.config.js` to proxy `/api` to the backend during development.

#### 5.2 — Create the API Client
Create `frontend/src/api/client.js`:
- Axios instance with `baseURL` from `import.meta.env.VITE_API_BASE_URL`
- Intercepts and handles API errors uniformly

#### 5.3 — Implement the Patient Input Page
Create `frontend/src/pages/AnalyzePage.jsx`:
- Form fields matching the patient profile schema (Patient ID, Full Name, DOB, Gender, Physician, Collection Date/Time, Notes)
- File upload input — accept JPEG, PNG, TIFF; preview thumbnail before submit
- Client-side validation via React Hook Form (required fields, file type, file size ≤ 20 MB)
- On submit: POST to `/api/v1/analyze` as `multipart/form-data`
- Show loading state while the pipeline runs (spinner with status messages)
- On success: navigate to the result page

#### 5.4 — Implement the Result Page
Create `frontend/src/pages/ResultPage.jsx`:
- Display patient profile summary
- Show RBC count (large, prominent) and confidence score
- Side-by-side view: original image vs. annotated image
- Render LLM-generated report text in a formatted card
- "Save" confirmation banner (record already saved on backend)
- "New Analysis" and "View History" navigation buttons

#### 5.5 — Implement the Patient History Page
Create `frontend/src/pages/HistoryPage.jsx`:
- Paginated table of past records (columns: Patient ID, Name, Date, RBC Count)
- Search bar filtered by Patient ID or date range
- Row click navigates to the Result Page for that record

#### 5.6 — Implement Navigation and Routing
Create `frontend/src/App.jsx`:
- React Router v6 routes: `/` → AnalyzePage, `/result/:id` → ResultPage, `/history` → HistoryPage
- Top navigation bar with links to Analyze and History pages

#### 5.7 — Manual UI/UX Review
- Test form validation (missing fields, wrong file type, oversized image)
- Test the full happy path: fill form → upload image → view result → check history
- Test result retrieval from history
- Verify responsive layout at common screen sizes (1280px, 1024px, 768px)

### Exit Criteria
- Full happy path works end-to-end in the browser (dev server to host backend)
- Client-side validation correctly blocks invalid submissions
- History page shows records created in earlier testing
- No console errors during normal operation

---

## Phase 6 — Frontend Containerization

**Goal:** The React app runs correctly inside a Docker container and talks to the host backend.

### Tasks

#### 6.1 — Write the Multi-Stage Dockerfile
Create `frontend/Dockerfile`:
```dockerfile
# Stage 1: Build
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

# Stage 2: Serve
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

#### 6.2 — Write the Nginx Configuration
Create `frontend/nginx.conf`:
- Serve static files from `/usr/share/nginx/html`
- `try_files $uri $uri/ /index.html` for React Router client-side routing
- Set appropriate cache headers for static assets

#### 6.3 — Write docker-compose.yml
Create `docker-compose.yml` at the project root:
```yaml
services:
  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_BASE_URL: ${VITE_API_BASE_URL:-http://localhost:8000}
    ports:
      - "3000:80"   # host port 3000 avoids conflicts with services on port 80
    restart: unless-stopped
```
Create `.env` at the project root with `VITE_API_BASE_URL=http://<host-ip>:8000`

#### 6.4 — Build and Run the Container
```
docker compose build
docker compose up -d
```
- Verify container starts within 60 seconds: `docker compose ps`
- Open `http://localhost:3000` in browser — app loads correctly

#### 6.5 — Verify Container-to-Host API Communication
- From inside the container, the frontend must be able to reach the backend at the configured `VITE_API_BASE_URL`
- On Windows / macOS with Docker Desktop: use `host.docker.internal` as the host address
- On Linux: use the host's LAN IP or Docker bridge network IP
- Submit a test analysis from the containerized frontend to confirm the full pipeline works

### Exit Criteria
- `docker compose up` starts the container without errors
- Frontend is accessible at `http://localhost`
- Full happy path works from the containerized frontend to the host backend
- Container image size is ≤ 50 MB

---

## Phase 7 — Integration Testing & Validation

**Goal:** Verify that the complete system meets all non-functional requirements defined in the project specification.

### Tasks

#### 7.1 — End-to-End Test: Full Pipeline
Run the complete pipeline from the browser UI for each scenario:

| Scenario | Input | Expected Outcome |
|----------|-------|-----------------|
| Normal RBC count | Image with ~5M cells/µL count | Report flags "within normal range" |
| Low RBC count | Image with low cell density | Report flags possible anemia |
| High RBC count | Image with high cell density | Report flags possible polycythemia |
| Invalid file type | PDF or BMP file | 422 error, clear user message |
| Oversized image | File > 20 MB | 413 error, clear user message |
| Missing required field | Empty Patient ID | Form validation error shown |
| History retrieval | Click record in history | Full result page loads correctly |

#### 7.2 — Validate Non-Functional Requirements

| NFR | How to Validate | Target |
|-----|----------------|--------|
| RBC counting accuracy | Compare counts on 20 labeled test images | ≥ 90% |
| Report generation latency | Time the `/analyze` endpoint with stopwatch | ≤ 30 seconds |
| Image upload size limit | Attempt upload of 21 MB image | Rejected with 413 |
| Data persistence | Restart PostgreSQL; query records | Records remain |
- Frontend container startup | `docker compose up`; time to HTTP 200 on `localhost:3000` | ≤ 60 seconds |

#### 7.3 — Security Checks
- Confirm path traversal on `/api/v1/images/{filename}` is rejected (test with `../../etc/passwd`)
- Confirm oversized uploads are rejected before processing
- Confirm Pydantic validates all patient profile fields at the API boundary
- Confirm CORS is restricted to the frontend origin only

#### 7.4 — Fix Bugs Found During Testing
- Document each defect found
- Fix in the relevant phase's code
- Re-test the specific scenario after the fix

### Exit Criteria
- All 7 pipeline scenarios pass
- All 5 NFRs meet their targets
- All 4 security checks pass
- No critical bugs outstanding

---

## Dependency Between Phases

```
Phase 0 (Environment)
    └── Phase 1 (DB & Backend Skeleton)
            ├── Phase 2 (RBC Detection Service)
            │       └── Phase 4 (Full API Endpoints)
            │                   └── Phase 5 (Frontend UI)
            │                               └── Phase 6 (Containerization)
            │                                           └── Phase 7 (Integration Testing)
            └── Phase 3 (LLM Report Service)
                    └── Phase 4 (Full API Endpoints)
```

Phases 2 and 3 can be developed in parallel once Phase 1 is complete. Phase 4 requires both Phase 2 and Phase 3 to be complete.

---

## Reference: REST API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Server health check |
| POST | `/api/v1/analyze` | Submit patient profile + image; runs full pipeline |
| GET | `/api/v1/patients` | List all patient records (paginated, filterable) |
| GET | `/api/v1/patients/{record_id}` | Get full single record by UUID |
| GET | `/api/v1/images/{filename}` | Serve stored image file |

---

## Reference: Environment Variables

| Variable | Component | Default | Description |
|----------|-----------|---------|-------------|
| `DATABASE_URL` | Backend | — | PostgreSQL connection string |
| `OLLAMA_BASE_URL` | Backend | `http://localhost:11434` | Ollama API base URL |
| `OLLAMA_MODEL` | Backend | `llama3:8b` | Model name to use for generation |
| `STORAGE_PATH` | Backend | `../storage` | Root path for image file storage |
| `MAX_IMAGE_SIZE_MB` | Backend | `20` | Maximum accepted upload size |
| `VITE_API_BASE_URL` | Frontend | `http://localhost:8000` | Backend API base URL (build-time) |
