"""Validate synthetic telemetry with bounded batches and structured results."""
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

app = FastAPI(title="Telemetry Validation API", version="1.0.0")
MAX_BODY = 1_048_576

class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    device_id: str = Field(min_length=1, max_length=64)
    timestamp: datetime
    severity: Literal["DEBUG", "INFO", "WARN", "ERROR"]
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("timestamp")
    @classmethod
    def timezone_required(cls, value: datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include timezone")
        return value

class Batch(BaseModel):
    events: list[Any] = Field(min_length=1, max_length=500)

class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY:
                return await JSONResponse({"detail": "Request exceeds 1 MiB"}, status_code=413)(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        delivered = False
        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}
        return await self.app(scope, replay, send)

app.add_middleware(BodyLimit)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard():
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/validate")
def validate_event(event: Event) -> dict[str, str | bool]:
    return {"valid": True, "device_id": event.device_id, "severity": event.severity}

@app.post("/validate/batch")
def validate_batch(batch: Batch):
    results, counts = [], {"DEBUG":0,"INFO":0,"WARN":0,"ERROR":0}
    for i, raw in enumerate(batch.events):
        try:
            event = Event.model_validate(raw)
            counts[event.severity] += 1
            results.append({"index": i, "valid": True, "device_id": event.device_id, "severity": event.severity})
        except ValidationError as e:
            errors = [{"field":".".join(map(str,item["loc"])) or "$", "code":item["type"], "message":item["msg"]} for item in e.errors(include_input=False, include_url=False, include_context=False)]
            results.append({"index":i, "valid":False, "errors":errors})
    accepted = sum(counts.values())
    return {"total":len(results),"accepted":accepted,"rejected":len(results)-accepted,"severity":counts,"results":results}
