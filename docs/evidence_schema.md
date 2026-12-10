# EVIDENCE SCHEMA — CHUẨN HÓA BẰNG CHỨNG GIẢI THÍCH CẢNH BÁO
**Mã Task:** K8 (P0) — Leader & Architect  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng  
**Liên kết hợp đồng:** `docs/alert_schema.md` (K3), `config/detection.yaml`, `src/alert/evidence.py`  
**Phiên bản:** v1.0 (28/11/2026)  
**Trạng thái:** ✅ CHỐT BẢN v1 — Hợp đồng kỹ thuật cho Huy (H8), Phước (P1–P3, P7), Khang (T4–T6)

---

## 1. Mục tiêu vận hành (NOC/SOC Explainability)

Trong vận hành mạng thực tế (AIOps / Observability), một cảnh báo chỉ ghi `"Anomaly detected, score = 0.89"` là **vô dụng** vì kỹ sư trực phải tự lọc hàng triệu dòng log thô. Khối JSON `evidence` (lưu trong cột `alerts.evidence JSONB` của PostgreSQL và trả về qua `GET /alerts/{id}`) giải quyết bài toán này bằng cách cung cấp đầy đủ bằng chứng định lượng trong **< 30 giây đọc**:

1. **Khi nào & Phạm vi nào?** (`window`)
2. **Chỉ số hạ tầng thực tế tại cửa sổ 5 phút đó là bao nhiêu?** (`features`)
3. **Detector nào bắt, phiên bản nào, và 3 đặc trưng nào lệch mạnh nhất so với bình thường?** (`detector_detail` + `top_features`)
4. **Mẫu log, node, component nào bị ảnh hưởng và có phải bão lặp không?** (`context` + `deduplication`)

---

## 2. Cấu trúc tổng thể của `evidence` JSON

Khối `evidence` gồm **4 phần cốt lõi** (bắt buộc 3 phần đầu, tùy chọn mở rộng phần 4) và **1 phần tự sinh** khi đi qua `AlertDeduplicator` (K7):

| Khối JSON | Bắt buộc | Bên sinh dữ liệu | Mục đích |
|---|:---:|---|---|
| `window` | ✅ | `AlertFactory` (K5) | Định vị chính xác cửa sổ 5 phút (`ts_epoch`, `ts_utc`, `duration_sec`, `total_logs`). |
| `features` | ✅ | `AlertFactory` (K5) từ `window_features.py` (H5/H6) | Snapshot các chỉ số đếm cốt lõi tại cửa sổ gây cảnh báo. |
| `detector_detail` | ✅ | Detector (Huy H7–H8, Phước P1–P3) + `AlertFactory` | Lý do định lượng: phương pháp, phiên bản, điểm, ngưỡng, và **`top_features`**. |
| `context` | ⬚ (Khuyến nghị) | Parser / Drain3 / `AlertFactory` / `dedup.py` | Bối cảnh điều tra nhanh: `top_templates`, `top_nodes`, `top_components`, `prev/next_window_alert`, `corroborating_detectors`. |
| `deduplication` | ⬚ (Tự động bởi K7) | `AlertDeduplicator` (K7) | Lịch sử gộp bão cảnh báo: `occurrence_count`, `duration_sec`, `peak_score`, `merged_alert_ids`. |

---

## 3. Đặc tả chi tiết từng khối

### 3.1. Khối `window` (Bắt buộc)
| Trường | Kiểu | Bắt buộc | Mô tả |
|---|---|:---:|---|
| `ts_epoch` | `int` | ✅ | Mốc đầu cửa sổ 5 phút (Unix epoch giây UTC). |
| `ts_utc` | `str` | ✅ | Mốc đầu cửa sổ định dạng ISO 8601 UTC có `Z` (VD: `"2005-06-14T16:05:00Z"`). |
| `duration_sec` | `int` | ✅ | Độ dài cửa sổ (mặc định `300` giây = 5 phút theo ADR-02). |
| `total_logs` | `int` | ✅ | Tổng số dòng log trong cửa sổ (`f_n_logs`). |

Giữ `gt_alert_lines` và các nhãn ground truth ở dữ liệu đánh giá offline. `AlertFactory` và `build_evidence()` không đưa `total_alerts_gt` vào Evidence JSON.

