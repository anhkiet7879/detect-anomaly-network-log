---
playbook_id: "PB-004"
title: "Xử lý bất thường tương quan đa chiều (Isolation Forest)"
version: "1.0.1"
status: "ACTIVE"
owner: "NOC / AIOps Team N3.10"
sources: ["bgl"]
alert_types: ["IF_MULTIVARIATE", "IF_TEMPLATE_DRIFT"]
default_severity: "HIGH"
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 60
  LOW: 240
---

# [PB-004] XỬ LÝ BẤT THƯỜNG TƯƠNG QUAN ĐA CHIỀU (ISOLATION FOREST)

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
- **Detector phụ trách:** Tầng 3 — Học máy không giám sát (`Isolation_Forest`, phiên bản `if_bgl_v1.0` trong `config/detection.yaml`).
- **Cơ chế hoạt động:** Mô hình học phân phối bình thường (`is_anomaly == 0`) trên không gian đặc trưng đa chiều của cửa sổ 5 phút (Bộ A: thống kê lưu lượng/severity/node/component + Bộ B: phân bố vector template Drain3). Cảnh báo kích hoạt khi điểm bất thường `score = -score_samples()` vượt ngưỡng phân vị 99% (`score_quantile = 0.99`) của tập Train.
- **Loại cảnh báo (`alert_type`):**
  - `IF_MULTIVARIATE`: Tổ hợp nhiều đặc trưng lệch khỏi vùng bình thường đồng thời.
  - `IF_TEMPLATE_DRIFT`: Bất thường đa chiều có đóng góp chính từ sự dịch chuyển cấu trúc mẫu log Drain3.
- **Quy tắc Severity & Leo thang (`config/severity_rules.yaml`):**
  - `HIGH (3)`: Mặc định khi `score >= threshold`.
  - `CRITICAL (4)`: Khi cửa sổ **có đồng thời log FATAL** (`ESCALATION_FATAL_PLUS_IF`), HOẶC `IF_TEMPLATE_DRIFT` kèm `>= 200` dòng mẫu mới, HOẶC sự cố kéo dài `> 10 phút` (`duration_sec > 600`).

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Điểm mạnh của Isolation Forest là phát hiện được **sự cố phức hợp ngay cả khi từng chỉ số đơn lẻ chưa vượt ngưỡng cứng**. Để đọc hiểu ngay lý do mô hình gắn cờ:
1. **Đọc `evidence.detector_detail.top_features` (Top-3 đặc trưng lệch mạnh nhất so với tập Train):**
   - Mỗi phần tử có dạng `{"name", "value", "train_mean", "train_std", "z"}`.
   - Nhìn giá trị `z`:
     - Nếu `f_sev_FATAL` đứng Top-1 $\rightarrow$ sự cố nghiêm trọng có lỗi FATAL rõ rệt (phối hợp **PB-001**).
     - Nếu `f_n_nodes` và `f_n_components` cùng tăng mạnh dù chưa có `FATAL` $\rightarrow$ dấu hiệu bất thường lan tỏa sớm (early warning trước khi sập dịch vụ).
     - Nếu `f_n_templates`, `f_n_new_tpl_lines` hoặc `f_tpl_<id>` đứng Top-1 $\rightarrow$ thay đổi hành vi hệ thống / mẫu lỗi mới (phối hợp **PB-003**).
2. **Kiểm tra khoảng cách vượt ngưỡng (`score` vs `threshold`):**
   - `score` chỉ nhỉnh hơn `threshold` một chút và `occurrence_count == 1` $\rightarrow$ có thể là điểm biên (borderline), cần xác minh thêm trên Loki.
   - `score` vượt xa `threshold` và xuất hiện liên tiếp nhiều cửa sổ (`duration_sec > 300`) $\rightarrow$ bất thường thực sự có độ tin cậy cao.
3. **Kiểm tra đồng thuận đa tầng (`evidence.context.corroborating_detectors`):**
   - Nếu đồng thời kích hoạt cùng `Rule_FATAL` hoặc `Baseline_ZScore` $\rightarrow$ ưu tiên xử lý mức `CRITICAL`.

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
### 3.1. Truy vấn log thô trên Grafana Loki (LogQL — chuẩn H9)
*(Stream labels chuẩn H9: `source`, `severity`, `component`; lọc `node` qua `| json`).*

Xem phân bố log theo `severity` và `component` trong đúng cửa sổ 5 phút bị gắn cờ:
```logql
topk(10, sum by (severity, component) (count_over_time({source="bgl"}[5m])))
```
Nếu `top_features` chỉ ra bất thường ở nhóm lỗi `FATAL`/`FAILURE`/`ERROR`/`WARNING`:
```logql
{source="bgl", severity=~"FATAL|FAILURE|ERROR|WARNING"}
```
Lọc sâu vào `node` nghi vấn (lấy từ `evidence.context.top_nodes`):
```logql
{source="bgl"} | json | node="<NODE_ID>"
```

