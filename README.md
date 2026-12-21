# Log Validation API · Telemetry Quality Gateway

![Telemetry validation overview](docs/assets/overview.svg)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688?logo=fastapi) ![Pydantic](https://img.shields.io/badge/Pydantic-2-E92063) ![Docker](https://img.shields.io/badge/Docker-container-2496ED?logo=docker) ![Tests](https://img.shields.io/badge/Local%20tests-9%20passed-059669)

**A stateless validation boundary for synthetic telemetry before downstream processing.**

This application turns an original single-event endpoint into a usable quality-control workbench: paste a JSON array, validate it, inspect accepted and rejected records, and download a structured report. OpenAPI documentation enables integration from other services.

<table><tr><td><b>Single event</b><p>Typed schema and HTTP 422 for invalid input.</p></td><td><b>Batch validation</b><p>Up to 500 records, partial success and per-record error details.</p></td><td><b>Web console</b><p>Editable synthetic samples, acceptance rate and report export.</p></td></tr></table>

## Architecture

```mermaid
flowchart TB
  U["Browser console / API client"] --> L["1 MiB body limit"]
  L --> A["FastAPI"]
  A --> V["Pydantic schema"]
  V --> Q{"Valid event?"}
  Q -->|Yes| G["Accepted + severity counts"]
  Q -->|No| R["Field errors + rejected index"]
  G --> O["JSON report"]
  R --> O
  classDef good fill:#104339,stroke:#34d399,color:#fff;
  classDef bad fill:#5a2332,stroke:#fb7185,color:#fff;
  class G good;
  class R bad;
```

## Run the workbench

```bash
git clone https://github.com/Dieg0GM/Log-Validation-API.git
cd Log-Validation-API
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the console](http://127.0.0.1:8000/) or [Swagger UI](http://127.0.0.1:8000/docs). The sample contains two valid events and one invalid event.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Interactive console |
| GET | /health | Liveness |
| POST | /validate | Validate one event |
| POST | /validate/batch | Validate batch and aggregate outcomes |
| GET | /docs | Interactive OpenAPI specification |

```bash
curl -X POST http://127.0.0.1:8000/validate/batch \
  -H 'Content-Type: application/json' \
  -d '{"events":[{"device_id":"sim-01","timestamp":"2026-01-01T12:00:00Z","severity":"INFO","message":"startup"},{}]}'
```

Expected summary: one accepted and one rejected, with index-specific errors. The batch returns HTTP 200 for mixed valid/invalid records; malformed requests receive 422 and oversized bodies 413.

| Validation rule | Constraint |
|---|---|
| Device identifier | Nonblank, max 64 characters |
| Timestamp | Datetime with explicit timezone |
| Severity | DEBUG, INFO, WARN or ERROR |
| Message | Nonblank, max 2,000 characters |
| Unknown fields | Rejected |
| Payload | Max 500 records, max 1 MiB request |

## Verification and deployment

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m unittest discover -s tests -v
docker build -t log-validation-api .
docker run --rm -p 127.0.0.1:8000:8000 log-validation-api
```

9 automated local tests passed using FastAPI TestClient (Python 3.12). These cover valid/invalid events, timezone validation, batch outcomes, bounds and dashboard availability. Existing CI and Docker configuration are retained; Docker build and public deployment are not verified.

The API performs no persistent storage, authentication, or rate limiting. Use locally with synthetic data. A shared deployment should add authentication, TLS, request rate controls, log redaction and monitoring.

References: [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/), [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/).

Personal engineering portfolio — [Diego García](https://github.com/Dieg0GM). AI-assisted implementation; no proprietary telemetry or schemas.
