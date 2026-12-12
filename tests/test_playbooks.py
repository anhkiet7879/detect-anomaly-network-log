"""
test_playbooks.py — Kiểm thử đơn vị cho [K9] PlaybookLoader & [K10] 4 Playbooks chuẩn (PB-001..PB-004).
Chạy: python -m pytest tests/test_playbooks.py -v
"""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.alert.alert_factory import ALERT_TYPE_TO_PLAYBOOK, AlertFactory  # noqa: E402
from src.alert.playbook_loader import (  # noqa: E402
    PlaybookLoader,
    parse_playbook_markdown,
    validate_playbook,
)


@pytest.fixture
def loader():
    return PlaybookLoader()


def test_all_four_required_playbooks_loaded(loader):
    pbs = loader.list_playbooks()
    ids = [pb.playbook_id for pb in pbs]
    assert ids == ["PB-001", "PB-002", "PB-003", "PB-004"]


def test_all_playbooks_pass_k9_schema_validation(loader):
    for pb in loader.list_playbooks():
        ok, errors = validate_playbook(pb)
        assert ok, f"{pb.playbook_id} không đạt chuẩn K9: {errors}"
        assert pb.status == "ACTIVE"
        assert "logql" in pb.markdown_body.lower()
        assert "sql" in pb.markdown_body.lower()
        payload = pb.to_dict()
        assert payload["playbook_id"] == pb.playbook_id
        assert len(payload["markdown_body"]) > 200


def test_every_alert_type_resolves_to_existing_playbook(loader):
    """Đảm bảo 100% mã alert_type trong AlertFactory (K5) đều trỏ tới Playbook tồn tại (K10)."""
    for alert_type, expected_pb_id in ALERT_TYPE_TO_PLAYBOOK.items():
        pb = loader.get_by_alert_type(alert_type)
        assert pb is not None, f"Không tìm thấy Playbook cho alert_type={alert_type}"
        assert pb.playbook_id == expected_pb_id
        assert alert_type in pb.alert_types


def test_end_to_end_alert_factory_to_playbook_lookup(loader):
    alert = AlertFactory().create_alert(
        ts_epoch=1118765100,
        source="bgl",
        detector="Isolation_Forest",
        alert_type="IF_MULTIVARIATE",
        score=0.892,
        threshold=0.634,
        features={"f_n_logs": 16422, "f_sev_FATAL": 16384},
    )
    pb = loader.get_by_id(alert.playbook_id)
    assert pb is not None
    assert pb.playbook_id == "PB-004"
    assert pb.sla_minutes["CRITICAL"] == 5


def test_parse_invalid_frontmatter_raises():
    with pytest.raises(ValueError):
        parse_playbook_markdown("# Missing frontmatter", file_path="broken.md")


def test_parse_invalid_metadata_types_raises():
    bad_yaml = """---
playbook_id: PB-999
title: Bad Types
version: "1.0"
status: ACTIVE
alert_types: RULE_FATAL_LOG
default_severity: HIGH
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 30
  LOW: 60
---
## 1. A
"""
    with pytest.raises(ValueError, match="alert_types"):
        parse_playbook_markdown(bad_yaml, file_path="bad_types.md")


def test_reload_atomic_keeps_previous_cache_on_duplicate_id(tmp_path):
    valid_md = """---
playbook_id: PB-901
title: Valid
version: "1.0"
status: ACTIVE
alert_types: ["RULE_FATAL_LOG"]
default_severity: HIGH
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 30
  LOW: 60
---
## 1. S1
## 2. S2
## 3. S3
## 4. S4
## 5. S5
## 6. S6
## 7. S7
## 8. S8
"""
    (tmp_path / "PB-901_a.md").write_text(valid_md, encoding="utf-8")
    pb_loader = PlaybookLoader(str(tmp_path))
    assert [pb.playbook_id for pb in pb_loader.list_playbooks()] == ["PB-901"]

    (tmp_path / "PB-901_b.md").write_text(valid_md, encoding="utf-8")
    with pytest.raises(ValueError, match="Trùng playbook_id"):
        pb_loader.reload()
    assert [pb.playbook_id for pb in pb_loader.list_playbooks()] == ["PB-901"]


def test_validate_playbook_ignores_headings_inside_tilde_code_fence():
    md_with_fake_headings = """---
playbook_id: PB-902
title: Fake Headings
version: "1.0"
status: ACTIVE
alert_types: ["RULE_FATAL_LOG"]
default_severity: HIGH
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 30
  LOW: 60
---
## 1. Real Heading
~~~markdown
## 2. Fake
## 3. Fake
## 4. Fake
## 5. Fake
## 6. Fake
## 7. Fake
## 8. Fake
~~~
"""
    pb = parse_playbook_markdown(md_with_fake_headings, file_path="fake.md")
    ok, errors = validate_playbook(pb)
    assert not ok
    assert any("## 2." in err for err in errors)
