---
playbook_id: "PB-002"
title: "Xử lý tăng đột biến lưu lượng log (Z-score / Log Storm)"
version: "1.0.1"
status: "ACTIVE"
owner: "NOC / AIOps Team N3.10"
sources: ["bgl"]
alert_types: ["ZSCORE_LOG_VOLUME", "ZSCORE_SEVERITY_SPIKE"]
default_severity: "MEDIUM"
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 60
  LOW: 240
---

# [PB-002] XỬ LÝ TĂNG ĐỘT BIẾN LƯU LƯỢNG LOG (Z-SCORE / LOG STORM)

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
- **Detector phụ trách:** Tầng 2 — Baseline Thống kê (`Baseline_ZScore`, phiên bản `zscore_v1.0` trong `config/detection.yaml`).
- **Loại cảnh báo (`alert_type`):**
  - `ZSCORE_LOG_VOLUME`: Tổng số dòng log trên cửa sổ 5 phút (`log1p(f_n_logs)`) lệch chuẩn vượt ngưỡng so với phân phối bình thường trên tập Train (Median / MAD).
  - `ZSCORE_SEVERITY_SPIKE`: Tổng số dòng log lỗi (`f_sev_FATAL` + `f_sev_ERROR`) tăng đột biến theo Z-score.
- **Quy tắc Severity & Leo thang (`config/severity_rules.yaml`):**
  - `LOW (1)`: `2.0 <= z <= 3.0` (cảnh báo sớm).
  - `MEDIUM (2)`: `3.0 < z <= 5.0` (ngưỡng kích hoạt mặc định).
  - `HIGH (3)`: `5.0 < z < 10.0` (đột biến mạnh).
  - `CRITICAL (4)`: `z >= 10.0` (bão log cực đoan), HOẶC kéo dài > 10 phút (`duration_sec > 600`), HOẶC đồng thời có $\ge 3$ detector báo động.

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Mục tiêu quan trọng nhất của PB-002 là **phân biệt 3 kịch bản** chỉ bằng `evidence`:
1. **Kiểm tra tỷ lệ lỗi trên tổng lượng log (`evidence.features`):**
   - So sánh `(f_sev_FATAL + f_sev_ERROR) / f_n_logs`:
     - Nếu tỷ lệ lỗi cao (> 20%) $\rightarrow$ **Bão lỗi thật (Error/Fatal Storm)** (VD: đợt 24 trên BGL sinh 152.183 dòng `KERNDTLB` trong 6 giờ). Chuyển kết hợp ngay với **PB-001**.
     - Nếu `f_sev_INFO` chiếm > 95% $\rightarrow$ có thể là **tăng tải bình thường / batch job / bão log INFO lặp** (VD: `generating <CORE>` sinh hàng trăm nghìn dòng).
2. **Kiểm tra độ tập trung nguồn phát (`f_n_nodes`, `f_n_templates`):**
   - `f_n_templates <= 3` nhưng `f_n_logs` cực lớn $\rightarrow$ vòng lặp lỗi (retry loop / tight loop) trên một mẫu log duy nhất.
   - `f_n_nodes` tăng đột biến cùng `f_n_logs` $\rightarrow$ sự kiện đồng loạt trên toàn cụm (restart đồng loạt, sự cố mạng lõi, hoặc job quy mô lớn).
3. **Kiểm tra khoảng trống trước đó (`prev_window_alert` & biểu đồ `log_windows`):**
   - BGL có nhiều khoảng trống mất log > 1 giờ; kiểm tra xem trước cửa sổ này hệ thống có vừa bị gián đoạn truyền log rồi đẩy dồn (log burst sau reconnect) hay không.

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
### 3.1. Truy vấn log thô trên Grafana Loki (LogQL — chuẩn H9)
*(Stream labels chuẩn H9: `source`, `severity`, `component`; trường `node`, `message` nằm trong JSON line).*

Xem tốc độ sinh log theo từng mức `severity` trong 30 phút quanh sự cố:
```logql
sum by (severity) (count_over_time({source="bgl"}[5m]))
```
Tìm Top-5 `component` phát sinh bão log lớn nhất trong cửa sổ 5 phút:
```logql
topk(5, sum by (component) (count_over_time({source="bgl"}[5m])))
```
Tìm Top-5 `node` gây bão log (trích từ JSON line):
```logql
topk(5, sum by (node) (count_over_time({source="bgl"} | json [5m])))
```

