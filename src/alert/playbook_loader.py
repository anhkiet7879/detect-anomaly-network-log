"""
playbook_loader.py — [K9] Bộ nạp & kiểm định Playbook điều tra sự cố từ docs/playbooks/.
Đề tài N3.10: Phát hiện bất thường trong log và dữ liệu vận hành mạng

Phục vụ:
  - FastAPI Backend (`GET /alerts/{id}` — Huy H11): trả kèm nội dung Playbook theo `playbook_id`.
  - Grafana Dashboard 2 (Phước P7): hiển thị hướng dẫn điều tra chuẩn hóa.
  - Testing (Khang T4/T5): kiểm tra tính toàn vẹn ánh xạ `ALERT_TYPE_TO_PLAYBOOK`.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Tuple

import yaml

from src.alert.alert_factory import ALERT_TYPE_TO_PLAYBOOK

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_CURRENT_DIR, "..", ".."))
DEFAULT_PLAYBOOKS_DIR = os.path.join(_PROJECT_ROOT, "docs", "playbooks")

REQUIRED_FRONTMATTER_KEYS: Tuple[str, ...] = (
    "playbook_id",
    "title",
    "version",
    "status",
    "alert_types",
    "default_severity",
    "sla_minutes",
)

REQUIRED_SECTIONS: Tuple[str, ...] = (
    "## 1.",
    "## 2.",
    "## 3.",
    "## 4.",
    "## 5.",
    "## 6.",
    "## 7.",
    "## 8.",
)

_FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n(.*)$", re.DOTALL)


@dataclass
class Playbook:
    """Đại diện một Playbook đã parse từ Markdown + YAML Frontmatter."""

    playbook_id: str
    title: str
    version: str
    status: str
    owner: str
    sources: List[str]
    alert_types: List[str]
    default_severity: str
    sla_minutes: Dict[str, int]
    markdown_body: str
    file_path: str

    def to_dict(self) -> Dict[str, Any]:
        """Xuất JSON-serializable cho FastAPI GET /alerts/{id}."""
        return {
            "playbook_id": self.playbook_id,
            "title": self.title,
            "version": self.version,
            "status": self.status,
            "owner": self.owner,
            "sources": list(self.sources),
            "alert_types": list(self.alert_types),
            "default_severity": self.default_severity,
            "sla_minutes": dict(self.sla_minutes),
            "markdown_body": self.markdown_body,
            "file_path": self.file_path,
        }


def parse_playbook_markdown(raw_text: str, file_path: str = "") -> Playbook:
    """Tách YAML Frontmatter và Markdown body từ nội dung file Playbook."""
    match = _FRONTMATTER_RE.match(raw_text.lstrip("\ufeff"))
    if not match:
        raise ValueError(f"File Playbook '{file_path}' thiếu khối YAML Frontmatter (--- ... ---)")

    meta_raw, body = match.group(1), match.group(2).strip()
    meta = yaml.safe_load(meta_raw)
    if not isinstance(meta, Mapping):
        raise ValueError(f"YAML Frontmatter không hợp lệ trong '{file_path}'")

    missing = [k for k in REQUIRED_FRONTMATTER_KEYS if k not in meta]
    if missing:
        raise ValueError(f"Playbook '{file_path}' thiếu metadata bắt buộc: {missing}")

    raw_sources = meta.get("sources", [])
    if not isinstance(raw_sources, list):
        raise ValueError(f"Playbook '{file_path}' trường 'sources' phải là list")
    raw_alert_types = meta.get("alert_types", [])
    if not isinstance(raw_alert_types, list):
        raise ValueError(f"Playbook '{file_path}' trường 'alert_types' phải là list")
    raw_sla = meta.get("sla_minutes")
    if not isinstance(raw_sla, Mapping):
        raise ValueError(f"Playbook '{file_path}' trường 'sla_minutes' phải là mapping")

    sla_minutes: Dict[str, int] = {}
    for k, v in raw_sla.items():
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"Playbook '{file_path}' trường 'sla_minutes.{k}' phải là số nguyên")
        sla_minutes[str(k).upper()] = int(v)

    return Playbook(
        playbook_id=str(meta["playbook_id"]).strip(),
        title=str(meta["title"]).strip(),
        version=str(meta["version"]).strip(),
        status=str(meta["status"]).strip(),
        owner=str(meta.get("owner", "")).strip(),
        sources=[str(s) for s in raw_sources],
        alert_types=[str(t).strip().upper() for t in raw_alert_types],
        default_severity=str(meta["default_severity"]).strip().upper(),
        sla_minutes=sla_minutes,
        markdown_body=body,
        file_path=file_path,
    )


def _extract_markdown_headings(body: str) -> List[str]:
    """Trích xuất các dòng heading Markdown cấp 2 ngoài code block (``` hoặc ~~~)."""
    headings: List[str] = []
    fence_char: Optional[str] = None
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            ch = stripped[0]
            if fence_char is None:
                fence_char = ch
            elif fence_char == ch:
                fence_char = None
            continue
        if fence_char is None and stripped.startswith("## "):
            headings.append(stripped)
    return headings


def validate_playbook(pb: Playbook) -> Tuple[bool, List[str]]:
    """Kiểm định một Playbook có đủ 8 đề mục chuẩn K9 và metadata hợp lệ hay không."""
    errors: List[str] = []
    if not re.match(r"^PB-\d{3}$", pb.playbook_id):
        errors.append(f"playbook_id '{pb.playbook_id}' phải có dạng PB-XXX (VD: PB-001)")
    if not pb.title:
        errors.append("title không được rỗng")
    if pb.status.upper() not in {"ACTIVE", "DRAFT", "DEPRECATED"}:
        errors.append(f"status '{pb.status}' không hợp lệ (ACTIVE/DRAFT/DEPRECATED)")
    if pb.default_severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
        errors.append(f"default_severity '{pb.default_severity}' không hợp lệ")
    if not pb.alert_types:
        errors.append("alert_types không được rỗng")
    for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        if lvl not in pb.sla_minutes or pb.sla_minutes[lvl] <= 0:
            errors.append(f"sla_minutes thiếu hoặc không hợp lệ cho mức '{lvl}'")
    headings = _extract_markdown_headings(pb.markdown_body)
    for prefix in REQUIRED_SECTIONS:
        if not any(h.startswith(prefix) for h in headings):
            errors.append(f"Thiếu đề mục bắt buộc '{prefix}' trong nội dung Playbook")
    return len(errors) == 0, errors


class PlaybookLoader:
    """Bộ nạp tự động tất cả Playbook `PB-*.md` từ thư mục cấu hình."""

    def __init__(self, playbooks_dir: str = DEFAULT_PLAYBOOKS_DIR):
        self.playbooks_dir = playbooks_dir
        self._by_id: Dict[str, Playbook] = {}
        self.reload()

    def reload(self) -> None:
        if not os.path.isdir(self.playbooks_dir):
            self._by_id = {}
            return
        new_by_id: Dict[str, Playbook] = {}
        for fname in sorted(os.listdir(self.playbooks_dir)):
            if not (fname.startswith("PB-") and fname.endswith(".md")):
                continue
            full_path = os.path.join(self.playbooks_dir, fname)
            with open(full_path, "r", encoding="utf-8") as f:
                pb = parse_playbook_markdown(f.read(), file_path=full_path)
            ok, errors = validate_playbook(pb)
            if not ok:
                raise ValueError(f"Playbook '{full_path}' không hợp lệ: {errors}")
            if pb.playbook_id in new_by_id:
                raise ValueError(f"Trùng playbook_id '{pb.playbook_id}' tại '{full_path}'")
            new_by_id[pb.playbook_id] = pb
        self._by_id = new_by_id

    def list_playbooks(self) -> List[Playbook]:
        return [self._by_id[k] for k in sorted(self._by_id.keys())]

    def get_by_id(self, playbook_id: str) -> Optional[Playbook]:
        return self._by_id.get(str(playbook_id).strip().upper())

    def get_by_alert_type(self, alert_type: str) -> Optional[Playbook]:
        pb_id = ALERT_TYPE_TO_PLAYBOOK.get(str(alert_type).strip().upper())
        if not pb_id:
            return None
        return self.get_by_id(pb_id)
