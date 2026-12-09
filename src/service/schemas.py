"""Schema request/response của API."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class AlertSummary(BaseModel):
    alert_id: str
    ts_epoch: int
    ts_utc: str
    source: str
    detector: str
    alert_type: str
    severity: str
    severity_score: int
    score: float
    threshold: float
    title: str
    playbook_id: Optional[str] = None
    status: str
    operator_label: Optional[str] = None


class AlertListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[AlertSummary]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    postgres: bool
    loki: bool
    version: str


class IngestAccepted(BaseModel):
    job_id: str
    status: Literal["QUEUED"]
    file_name: str
    bytes: int
    sample_lines: int
    sample_bad_lines: int
    message: str


class IngestJob(BaseModel):
    job_id: str
    status: Literal["QUEUED", "RUNNING", "DONE", "FAILED"]
    source: str
    file_name: str
    bytes: int
    push_to_loki: bool
    created_at: datetime
    message: str