### 3.2. Truy vấn đối chiếu baseline trên PostgreSQL
```sql
SELECT window_start_utc, n_logs, n_info, n_error, n_fatal, n_nodes
FROM log_windows
WHERE epoch BETWEEN <ts_epoch - 1800> AND <ts_epoch + 900>
ORDER BY epoch ASC;
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
| Tỷ lệ lỗi | Số template (`f_n_templates`) | Phạm vi (`f_n_nodes`) | Nguyên nhân gốc khả dĩ | Xếp loại |
|---|---|---|---|---|
| Cao (`FATAL`/`ERROR` > 20%) | Thấp (1–3) | 1 – 512 | Bão lỗi phần cứng / Kernel lặp vô hạn (`KERNDTLB`, `KERNSTOR`) | `TRUE_POSITIVE` (Kết hợp PB-001) |
| Thấp (`INFO` > 95%) | Rất thấp (1–2) | 1 – 5 | Tiến trình kẹt vòng lặp ghi log `INFO` hoặc `generating <CORE>` quá mức | `TRUE_POSITIVE` (Cần kiểm soát dung lượng log) |
| Thấp (`INFO` > 95%) | Trung bình | Rất rộng | Bảo trì hệ thống, khởi động cụm hoặc chạy job định kỳ quy mô lớn | `BENIGN` |
| Bất kỳ | Bất kỳ | Rộng | Gián đoạn collector/mạng trước đó khiến log bị đệm và đổ dồn 1 lúc | `FALSE_POSITIVE` / Lỗi pipeline thu thập |

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
1. **Bảo vệ hạ tầng thu thập log (Loki / Pipeline):**
   - Nếu tốc độ log quá cao đe dọa tràn ổ đĩa hoặc nghẽn Loki/PostgreSQL: bật cơ chế rate-limiting / sampling tạm thời cho nguồn phát đang gây bão.
2. **Xử lý tại nguồn phát:**
   - Nếu là bão lỗi `FATAL`/`ERROR`: thực hiện quy trình cô lập node theo **PB-001**.
   - Nếu là tiến trình lặp log `INFO` vô hạn: xác định PID/component gây lặp và khởi động lại dịch vụ.
   - Nếu là log đổ dồn sau mất kết nối: kiểm tra độ ổn định kết nối mạng giữa agent thu thập và Loki.
3. **Kiểm chứng sau xử lý:**
   - Xác nhận Z-score trên các cửa sổ 5 phút kế tiếp giảm về dưới ngưỡng `3.0` trên Grafana Dashboard 1.

## 6. Đường leo thang sự cố (Escalation Path)
- **L1 (Kỹ sư trực NOC):** Xác định Top-5 `component`/`node` gây bão trên Loki và phân biệt bão lỗi thật vs tải hợp lệ.
- **L2 (Kỹ sư Hạ tầng / Observability):** Leo thang khi `z >= 5.0` kéo dài > 10 phút, hoặc có dấu hiệu nghẽn tài nguyên Loki/Disk, hoặc kèm lỗi mạng diện rộng.
- **L3 (Kỹ sư Ứng dụng / Hệ thống lõi):** Leo thang khi cần can thiệp mã nguồn/cấu hình logging của tiến trình gây bão.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Gửi phản hồi qua `PATCH /alerts/{alert_id}/feedback`:
- `TRUE_POSITIVE`: Bão lỗi thật hoặc vòng lặp log bất thường cần xử lý.
- `BENIGN`: Hoạt động hợp lệ (batch job, bảo trì theo lịch) — ghi rõ khung giờ để cân nhắc loại trừ.
- `FALSE_POSITIVE`: Ngưỡng Z-score chưa phù hợp với biến động lưu lượng bình thường.

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
- Tham chiếu: `config/detection.yaml` (mục `zscore`), `docs/severity_rules.md`, `docs/loki_logql.md` (nhánh `feat/h9-loki-push`), `reports/parser/bgl_episodes_quality.txt`.
- `v1.0.0` (28/11/2026): Soạn thảo bản v1 chuẩn NOC/SOC cho Task K10.2.
- `v1.0.1` (04/12/2026): Đồng bộ cú pháp LogQL theo 3 nhãn thực tế của H9 (`source`, `severity`, `component`) và lọc `node` qua `| json`.
