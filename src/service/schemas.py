"""Schema request/response của API."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class LokiQuery(BaseModel):
    logql: str
    start: str
    end: str
    start_epoch: int
    end_epoch: int


class AlertDetail(AlertSummary):
    """Đủ 16 trường K3 + 4 cột feedback, thêm playbook và đường dẫn sang Loki (H11)."""

    description: str
    evidence: dict[str, Any]
    dedup_key: str
    created_at: datetime
    operator_note: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    playbook: Optional[dict[str, Any]] = None
    loki_query: Optional[LokiQuery] = None


FEEDBACK_FIELDS = ("status", "operator_label", "operator_note")


class FeedbackRequest(BaseModel):
    """Kỹ sư ghi kết luận sau khi điều tra. Chỉ trường nào gửi lên mới được cập nhật.

    Gửi `null` cho operator_label/operator_note nghĩa là xóa giá trị cũ.
    `status` không được null vì cột NOT NULL.
    """

    model_config = ConfigDict(extra="forbid")

    status: Optional[Literal["OPEN", "ACK", "RESOLVED"]] = None
    operator_label: Optional[Literal["TRUE_POSITIVE", "FALSE_POSITIVE", "BENIGN"]] = None
    operator_note: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def _check_fields(self) -> "FeedbackRequest":
        if not self.model_fields_set & set(FEEDBACK_FIELDS):
            raise ValueError("Cần ít nhất một trường: status, operator_label, operator_note")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status không được null")
        return self

    def changes(self) -> dict[str, Any]:
        """Các cột cần UPDATE (chỉ trường đã gửi), theo thứ tự cố định."""
        return {name: getattr(self, name) for name in FEEDBACK_FIELDS if name in self.model_fields_set}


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
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    summary: Optional[dict[str, Any]] = None
    error: Optional[str] = None
