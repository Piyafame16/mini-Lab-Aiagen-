# Project Specification: Red Blood Cell (RBC) Counter

## Overview

A medical laboratory support system that automates red blood cell counting from blood smear images, generates LLM-powered diagnostic reports, and stores patient data for record-keeping.

---

## System Architecture

| Layer | Technology | Deployment |
|-------|------------|------------|
| Frontend | Web UI | Docker container |
| Backend | REST API server | Host (bare metal / VM) |
| RBC Counting | Computer vision / ML model | Host |
| LLM Report Generator | Local LLM (e.g., Ollama) | Host |
| Database | Relational / document DB | Host |

> Only the **frontend** runs inside a container. All other components run directly on the host.

---

## Features

### 1. Patient Profile & Image Input

- Input form captures patient profile:
  - Patient ID
  - Full name
  - Date of birth / age
  - Gender
  - Attending physician
  - Sample collection date and time
  - Notes / clinical remarks
- Blood cell image upload (JPEG / PNG / TIFF)
- Basic client-side and server-side validation of inputs and image format

### 2. Red Blood Cell Counting

- Accepts uploaded blood smear image
- Applies image preprocessing (grayscale conversion, noise reduction, contrast enhancement)
- Detects and segments individual RBCs using computer vision (e.g., OpenCV, a deep-learning segmentation model, or a classical watershed algorithm)
- Outputs:
  - Total RBC count
  - Annotated image with detected cells highlighted
  - Confidence / quality score of the analysis

### 3. LLM-Generated Report

- A locally running LLM (e.g., via Ollama with a model such as LLaMA 3 or Mistral) receives:
  - Patient profile data
  - RBC count result
  - Reference ranges (normal RBC count by age/gender)
- LLM generates a structured diagnostic narrative including:
  - Summary of findings
  - Comparison against normal reference ranges
  - Clinical observations / flags (e.g., possible anemia)
  - Recommendation for further review by a physician
- Report is rendered in the UI and saved as part of the patient record

### 4. Data Persistence

- All of the following are saved to the database per analysis session:
  - Patient profile
  - Original uploaded blood cell image (as binary / file reference)
  - Annotated result image
  - RBC count and confidence score
  - LLM-generated report text
  - Timestamp of analysis
- Supports retrieval of past patient records and reports

### 5. Containerized Frontend

- Frontend application is packaged as a Docker image
- Communicates with the backend via REST API
- Configurable API base URL via environment variable (e.g., `VITE_API_BASE_URL`)
- Docker Compose file provided for easy frontend deployment

---

## System Boundaries & Constraints

- The system is **not** a certified medical device; all outputs are intended as decision-support tools only.
- The LLM must run **locally** — no external API calls to cloud LLM providers.
- Only the **frontend** is containerized; backend, ML model, LLM, and database run on the host.
- Image analysis is performed server-side; the frontend only uploads and displays results.

---

## Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| RBC counting accuracy | ≥ 90% on standard blood smear images |
| Report generation latency | ≤ 30 seconds on local hardware |
| Image upload size limit | ≤ 20 MB per image |
| Data storage | Persistent across restarts |
| Frontend container startup | ≤ 60 seconds |

---

## Selected Technology Stack

> Full rationale for each selection is documented in [tech_stack.md](tech_stack.md).

| Component | Selected Technology | Alternatives Considered |
|-----------|---------------------|------------------------|
| Frontend | React + Vite | Vue.js |
| Backend API | FastAPI (Python) | Node.js / Express, Flask |
| RBC Detection | OpenCV + YOLOv8 | Classical watershed, SAM |
| Local LLM runtime | Ollama | llama.cpp, LM Studio |
| LLM model | LLaMA 3 8B | Mistral 7B, Gemma 2B |
| Database | PostgreSQL | SQLite, MongoDB |
| Container runtime | Docker + Docker Compose | — |

---

## Data Flow

```
User → [Frontend Container]
         ↓ patient profile + image (REST)
       [Backend API]
         ↓
       [RBC Counting Module] → annotated image + count
         ↓
       [LLM Report Generator] → diagnostic report text
         ↓
       [Database] ← stores all artifacts
         ↓ response (report + annotated image + count)
       [Frontend Container] → displays result to user
```

---

## Out of Scope

- White blood cell (WBC) or platelet counting
- DICOM image format support
- Multi-tenant or role-based access control
- Cloud deployment or cloud-based LLM inference
- Mobile application
