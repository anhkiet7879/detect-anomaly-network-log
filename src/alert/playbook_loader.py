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

_FRONTMATTER_RE = re.compile(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n(.*))?$", re.DOTALL)
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_HEADING2_RE = re.compile(r"^ {0,3}(## .+)$")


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


def _require_non_empty_str(meta: Mapping[str, Any], field: str, file_path: str) -> str:
    """Kiểm tra metadata bắt buộc phải là chuỗi (str) không rỗng, không chấp nhận None/bool/số/list/dict."""
    val = meta.get(field)
    if not isinstance(val, str):
        raise ValueError(
            f"Playbook '{file_path}' trường '{field}' phải là chuỗi (str), nhận được {type(val).__name__}"
        )
    cleaned = val.strip()
    if not cleaned:
        raise ValueError(f"Playbook '{file_path}' trường '{field}' không được rỗng")
    return cleaned


def _optional_str(meta: Mapping[str, Any], field: str, file_path: str, default: str = "") -> str:
    """Kiểm tra metadata tùy chọn: nếu có khai báo thì phải là chuỗi (str), không chấp nhận None/sai kiểu."""
    if field not in meta:
        return default
    val = meta[field]
    if not isinstance(val, str):
        raise ValueError(
            f"Playbook '{file_path}' trường '{field}' phải là chuỗi (str), nhận được {type(val).__name__}"
        )
    return val.strip()


def _require_str_list(
    raw_val: Any, field: str, file_path: str, *, uppercase: bool = False
) -> List[str]:
    """Kiểm tra trường danh sách chỉ chứa các chuỗi (str) khác rỗng."""
    if not isinstance(raw_val, list):
        raise ValueError(f"Playbook '{file_path}' trường '{field}' phải là list")
    items: List[str] = []
    for idx, item in enumerate(raw_val):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                f"Playbook '{file_path}' phần tử '{field}[{idx}]' phải là chuỗi khác rỗng"
            )
        cleaned = item.strip()
        items.append(cleaned.upper() if uppercase else cleaned)
    return items


def parse_playbook_markdown(raw_text: str, file_path: str = "") -> Playbook:
    """Tách YAML Frontmatter và Markdown body từ nội dung file Playbook."""
    match = _FRONTMATTER_RE.match(raw_text.lstrip("\ufeff"))
    if not match:
        raise ValueError(f"File Playbook '{file_path}' thiếu khối YAML Frontmatter (--- ... ---)")

    meta_raw = match.group(1)
    raw_body = match.group(2) or ""
    body = "" if not raw_body.strip() else re.sub(r"^(?:[ \t]*\r?\n)+", "", raw_body).rstrip()
    meta = yaml.safe_load(meta_raw)
    if not isinstance(meta, Mapping):
        raise ValueError(f"YAML Frontmatter không hợp lệ trong '{file_path}'")

    missing = [k for k in REQUIRED_FRONTMATTER_KEYS if k not in meta]
    if missing:
        raise ValueError(f"Playbook '{file_path}' thiếu metadata bắt buộc: {missing}")

    sources = _require_str_list(meta.get("sources", []), "sources", file_path)
    alert_types = _require_str_list(meta["alert_types"], "alert_types", file_path, uppercase=True)

    raw_sla = meta.get("sla_minutes")
    if not isinstance(raw_sla, Mapping):
        raise ValueError(f"Playbook '{file_path}' trường 'sla_minutes' phải là mapping")

    sla_minutes: Dict[str, int] = {}
    for k, v in raw_sla.items():
        if not isinstance(k, str) or not k.strip():
            raise ValueError(f"Playbook '{file_path}' khóa trong 'sla_minutes' phải là chuỗi khác rỗng")
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"Playbook '{file_path}' trường 'sla_minutes.{k}' phải là số nguyên")
        sla_minutes[k.strip().upper()] = int(v)

    return Playbook(
        playbook_id=_require_non_empty_str(meta, "playbook_id", file_path).upper(),
        title=_require_non_empty_str(meta, "title", file_path),
        version=_require_non_empty_str(meta, "version", file_path),
        status=_require_non_empty_str(meta, "status", file_path),
        owner=_optional_str(meta, "owner", file_path, default=""),
        sources=sources,
        alert_types=alert_types,
        default_severity=_require_non_empty_str(meta, "default_severity", file_path).upper(),
        sla_minutes=sla_minutes,
        markdown_body=body,
        file_path=file_path,
    )


