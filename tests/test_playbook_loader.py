"""
test_playbook_loader.py — Unit & regression tests cho PlaybookLoader (Task K9).
Kiểm tra:
  - Parse & validate Playbook chuẩn 8 đề mục.
  - Chặn YAML null (None) biến thành chuỗi "None" cho title, version và các metadata khác.
  - Chặn metadata sai kiểu (bool, int, float, list, dict) và phần tử rỗng/null trong sources, alert_types, sla_minutes.
  - Bỏ qua heading nằm trong code fence (``` hoặc ~~~).
  - PlaybookLoader: nạp hợp lệ, bỏ qua template.md/README.md, báo lỗi trùng ID, atomic reload, tra cứu OOV an toàn.
"""

from pathlib import Path
from typing import Any, Dict

import pytest
import yaml

from src.alert.playbook_loader import (
    Playbook,
    PlaybookLoader,
    parse_playbook_markdown,
    validate_playbook,
)

VALID_BODY = """# [PB-001] Xử lý log FATAL

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
Chi tiết trigger.

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Chi tiết triage.

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
```logql
{source="bgl", severity="FATAL"}
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
Chi tiết root cause.

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
Chi tiết mitigation.

## 6. Đường leo thang sự cố (Escalation Path)
Chi tiết escalation.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Chi tiết feedback.

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
Chi tiết changelog.
"""


def _build_raw_playbook(meta_overrides: Dict[str, Any] | None = None, body: str = VALID_BODY) -> str:
    meta: Dict[str, Any] = {
        "playbook_id": "PB-001",
        "title": "Xử lý log FATAL & ERROR Spike",
        "version": "1.0.0",
        "status": "ACTIVE",
        "owner": "NOC / AIOps Team N3.10",
        "sources": ["bgl"],
        "alert_types": ["RULE_FATAL_LOG", "RULE_ERROR_SPIKE"],
        "default_severity": "MEDIUM",
        "sla_minutes": {
            "CRITICAL": 5,
            "HIGH": 15,
            "MEDIUM": 60,
            "LOW": 240,
        },
    }
    if meta_overrides:
        meta.update(meta_overrides)
    frontmatter = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{frontmatter}\n---\n\n{body}"


def test_parse_and_validate_valid_playbook():
    raw = _build_raw_playbook()
    pb = parse_playbook_markdown(raw, file_path="PB-001_fatal.md")
    ok, errors = validate_playbook(pb)

    assert ok is True
    assert errors == []
    assert pb.playbook_id == "PB-001"
    assert pb.title == "Xử lý log FATAL & ERROR Spike"
    assert pb.version == "1.0.0"
    assert pb.alert_types == ["RULE_FATAL_LOG", "RULE_ERROR_SPIKE"]
    payload = pb.to_dict()
    assert payload["markdown_body"].startswith("# [PB-001]")
    assert payload["sla_minutes"]["CRITICAL"] == 5


@pytest.mark.parametrize(
    "field",
    ["playbook_id", "title", "version", "status", "owner", "default_severity"],
)
def test_parse_rejects_yaml_null_metadata(field: str):
    """Regression: YAML null (None) không được biến thành chuỗi 'None'."""
    raw = _build_raw_playbook({field: None})
    with pytest.raises(ValueError, match=field):
        parse_playbook_markdown(raw, file_path="invalid_null.md")


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("title", ""),
        ("title", "   "),
        ("title", 123),
        ("title", True),
        ("title", ["a", "b"]),
        ("version", ""),
        ("version", 1.0),
        ("version", False),
        ("version", {"major": 1}),
        ("status", 200),
        ("default_severity", ["HIGH"]),
        ("owner", 999),
        ("sources", "bgl"),
        ("sources", ["bgl", None]),
        ("sources", ["bgl", ""]),
        ("alert_types", "RULE_FATAL_LOG"),
        ("alert_types", ["RULE_FATAL_LOG", None]),
        ("alert_types", ["RULE_FATAL_LOG", 123]),
        ("sla_minutes", ["CRITICAL"]),
        ("sla_minutes", {"CRITICAL": True, "HIGH": 15, "MEDIUM": 60, "LOW": 240}),
        ("sla_minutes", {None: 5, "HIGH": 15, "MEDIUM": 60, "LOW": 240}),
    ],
)
def test_parse_rejects_wrong_types_and_empty_values(field: str, bad_value: Any):
    """Regression: Chặn metadata sai kiểu hoặc rỗng trước khi ép chuỗi."""
    raw = _build_raw_playbook({field: bad_value})
    with pytest.raises(ValueError):
        parse_playbook_markdown(raw, file_path="invalid_type.md")


def test_parse_allows_missing_optional_owner():
    raw = _build_raw_playbook()
    # Loại bỏ dòng owner khỏi frontmatter
    lines = [line for line in raw.splitlines() if not line.startswith("owner:")]
    pb = parse_playbook_markdown("\n".join(lines), file_path="no_owner.md")
    assert pb.owner == ""


def test_validate_playbook_rejects_empty_version_and_fenced_headings():
    fenced_body = VALID_BODY.replace(
        "## 8. Tài liệu tham chiếu & Lịch sử thay đổi",
        "~~~\n## 8. Heading giả nằm trong code fence\n~~~",
    )
    pb = Playbook(
        playbook_id="PB-001",
        title="Valid Title",
        version="   ",
        status="ACTIVE",
        owner="",
        sources=["bgl"],
        alert_types=["RULE_FATAL_LOG"],
        default_severity="MEDIUM",
        sla_minutes={"CRITICAL": 5, "HIGH": 15, "MEDIUM": 60, "LOW": 240},
        markdown_body=fenced_body,
        file_path="direct.md",
    )
    ok, errors = validate_playbook(pb)
    assert ok is False
    assert any("version" in e for e in errors)
    assert any("## 8." in e for e in errors)


