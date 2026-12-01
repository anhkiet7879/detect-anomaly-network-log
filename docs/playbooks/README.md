# QUY CHUẨN HỆ THỐNG PLAYBOOK ĐIỀU TRA SỰ CỐ (PLAYBOOK SCHEMA)
**Mã Task:** K9 (P0) — Leader & Architect  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng  
**Thư mục Playbook:** `docs/playbooks/` | **Loader tích hợp API/Grafana:** `src/alert/playbook_loader.py`  
**Phiên bản:** v1.0 (28/11/2026)  

---

## 1. Mục tiêu thiết kế

Mỗi file Playbook trong thư mục `docs/playbooks/` phải đồng thời đáp ứng 2 đối tượng:
1. **Kỹ sư vận hành NOC/SOC (Con người):** Đọc nhanh trong < 30 giây, có sẵn lệnh LogQL/SQL copy-paste và bảng chẩn đoán nguyên nhân gốc.
2. **Hệ thống phần mềm (FastAPI `GET /alerts/{id}` – Huy H11 & Grafana Dashboard 2 – Phước P7):** Parse tự động metadata từ khối **YAML Frontmatter** đầu file và hiển thị nội dung Markdown trên màn hình chi tiết cảnh báo.

---

## 2. Quy ước đặt tên & Danh mục Playbook

- Quy ước tên file: `PB-XXX_<ten_ngan_gon>.md` (chỉ dùng ASCII không dấu cho tên file).
- Bảng ánh xạ chuẩn (khớp 100% `ALERT_TYPE_TO_PLAYBOOK` trong `src/alert/alert_factory.py`):

| `playbook_id` | Tên file | `alert_types` kích hoạt | Tầng Detector |
|---|---|---|---|
| `PB-001` | `PB-001_fatal_error.md` | `RULE_FATAL_LOG`, `RULE_ERROR_SPIKE` | Tầng 1 — Luật nghiệp vụ (Phước P1) |
| `PB-002` | `PB-002_zscore_spike.md` | `ZSCORE_LOG_VOLUME`, `ZSCORE_SEVERITY_SPIKE` | Tầng 2 — Baseline Z-score (Phước P3) |
| `PB-003` | `PB-003_new_rare_template.md` | `NEW_TEMPLATE`, `RARE_TEMPLATE_BURST` | Tầng 1 + Drain3 (Huy H3 + Phước P2) |
| `PB-004` | `PB-004_isolation_forest.md` | `IF_MULTIVARIATE`, `IF_TEMPLATE_DRIFT` | Tầng 3 — Isolation Forest (Huy H7–H8) |

---

## 3. Cấu trúc bắt buộc của một file Playbook (YAML Frontmatter + 8 mục chuẩn)

### 3.1. Khối YAML Frontmatter (Đầu file, đặt giữa `---` và `---`)
```yaml
---
playbook_id: "PB-001"
title: "Tên ngắn gọn của Playbook"
version: "1.0.0"
status: "ACTIVE"
owner: "NOC / AIOps Team N3.10"
sources: ["bgl"]
alert_types: ["RULE_FATAL_LOG", "RULE_ERROR_SPIKE"]
default_severity: "MEDIUM"
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 60
  LOW: 240
---
```

### 3.2. 8 mục nội dung bắt buộc (Markdown Body)
Mọi file Playbook phải có đầy đủ 8 đề mục cấp 2 (`## 1.` đến `## 8.`):
1. **`## 1. Tổng quan & Điều kiện kích hoạt (Trigger)`**: Ngưỡng kích hoạt khớp `config/detection.yaml` & `config/severity_rules.yaml`.
2. **`## 2. Đánh giá nhanh 2 phút đầu (Triage)`**: Đọc trường nào trong `evidence` JSON trước để phân biệt sự cố thật vs bảo trì/nhiễu.
3. **`## 3. Lệnh truy vấn điều tra (LogQL & SQL)`**: Câu lệnh mẫu chạy trực tiếp trên Grafana Loki và PostgreSQL.
4. **`## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)`**: Bảng ánh xạ triệu chứng $\rightarrow$ nguyên nhân hạ tầng.
5. **`## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)`**: Xử lý tức thời (giảm tác động) và xử lý triệt để.
6. **`## 6. Đường leo thang sự cố (Escalation Path)`**: Tiêu chí chuyển từ L1 $\rightarrow$ L2/L3/Vendor.
7. **`## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)`**: Hướng dẫn gọi `PATCH /alerts/{alert_id}/feedback` (`TRUE_POSITIVE`, `FALSE_POSITIVE`, `BENIGN`).
8. **`## 8. Tài liệu tham chiếu & Lịch sử thay đổi`**: Liên kết cấu hình và changelog.

---

## 4. Hợp đồng tích hợp với FastAPI (H11) & Grafana (P7)

```python
from src.alert.playbook_loader import PlaybookLoader

loader = PlaybookLoader()
pb = loader.get_by_id("PB-001")          # hoặc loader.get_by_alert_type("RULE_FATAL_LOG")
payload = pb.to_dict()                   # trả về trực tiếp trong GET /alerts/{id}
```

- **FastAPI (`GET /alerts/{id}` — Huy H11):** Nhúng object `playbook: pb.to_dict()` vào JSON response cùng với `alert` và `evidence`, trong đó `playbook.markdown_body` là **chuỗi Markdown thuần (UTF-8, đã tách khỏi YAML Frontmatter, không bọc HTML)** để client/Grafana render thống nhất.
- **Grafana Dashboard 2 (Phước – P7):**
  - Lấy trường `playbook.markdown_body` trực tiếp từ JSON response của `GET /alerts/{id}` (qua JSON/Infinity datasource) để hiển thị trên panel **Text (chế độ Markdown)**.
  - Dùng `playbook.playbook_id`, `playbook.title`, `playbook.sla_minutes` để hiển thị tiêu đề và ngưỡng SLA theo mức `severity` của cảnh báo.
  - Gắn Data Link trỏ sang Grafana Explore (Loki) với các biến `${ts_epoch}`, `${source}`, `${severity}`.