def _extract_markdown_headings(body: str) -> List[str]:
    """Trích xuất các dòng heading Markdown cấp 2 ngoài code block (CommonMark ``` hoặc ~~~)."""
    headings: List[str] = []
    fence_char: Optional[str] = None
    fence_len: int = 0
    for line in body.splitlines():
        raw_line = line.rstrip("\r\n")
        m = _FENCE_RE.match(raw_line)
        if m:
            marker, rest = m.group(1), m.group(2)
            ch = marker[0]
            if fence_char is None:
                if not (ch == "`" and "`" in rest):
                    fence_char = ch
                    fence_len = len(marker)
                    continue
            elif ch == fence_char and len(marker) >= fence_len and not rest.strip(" \t"):
                fence_char = None
                fence_len = 0
                continue
        if fence_char is None:
            hm = _HEADING2_RE.match(raw_line)
            if hm:
                headings.append(hm.group(1).strip())
    return headings


def validate_playbook(pb: Playbook) -> Tuple[bool, List[str]]:
    """Kiểm định một Playbook có đủ 8 đề mục chuẩn K9 và metadata hợp lệ hay không."""
    errors: List[str] = []
    if not isinstance(pb.playbook_id, str) or not re.match(r"^PB-\d{3}$", pb.playbook_id):
        errors.append(f"playbook_id '{pb.playbook_id}' phải có dạng PB-XXX (VD: PB-001)")
    if not isinstance(pb.title, str) or not pb.title.strip():
        errors.append("title không được rỗng")
    if not isinstance(pb.version, str) or not pb.version.strip():
        errors.append("version không được rỗng")
    if not isinstance(pb.status, str) or pb.status.upper() not in {"ACTIVE", "DRAFT", "DEPRECATED"}:
        errors.append(f"status '{pb.status}' không hợp lệ (ACTIVE/DRAFT/DEPRECATED)")
    if not isinstance(pb.default_severity, str) or pb.default_severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
        errors.append(f"default_severity '{pb.default_severity}' không hợp lệ")
    if not isinstance(pb.alert_types, list) or not pb.alert_types or any(
        not isinstance(t, str) or not t.strip() for t in pb.alert_types
    ):
        errors.append("alert_types không được rỗng và chỉ chứa chuỗi hợp lệ")
    for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        val = pb.sla_minutes.get(lvl) if isinstance(pb.sla_minutes, Mapping) else None
        if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
            errors.append(f"sla_minutes thiếu hoặc không hợp lệ cho mức '{lvl}'")
    if not isinstance(pb.markdown_body, str) or not pb.markdown_body.strip():
        errors.append("markdown_body không được rỗng")
    headings = _extract_markdown_headings(pb.markdown_body if isinstance(pb.markdown_body, str) else "")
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

    def get_by_id(self, playbook_id: Any) -> Optional[Playbook]:
        if not isinstance(playbook_id, str) or not playbook_id.strip():
            return None
        return self._by_id.get(playbook_id.strip().upper())

    def get_by_alert_type(self, alert_type: Any) -> Optional[Playbook]:
        if not isinstance(alert_type, str) or not alert_type.strip():
            return None
        pb_id = ALERT_TYPE_TO_PLAYBOOK.get(alert_type.strip().upper())
        if not pb_id:
            return None
        return self.get_by_id(pb_id)