### 3.2. Khối `features` (Bắt buộc)
Chứa bản chụp các đặc trưng số tại cửa sổ hiện tại (tên cột khớp 100% `src/features/window_features.py`):
- Nhóm Bộ A (Thống kê — 20 cột): `f_n_logs`, `f_n_nodes`, `f_n_components`, `f_sev_INFO`, `f_sev_WARNING`, `f_sev_SEVERE`, `f_sev_ERROR`, `f_sev_FATAL`, `f_sev_FAILURE`, `f_sev_other`, `f_comp_APP`, `f_comp_BGLMASTER`, `f_comp_CMCS`, `f_comp_DISCOVERY`, `f_comp_HARDWARE`, `f_comp_KERNEL`, `f_comp_LINKCARD`, `f_comp_MMCS`, `f_comp_MONITOR`, `f_comp_SERV_NET`.
- Nhóm Bộ B (Drain3 Template): `f_n_templates`, `f_n_new_tpl_lines`, `f_n_rare_tpl_lines`.

> **Quy tắc Zero Data Leakage:** Tuyệt đối không đưa các cột nhãn `y`, `gt_is_alert`, `gt_alert_type` vào khối `features`.

`AlertFactory` và `build_evidence()` chuẩn hóa `NaN`, `+Inf` và `-Inf` của đặc trưng thành `0.0` khi tạo payload. Validator báo lỗi nếu snapshot được tạo bên ngoài vẫn chứa các giá trị này.

### 3.3. Khối `detector_detail` (Bắt buộc)
| Trường | Kiểu | Bắt buộc | Mô tả |
|---|---|:---:|---|
| `method` | `str` | ✅ | Tên kỹ thuật phát hiện (`rule_fatal`, `zscore_baseline`, `isolation_forest`, ...). |
| `detector_version` | `str` | ✅ | Phiên bản cấu hình/mô hình đọc từ `config/detection.yaml` (`rule_v1.0`, `zscore_v1.0`, `if_bgl_v1.0`). |
| `score` | `float` | ✅ | Điểm bất thường (quy ước: **càng cao càng bất thường**). |
| `threshold` | `float` | ✅ | Ngưỡng kích hoạt tại thời điểm phát hiện. |
| `severity_rule` | `str` | ⬚ | Mã luật ánh xạ Severity đã khớp từ `SeverityMapper` (K6). |
| `top_features` | `list[dict]` | ⬚ | Tối đa 3 đặc trưng có độ lệch `abs(z)` lớn nhất so với tập Train. |
| `constant_break_features` | `list[dict]` | ⬚ | Các đặc trưng gần hằng số trên Train nhưng đổi giá trị tại cửa sổ hiện tại. Mỗi mục có thêm `is_constant_break: true`. |

#### Hợp đồng chuẩn cho mỗi phần tử trong `top_features` (Dành cho Huy – H8):
```json
{
  "name": "f_sev_FATAL",
  "value": 16384.0,
  "train_mean": 2.5,
  "train_std": 0.41,
  "z": 17.571
}
```

- Mặc định dùng `log1p(max(value, 0))`. Tính `train_mean` và `train_std` trên cùng không gian từ tập Train sau khi chia theo thời gian. `value` trong JSON vẫn là giá trị gốc. Nếu dùng `use_log1p=False`, đặt cùng giá trị ở cả bước tính thống kê và bước tính độ lệch.
- Khi `train_std >= 1e-6`, tính `z = (log1p(max(value, 0)) - train_mean) / train_std`. Xếp theo `abs(z)` trước khi làm tròn, dùng tên feature để phân thứ tự khi bằng điểm.
- Khi `train_std < 1e-6`, đặt `z = 0`. Nếu chênh lệch với `train_mean` trong không gian đang dùng lớn hơn `1e-12`, đặt `is_constant_break: true` và đưa mục đó vào `constant_break_features`. Giới hạn `top_k` chỉ áp dụng cho `top_features`.
- H8 dùng `build_feature_deviation_details(window_features, train_stats)` để lấy cả hai danh sách. Truyền kết quả qua `extra_details_per_row` của `AlertFactory.from_detector_predictions()` hoặc truyền dưới dạng `**details` vào `build_evidence()`. Evidence của Isolation Forest cần ít nhất một mục trong hai danh sách.

### 3.4. Khối `context` (Tùy chọn — Khuyến nghị cho điều tra NOC)
| Trường | Kiểu | Mô tả |
|---|---|---|
| `top_templates` | `list[dict]` | Top mẫu log phổ biến/nghiêm trọng nhất trong cửa sổ: `[{"template_id": 122, "template": "data storage interrupt", "count": 16384}]`. |
| `top_nodes` | `list[str]` | Danh sách tối đa 5–10 node bị ảnh hưởng nhiều nhất (VD: `["R02-M1-N0-C:J12-U01"]`). |
| `top_components` | `list[str]` | Danh sách component liên quan (VD: `["KERNEL", "APP", "LINKCARD"]`). |
| `prev_window_alert` | `bool` | Cửa sổ 5 phút liền trước có cảnh báo hay không. |
| `next_window_alert` | `bool` | Cửa sổ 5 phút liền sau có cảnh báo hay không. |
| `corroborating_detectors` | `list[str]` | Danh sách các detector khác cùng báo động trên cùng cửa sổ (do `dedup.py` điền). |

