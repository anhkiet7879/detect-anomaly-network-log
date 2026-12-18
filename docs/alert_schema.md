# ALERT SCHEMA — CẤU TRÚC CẢNH BÁO THỐNG NHẤT 3 TẦNG DETECTOR
**Mã Task:** K3 (P0) — Leader & Architect  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng  
**Ngày chốt:** 20/11/2026  
**Trạng thái:** ✅ CHỐT — Mọi detector phải xuất Alert theo cấu trúc này

---

## 1. Mục tiêu

Mỗi tầng detector (Luật nghiệp vụ, Baseline Z-score, Isolation Forest) có logic rất khác nhau, nhưng đầu ra cần đồng nhất để:
- **Alert Engine** (`src/alert/alert_factory.py` — K5) gộp, xếp hạng và chống bão cảnh báo.
- **Grafana Dashboard** hiển thị cùng bảng annotation/panel.
- **PostgreSQL** lưu trữ trong 1 bảng `alerts` duy nhất.
- **Playbook Engine** (K8–K10) tra cứu cách xử lý tự động theo `alert_type`.

---

## 2. Alert Schema — 16 trường

Mỗi detector khi phát hiện bất thường trên 1 cửa sổ 5 phút sẽ tạo 1 bản ghi Alert theo cấu trúc sau:

| # | Tên trường | Kiểu | Bắt buộc | Mô tả |
|---|-----------|------|----------|-------|
| 1 | `alert_id` | string (UUIDv5 mặc định) | ✅ | Định danh duy nhất của cảnh báo: mặc định UUIDv5 (36 ký tự, namespace `vnpt-net.n310.alert`) sinh tất định từ `"{dedup_key}:{first_ts_epoch}"` bởi Alert Factory để ghi PostgreSQL idempotent qua `ON CONFLICT (alert_id) DO NOTHING`; hỗ trợ truyền override chuỗi tối đa 64 ký tự cho script seed/test (`VARCHAR(64)`). `alert_id` không gồm `detector_version` (phiên bản lưu tại `evidence.detector_detail.detector_version`); nếu chạy lại cùng khoảng thời gian bằng mô hình mới ở PoC thì xóa alert cũ tương ứng trước để tránh `ON CONFLICT DO NOTHING` giữ bản ghi cũ. |
| 2 | `ts_epoch` | int64 | ✅ | Mốc **đầu** cửa sổ 5 phút gây cảnh báo (epoch giây UTC). |
| 3 | `ts_utc` | string | ✅ | ISO 8601 UTC, VD: `"2005-06-14T16:05:00Z"`. |
| 4 | `source` | string | ✅ | Nguồn dữ liệu: `"bgl"`, `"openssh"`, `"telecomts"`. |
| 5 | `detector` | string | ✅ | Tên bộ phát hiện đã tạo cảnh báo này. |
| 6 | `alert_type` | string | ✅ | Mã loại cảnh báo (tra Playbook). Xem bảng mã ở mục 3. |
| 7 | `severity` | string | ✅ | Mức nghiêm trọng: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. Xem bảng ánh xạ ở mục 4. |
| 8 | `severity_score` | int (1–4) | ✅ | Giá trị số tương ứng severity (1=LOW … 4=CRITICAL), dùng để sắp xếp. |
| 9 | `score` | float | ✅ | Điểm bất thường do detector tính. **Quy ước toàn hệ thống:** Điểm càng cao càng bất thường (với Isolation Forest: `score = -score_samples()`, không coi là xác suất). |
| 10 | `threshold` | float | ✅ | Ngưỡng mà detector đã dùng để so sánh với `score` (với Isolation Forest: ngưỡng lấy theo phân vị 99% trên tập huấn luyện Train). |
| 11 | `title` | string | ✅ | Tiêu đề ngắn gọn cho con người đọc nhanh (~80 ký tự). |
| 12 | `description` | string | ✅ | Mô tả chi tiết bao gồm bối cảnh cửa sổ. |
| 13 | `evidence` | object (JSON) | ✅ | Bằng chứng kỹ thuật. Cấu trúc chi tiết ở mục 5. |
| 14 | `playbook_id` | string | ⬚ | Mã Playbook áp dụng (VD: `"PB-001"`). Để trống nếu chưa gán. |
| 15 | `dedup_key` | string | ✅ | Khóa chống trùng lặp theo sự cố: `"{source}:{detector}:{alert_type}"` (khớp ADR-04). Alert Engine dùng khóa này kết hợp cửa sổ trượt (Sliding Time-Window mặc định 15 phút theo config/detection.yaml) để gộp bão cảnh báo và ghi đầy đủ `first_ts_epoch` / `first_ts_utc`, `last_ts_epoch` / `last_ts_utc`, `occurrence_count` vào `evidence.deduplication`. |
| 16 | `created_at` | string | ✅ | Mốc thời gian thực tế hệ thống tạo alert (ISO 8601 UTC). |

