---
playbook_id: "PB-XXX"
title: "Mẫu Playbook điều tra sự cố chuẩn NOC/SOC"
version: "1.0.0"
status: "TEMPLATE"
owner: "NOC / AIOps Team N3.10"
sources: ["bgl"]
alert_types: ["ALERT_TYPE_PLACEHOLDER"]
default_severity: "MEDIUM"
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 60
  LOW: 240
---

# [PB-XXX] TÊN PLAYBOOK ĐIỀU TRA SỰ CỐ

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
- **Detector phụ trách:** `<Tên detector & phiên bản từ config/detection.yaml>`
- **Loại cảnh báo (`alert_type`):** `<Mã alert_type>`
- **Ngưỡng kích hoạt:** `<Công thức / ngưỡng từ config/detection.yaml>`
- **Quy tắc Severity & Leo thang:** `<Ánh xạ LOW/MEDIUM/HIGH/CRITICAL từ config/severity_rules.yaml>`

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Kiểm tra ngay các trường trong khối `evidence` của cảnh báo:
1. `evidence.window`: Kiểm tra `ts_utc`, `total_logs`.
2. `evidence.detector_detail`: Kiểm tra `score` vs `threshold`, `top_features` (nếu có).
3. `evidence.context`: Kiểm tra `top_templates`, `top_nodes`, `top_components`, `corroborating_detectors`.
4. `evidence.deduplication`: Kiểm tra `occurrence_count` và `duration_sec` để xác định lỗi đơn lẻ hay bão sự cố kéo dài.

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
### 3.1. Truy vấn log thô trên Grafana Loki (LogQL)
```logql
{source="bgl", severity="FATAL"} |= ""
```
### 3.2. Truy vấn xu hướng trên PostgreSQL
```sql
SELECT window_start_utc, n_logs, n_fatal, n_error, n_nodes
FROM log_windows
WHERE epoch BETWEEN <ts_epoch - 900> AND <ts_epoch + 900>
ORDER BY epoch ASC;
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
| Triệu chứng / Mẫu log | Phạm vi (`f_n_nodes`) | Nguyên nhân gốc khả dĩ | Mức độ ưu tiên |
|---|---|---|---|
| `<Mẫu log / chỉ số>` | 1 node | Lỗi cục bộ phần cứng / tiến trình | MEDIUM |
| `<Mẫu log / chỉ số>` | > 10 nodes | Sự cố mạng diện rộng / lỗi hạ tầng chung | CRITICAL |

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
1. **Cô lập tức thời:** `<Các bước ngăn lan rộng>`
2. **Khắc phục triệt để:** `<Các bước sửa gốc rễ>`
3. **Kiểm chứng sau xử lý:** `<Xác nhận cửa sổ 5 phút tiếp theo trở về bình thường>`

## 6. Đường leo thang sự cố (Escalation Path)
- **L1 (Kỹ sư trực NOC):** Triage trong SLA, xác nhận phạm vi và chạy truy vấn Loki.
- **L2 (Kỹ sư Hạ tầng / Hệ thống):** Chuyển khi `severity >= HIGH` hoặc kéo dài > 10 phút (`duration_sec > 600`).
- **L3 / Vendor Phần cứng:** Chuyển khi xác nhận lỗi phần cứng vật lý / sập diện rộng `CRITICAL`.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Cập nhật trạng thái qua API `PATCH /alerts/{alert_id}/feedback`:
- `TRUE_POSITIVE`: Xác nhận đúng sự cố hạ tầng.
- `FALSE_POSITIVE`: Cảnh báo nhầm, cần tinh chỉnh ngưỡng/masking.
- `BENIGN`: Hoạt động hợp lệ (bảo trì, batch job).

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
- `docs/alert_schema.md`, `docs/evidence_schema.md`, `config/detection.yaml`.
- `v1.0.0` (28/11/2026): Khởi tạo mẫu chuẩn K9.