### 3.5. Khối `deduplication` (Tự động điền bởi `AlertDeduplicator` – K7)
```json
{
  "incident_key": "bgl:Rule_FATAL:RULE_FATAL_LOG",
  "window_mins": 15,
  "occurrence_count": 4,
  "exact_duplicate_count": 0,
  "first_ts_epoch": 1118765100,
  "first_ts_utc": "2005-06-14T16:05:00Z",
  "last_ts_epoch": 1118766000,
  "last_ts_utc": "2005-06-14T16:20:00Z",
  "duration_sec": 900,
  "peak_score": 16384.0,
  "merged_alert_ids": ["..."],
  "window_timestamps": [1118765100, 1118765400, 1118765700, 1118766000]
}
```

---

## 4. Ví dụ mẫu Evidence cho cả 3 tầng Detector

### 4.1. Tầng 1 — Luật nghiệp vụ (`RULE_FATAL_LOG` / PB-001)
```json
{
  "window": {
    "ts_epoch": 1117955100,
    "ts_utc": "2005-06-05T07:05:00Z",
    "duration_sec": 300,
    "total_logs": 98
  },
  "features": {
    "f_n_logs": 98,
    "f_n_nodes": 76,
    "f_n_components": 1,
    "f_sev_FATAL": 76,
    "f_sev_INFO": 22
  },
  "detector_detail": {
    "method": "rule_fatal",
    "detector_version": "rule_v1.0",
    "score": 76.0,
    "threshold": 1.0,
    "severity_rule": "RULE_FATAL_SINGLE"
  },
  "context": {
    "top_templates": [
      {"template_id": 18, "template": "data TLB error interrupt", "count": 76}
    ],
    "top_components": ["KERNEL"],
    "prev_window_alert": false,
    "next_window_alert": false
  }
}
```

### 4.2. Tầng 2 — Baseline Z-score (`ZSCORE_LOG_VOLUME` / PB-002)
```json
{
  "window": {
    "ts_epoch": 1118535300,
    "ts_utc": "2005-06-12T00:15:00Z",
    "duration_sec": 300,
    "total_logs": 24800
  },
  "features": {
    "f_n_logs": 24800,
    "f_n_nodes": 512,
    "f_sev_FATAL": 24500
  },
  "detector_detail": {
    "method": "zscore_baseline",
    "detector_version": "zscore_v1.0",
    "score": 8.42,
    "threshold": 3.0,
    "baseline_median": 5.37,
    "baseline_mad": 0.56,
    "severity_rule": "ZSCORE_LOG_VOLUME_HIGH"
  },
  "context": {
    "top_components": ["KERNEL"],
    "prev_window_alert": false,
    "next_window_alert": true
  }
}
```

### 4.3. Tầng 3 — Isolation Forest (`IF_MULTIVARIATE` / PB-004)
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
    "f_n_templates": 2,
    "f_n_new_tpl_lines": 0,
    "f_n_rare_tpl_lines": 38
  },
  "detector_detail": {
    "method": "isolation_forest",
    "detector_version": "if_bgl_v1.0",
    "score": 0.892,
    "threshold": 0.634,
    "contamination": 0.01,
    "severity_rule": "ESCALATION_FATAL_PLUS_IF",
    "top_features": [
      {"name": "f_sev_FATAL", "value": 16384.0, "train_mean": 2.5, "train_std": 0.41, "z": 17.571},
      {"name": "f_n_nodes", "value": 512.0, "train_mean": 2.1, "train_std": 0.31, "z": 13.3557},
      {"name": "f_n_logs", "value": 16422.0, "train_mean": 5.4, "train_std": 0.85, "z": 5.0664}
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

---

## 5. Gắn kết với Operator Feedback Loop

Sau khi đọc `evidence` và thực hiện các bước điều tra trong Playbook (`PB-001`..`PB-004`), kỹ sư vận hành xác nhận nhãn qua `PATCH /alerts/{alert_id}/feedback`:
- **`TRUE_POSITIVE`**: Evidence khớp sự cố thật trên hạ tầng (xác nhận lỗi phần cứng/kernel/mạng trên Loki).
- **`FALSE_POSITIVE`**: Cảnh báo sai (VD: Drain3 tách nhầm template, hoặc ngưỡng Z-score quá nhạy).
- **`BENIGN`**: Bất thường có thật về mặt thống kê nhưng là hoạt động hợp lệ (VD: bảo trì hệ thống, nâng cấp firmware, chạy batch job quy mô lớn).