---

## 3. Bảng mã loại cảnh báo (`alert_type`)

| `alert_type` | Detector | Ý nghĩa | Playbook |
|---|---|---|---|
| `RULE_FATAL_LOG` | Rule (Phước – P1) | Cửa sổ có ≥1 dòng log FATAL | PB-001 |
| `RULE_ERROR_SPIKE` | Rule (Phước – P1) | Số dòng ERROR vượt ngưỡng tĩnh | PB-001 |
| `ZSCORE_LOG_VOLUME` | Z-score (Phước – P3) | Tổng số log/5 phút có z-score > ngưỡng | PB-002 |
| `ZSCORE_SEVERITY_SPIKE` | Z-score (Phước – P3) | Tổng log FATAL+ERROR có z-score > ngưỡng | PB-002 |
| `IF_MULTIVARIATE` | Isolation Forest (Huy – H7) | Điểm bất thường đa chiều vượt ngưỡng phân vị | PB-004 |
| `IF_TEMPLATE_DRIFT` | Isolation Forest (Huy – H7) | Phát hiện khi kết hợp đặc trưng template mới/hiếm | PB-004 |
| `NEW_TEMPLATE` | Rule + Drain3 | Cửa sổ xuất hiện template log chưa từng thấy khi học | PB-003 |
| `RARE_TEMPLATE_BURST` | Rule + Drain3 | Template hiếm (< 10 dòng trên Train) tăng đột biến | PB-003 |

---

## 4. Bảng ánh xạ Severity (K6 — Tiền định nghĩa)

| Mức | Giá trị | Tiêu chí |
|---|:---:|---|
| `CRITICAL` | 4 | Có log FATAL + Isolation Forest phát hiện đồng thời, HOẶC detector cảnh báo liên tiếp ≥ 3 cửa sổ (15 phút) trên cùng nguồn |
| `HIGH` | 3 | Isolation Forest vượt ngưỡng (phân vị 99%) HOẶC z-score > 5 |
| `MEDIUM` | 2 | Rule FATAL đơn lẻ HOẶC z-score > 3 HOẶC template mới xuất hiện (f_n_new_tpl_lines > 0) HOẶC template hiếm bất ngờ |
| `LOW` | 1 | Z-score 2–3 HOẶC template mới nhưng chỉ 1–2 dòng (< 5) |

> **Lưu ý:** Khi nhiều detector cùng cảnh báo trên 1 cửa sổ, Alert Engine chọn severity **cao nhất** làm severity cuối cùng của cửa sổ đó.

---

## 5. Cấu trúc Evidence (Bằng chứng kỹ thuật — K8)

Trường `evidence` chứa bối cảnh giúp kỹ sư vận hành hiểu **tại sao** hệ thống cảnh báo, không cần mở log thô:

```json
{
  "window": {
    "ts_epoch": 1118765100,
    "ts_utc": "2005-06-14T16:05:00Z",
    "duration_sec": 300,
    "total_logs": 16422
  },
  "features": {
    "f_n_logs": 16422,
    "f_n_nodes": 512,
    "f_sev_FATAL": 16384,
    "f_n_new_tpl_lines": 0,
    "f_n_rare_tpl_lines": 38
  },
  "detector_detail": {
    "method": "isolation_forest",
    "detector_version": "if_bgl_v1.0",
    "score": 0.892,
    "threshold": 0.634,
    "contamination": 0.01,
    "top_features": [
      {"name": "f_sev_FATAL", "value": 16384, "train_mean": 2.5, "train_std": 0.41, "z": 17.571},
      {"name": "f_n_nodes", "value": 512, "train_mean": 2.1, "train_std": 0.31, "z": 13.3557},
      {"name": "f_n_logs", "value": 16422, "train_mean": 5.4, "train_std": 0.85, "z": 5.0664}
    ],
    "constant_break_features": []
  },
  "context": {
    "top_templates": [
      {"template_id": 122, "template": "data storage interrupt", "count": 16384}
    ],
    "top_nodes": ["R02-M1-N0-C:J12-U01", "R02-M1-N0-C:J12-U11"],
    "top_components": ["KERNEL"],
    "prev_window_alert": false,
    "next_window_alert": true
  }
}
```

### Mô tả từng khối:

| Khối | Mô tả | Bắt buộc |
|---|---|---|
| `window` | Mốc thời gian, độ dài cửa sổ và số dòng log. Số dòng có nhãn ground truth chỉ dùng trong đánh giá offline. | ✅ |
| `features` | Giá trị các đặc trưng chính tại cửa sổ này (snapshot). | ✅ |
| `detector_detail` | Điểm, ngưỡng, phương pháp, phiên bản (`detector_version`), cùng `top_features` và `constant_break_features` nếu detector tính được. Xem [Evidence Schema](evidence_schema.md). | ✅ |
| `context` | Bối cảnh xung quanh: template phổ biến nhất, node bị ảnh hưởng, cửa sổ kế cận có cảnh báo không. | ⬚ |
| `deduplication` | Alert Engine ghi `first_ts_epoch` và `last_ts_epoch` (epoch giây ở đầu cửa sổ), `occurrence_count`, `window_timestamps` và thông tin gộp cảnh báo. | ⬚ |

Với alert gộp theo PR #95, khoảng truy xuất Loki từ `deduplication.first_ts_epoch` đến `deduplication.last_ts_epoch + window.duration_sec`. P6 và P7 dùng cùng cách tính với H11 cho Evidence hợp lệ, bao gồm cả cửa sổ đại diện khi nó nằm ngoài hai mốc dedup. `deduplication.duration_sec` đo khoảng cách giữa hai mốc đầu cửa sổ. Với ba cửa sổ 5 phút liên tiếp, giá trị này là 600 giây và khoảng truy xuất dài 900 giây.

Nếu thiếu mốc dedup, mốc sai kiểu hoặc đảo thứ tự, dashboard dùng một cửa sổ. Mốc đầu ưu tiên `evidence.window.ts_epoch` hợp lệ rồi mới dùng `alerts.ts_epoch`. Dashboard dùng 300 giây khi `window.duration_sec` thiếu hoặc không hợp lệ.

Khoảng truy xuất Loki là `[start, end)`. Cả hai mốc giây nguyên phải nằm trong `[-9223372036, 9223372036]` để biểu diễn được bằng nanosecond int64 mà Loki 2.9.2 đọc. Nếu toàn bộ khoảng không biểu diễn được, P7 vẫn tra cứu alert và Evidence theo ID. Link từ P6 bỏ tham số thời gian và P7 không tạo link Loki.

---