### 3.2. So sánh cửa sổ bất thường với 6 cửa sổ liền trước trên PostgreSQL
```sql
SELECT window_start_utc, n_logs, n_nodes, n_components, n_info, n_warning, n_error, n_fatal
FROM log_windows
WHERE epoch BETWEEN <ts_epoch - 1800> AND <ts_epoch + 300>
ORDER BY epoch ASC;
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
| Tổ hợp `top_features` nổi bật | Bối cảnh thường gặp | Nguyên nhân gốc khả dĩ | Playbook phối hợp |
|---|---|---|---|
| `f_sev_FATAL` + `f_n_logs` + `f_n_nodes` | `severity = CRITICAL` | Sự cố phần cứng / Kernel diện rộng (`KERNDTLB`, `KERNSTOR`) | **PB-001** |
| `f_n_nodes` + `f_n_components` + `f_sev_WARNING`/`ERROR` (chưa có `FATAL`) | Cảnh báo sớm đa thành phần | Suy giảm hiệu năng, lỗi kết nối chéo hoặc tiến trình mất ổn định trước khi crash | Kiểm tra mạng/tài nguyên cụm |
| `f_n_templates` + `f_n_new_tpl_lines` / `f_n_rare_tpl_lines` | `IF_TEMPLATE_DRIFT` | Hành vi log thay đổi đột ngột (lỗi kiểu mới hoặc thay đổi cấu hình) | **PB-003** |
| `f_n_logs` giảm sâu bất thường (tụt về gần 0) + `f_n_nodes` tụt mạnh | Mất log / đứt kết nối | Agent thu thập log bị treo hoặc cụm node mất kết nối mạng | Kiểm tra pipeline & kết nối mạng |

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
1. **Điều tra theo hướng dẫn của `top_features`:**
   - Tập trung kiểm tra đúng `top_components` và `top_nodes` liên quan đến Top-3 đặc trưng lệch lớn nhất thay vì rà soát toàn cụm.
2. **Xử lý theo bản chất sự cố:**
   - Nếu phát hiện sớm lỗi leo thang (chưa `FATAL` nhưng `ERROR`/`WARNING` lan rộng): chủ động kiểm tra tài nguyên CPU/RAM/Network trên các node nghi vấn để ngăn sự cố bùng phát.
   - Nếu phát hiện mất log đột ngột (silent failure): kiểm tra tình trạng sống của collector và đường truyền tới Loki.
   - Nếu trùng lặp với `PB-001`, `PB-002` hoặc `PB-003`: thực hiện ngay các bước cô lập tương ứng của Playbook đó.
3. **Kiểm chứng sau xử lý:**
   - Theo dõi điểm Isolation Forest trên 3 cửa sổ 5 phút kế tiếp quay về dưới `threshold`.

## 6. Đường leo thang sự cố (Escalation Path)
- **L1 (Kỹ sư trực NOC):** Đọc `top_features`, kiểm tra phân bố `severity`/`component` đứng đầu trên Loki và truy vết mẫu log nghi vấn bằng cụm từ khóa từ `evidence.context.top_templates` (`|= "<CUM_TU_KHOA>"`) trong vòng 15 phút (5 phút nếu `CRITICAL`).
- **L2 (Kỹ sư Hạ tầng / Mạng):** Leo thang khi xác nhận tương quan bất thường trên nhiều node/component hoặc cảnh báo kéo dài > 10 phút.
- **Đội AIOps / ML (Huy & Kiệt):** Chuyển ticket phân tích định kỳ nếu mô hình sinh nhiều `FALSE_POSITIVE` do thay đổi phân phối tải (concept drift) cần hiệu chỉnh `contamination` / tái huấn luyện.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Phản hồi của kỹ sư vận hành cho PB-004 đặc biệt quan trọng để cải thiện mô hình ML. Gọi `PATCH /alerts/{alert_id}/feedback`:
```json
{
  "status": "RESOLVED",
  "operator_label": "TRUE_POSITIVE",
  "operator_note": "IF phát hiện sớm tăng đồng thời f_n_nodes và f_sev_ERROR trước khi bùng phát lỗi KERNSTOR"
}
```
- Gắn `FALSE_POSITIVE` nếu chỉ là nhiễu thống kê tại ngưỡng phân vị 99%.
- Gắn `BENIGN` nếu trùng lịch bảo trì/chạy job hợp lệ.

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
- Tham chiếu: `config/detection.yaml` (mục `isolation_forest`), `docs/evidence_schema.md`, `docs/loki_logql.md` (nhánh `feat/h9-loki-push`), `src/alert/evidence.py`, `src/evaluation/runner.py`.
- `v1.0.0` (28/11/2026): Soạn thảo bản v1 chuẩn NOC/SOC cho Task K10.4.
- `v1.0.1` (04/12/2026): Đồng bộ cú pháp LogQL theo 3 nhãn thực tế của H9 (`source`, `severity`, `component`) và lọc `node` qua `| json`.