def test_loader_loads_valid_files_ignores_non_pb_and_handles_oov(tmp_path: Path):
    (tmp_path / "PB-001_fatal.md").write_text(_build_raw_playbook(), encoding="utf-8")
    (tmp_path / "README.md").write_text("# Ignore me", encoding="utf-8")
    (tmp_path / "template.md").write_text("not a pb file", encoding="utf-8")

    loader = PlaybookLoader(str(tmp_path))
    assert [pb.playbook_id for pb in loader.list_playbooks()] == ["PB-001"]
    assert loader.get_by_id("pb-001") is not None
    assert loader.get_by_alert_type("RULE_FATAL_LOG") is not None
    # Tra cứu OOV / None không crash
    assert loader.get_by_id("PB-999") is None
    assert loader.get_by_id(None) is None
    assert loader.get_by_alert_type("UNKNOWN_ALERT") is None
    assert loader.get_by_alert_type(None) is None


@pytest.mark.parametrize("bad_key", [None, 123, True, [], {}])
def test_loader_lookup_handles_non_string_safely(tmp_path: Path, bad_key: Any):
    (tmp_path / "PB-001_fatal.md").write_text(_build_raw_playbook(), encoding="utf-8")
    loader = PlaybookLoader(str(tmp_path))
    assert loader.get_by_id(bad_key) is None
    assert loader.get_by_alert_type(bad_key) is None


def test_loader_reload_is_atomic_and_rejects_duplicate_ids(tmp_path: Path):
    pb1 = tmp_path / "PB-001_a.md"
    pb1.write_text(_build_raw_playbook(), encoding="utf-8")
    loader = PlaybookLoader(str(tmp_path))
    assert loader.get_by_id("PB-001") is not None

    # Thêm file trùng playbook_id -> reload phải lỗi nhưng giữ nguyên trạng thái cũ
    pb2 = tmp_path / "PB-001_dup.md"
    pb2.write_text(_build_raw_playbook(), encoding="utf-8")
    with pytest.raises(ValueError, match="Trùng playbook_id"):
        loader.reload()
    assert [pb.playbook_id for pb in loader.list_playbooks()] == ["PB-001"]


@pytest.mark.parametrize(
    ("opener", "candidate", "closer"),
    [
        ("````markdown", "```", "````"),
        ("````markdown", "~~~~", "````"),
        ("````markdown", "````text", "````"),
        ("````markdown", "    ````", "````"),
        ("~~~markdown", "~~~\u00a0", "~~~"),
    ],
)
def test_validate_playbook_commonmark_fence_length_and_indentation(
    opener: str, candidate: str, closer: str
):
    """Mỗi ứng viên đóng fence sai chuẩn CommonMark không được đóng block code sớm."""
    fake_headings = "\n".join(f"## {i}. Đề mục giả trong fence" for i in range(1, 8))
    body = "\n".join([
        opener,
        candidate,
        fake_headings,
        closer,
        "## 8. Tài liệu tham chiếu",
    ])
    pb = parse_playbook_markdown(_build_raw_playbook(body=body), file_path="fence_cm.md")
    ok, errors = validate_playbook(pb)
    assert ok is False
    for i in range(1, 8):
        assert any(f"## {i}." in err for err in errors)
    assert not any("## 8." in err for err in errors)


def test_parse_preserves_first_line_indentation_for_heading_validation():
    """Dòng code thụt 4 dấu cách ngay sau frontmatter không được strip mất thụt lề."""
    valid_rest = "\n".join(f"## {i}. Mục {i}" for i in range(2, 9))
    body = f"\n    ## 1. Indented code\n{valid_rest}"
    pb = parse_playbook_markdown(_build_raw_playbook(body=body), file_path="indented_first.md")
    assert pb.markdown_body.startswith("    ## 1.")
    ok, errors = validate_playbook(pb)
    assert ok is False
    assert any("## 1." in err for err in errors)
    for i in range(2, 9):
        assert not any(f"## {i}." in err for err in errors)


@pytest.mark.parametrize("eol", ["\n", "\r\n"])
@pytest.mark.parametrize("ending", ["", "trailing_eol", "whitespace"])
def test_parse_frontmatter_with_empty_body_reports_empty_markdown_body(eol: str, ending: str):
    """Frontmatter hợp lệ nhưng body rỗng phải parse được và báo lỗi markdown_body rỗng."""
    front_only = _build_raw_playbook(body="").rstrip()
    if eol == "\r\n":
        front_only = front_only.replace("\n", "\r\n")
    if ending == "trailing_eol":
        raw_input = front_only + eol
    elif ending == "whitespace":
        raw_input = front_only + eol + "   "
    else:
        raw_input = front_only

    pb = parse_playbook_markdown(raw_input, file_path="empty_body.md")
    assert pb.markdown_body == ""
    ok, errors = validate_playbook(pb)
    assert ok is False
    assert any("markdown_body không được rỗng" in err for err in errors)
    for i in range(1, 9):
        assert any(f"## {i}." in err for err in errors)