## 6. Hợp đồng giao tiếp — Ai tạo Alert, Ai tiêu thụ Alert

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Rule Engine │    │  Z-score     │    │  Isolation   │
│  (Phước P1)  │    │  (Phước P3)  │    │  Forest (H7) │
└──────┬───────┘    └──────┬───────┘    └──────┬───────┘
       │ Alert             │ Alert             │ Alert
       │ (schema 16 cột)   │ (schema 16 cột)   │ (schema 16 cột)
       └─────────┬─────────┴─────────┬─────────┘
                 ▼                   ▼
         ┌───────────────────────────────┐
         │     ALERT ENGINE (Kiệt K5)   │
         │  - Gộp trùng (dedup_key)     │
         │  - Chọn severity cao nhất    │
         │  - Gán playbook_id           │
         ├───────────────────────────────┤
         │          Đầu ra              │
         ├──────┬──────────┬────────────┤
         │      ▼          ▼            ▼
         │  PostgreSQL   Grafana     Playbook
         │  (Phước P5)   Dashboard   (Kiệt K10)
         └──────────────────────────────┘
```

---

## 7. Ví dụ Alert đầy đủ (JSON)

```json
{
  "alert_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "ts_epoch": 1118765100,
  "ts_utc": "2005-06-14T16:05:00Z",
  "source": "bgl",
  "detector": "Isolation_Forest",
  "alert_type": "IF_MULTIVARIATE",
  "severity": "CRITICAL",
  "severity_score": 4,
  "score": 0.892,
  "threshold": 0.634,
  "title": "[CRITICAL] BGL cửa sổ 16:05 — Bất thường đa chiều (IF score 0.892 > 0.634)",
  "description": "Isolation Forest phát hiện 16,422 dòng log trong cửa sổ 5 phút 16:05–16:10 UTC ngày 2005-06-14, gồm 16,384 dòng FATAL severity từ KERNEL/data storage interrupt trên 512 node. Điểm bất thường 0.892 vượt ngưỡng 0.634.",
  "evidence": { "...xem mục 5..." },
  "playbook_id": "PB-004",
  "dedup_key": "bgl:Isolation_Forest:IF_MULTIVARIATE",
  "created_at": "2026-11-20T02:00:00Z"
}
```

---

## 8. Operator Feedback Loop & Lưu trữ mở rộng (PostgreSQL & FastAPI)

Để hỗ trợ kỹ sư vận hành xác nhận độ chính xác của cảnh báo (phục vụ đánh giá tỷ lệ False Positive và tinh chỉnh ngưỡng ở `config/detection.yaml`), bảng `alerts` trong PostgreSQL (Phước – P5) bổ sung 4 cột tùy chọn ngoài 16 trường cốt lõi của Alert JSON:

| Tên cột | Kiểu PostgreSQL | Mặc định | Ý nghĩa & Giá trị hợp lệ |
|---|---|---|---|
| `status` | `VARCHAR(20)` | `'OPEN'` | Trạng thái xử lý cảnh báo: `OPEN`, `ACK`, `RESOLVED`. |
| `operator_label` | `VARCHAR(30)` | `NULL` | Nhãn xác nhận của người vận hành: `TRUE_POSITIVE`, `FALSE_POSITIVE`, `BENIGN`. |
| `operator_note` | `TEXT` | `NULL` | Ghi chú nguyên nhân hoặc hướng xử lý thực tế của kỹ sư NOC/SOC. |
| `reviewed_at` | `TIMESTAMPTZ` | `NULL` | Thời điểm kỹ sư cập nhật phản hồi gần nhất. |

### Hợp đồng API cập nhật Feedback (Huy – H10/H11)
* **Endpoint:** `PATCH /alerts/{alert_id}/feedback`
* **Request Body (JSON):**
  ```json
  {
    "status": "RESOLVED",
    "operator_label": "FALSE_POSITIVE",
    "operator_note": "Bảo trì hệ thống định kỳ lúc 02:00 UTC"
  }
  ```
* **Hành vi:** Cập nhật các trường tương ứng trong bảng `alerts` và tự động gán `reviewed_at = NOW()`.
