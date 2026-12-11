---
playbook_id: "PB-003"
title: "Xử lý mẫu log mới chưa từng thấy hoặc mẫu log hiếm (Drain3 Drift)"
version: "1.0.1"
status: "ACTIVE"
owner: "NOC / AIOps Team N3.10"
sources: ["bgl"]
alert_types: ["NEW_TEMPLATE", "RARE_TEMPLATE_BURST"]
default_severity: "MEDIUM"
sla_minutes:
  CRITICAL: 5
  HIGH: 15
  MEDIUM: 60
  LOW: 240
---

# [PB-003] XỬ LÝ MẪU LOG MỚI HOẶC MẪU LOG HIẾM (DRAIN3 TEMPLATE DRIFT)

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
- **Detector phụ trách:** Tầng 1 + Drain3 (`LogTemplateExtractor` phiên bản `drain3_v1.0` ở chế độ khóa từ điển `inference_only=True` — Huy H3–H4 & Phước P2).
- **Loại cảnh báo (`alert_type`):**
  - `NEW_TEMPLATE`: Cửa sổ 5 phút xuất hiện dòng log không khớp bất kỳ cụm nào đã học trên tập Train (`template_id == -1`, `f_n_new_tpl_lines >= 1`).
  - `RARE_TEMPLATE_BURST`: Mẫu log hiếm (số lần xuất hiện trên tập Train `< 10` theo `rare_template_train_max = 10`) bùng phát `f_n_rare_tpl_lines >= 10` dòng trong 1 cửa sổ 5 phút.
- **Quy tắc Severity & Leo thang (`config/severity_rules.yaml`):**
  - `LOW (1)`: `NEW_TEMPLATE` với `< 5` dòng.
  - `MEDIUM (2)`: `NEW_TEMPLATE` từ `5..50` dòng, hoặc `RARE_TEMPLATE_BURST` `< 50` dòng.
  - `HIGH (3)`: `NEW_TEMPLATE` `> 50` dòng, hoặc `RARE_TEMPLATE_BURST` `>= 50` dòng.
  - `CRITICAL (4)`: `RARE_TEMPLATE_BURST >= 500` dòng, HOẶC đi kèm `Isolation_Forest` + `FATAL`, HOẶC kéo dài `> 10 phút`.

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Đọc `evidence` để phân loại nhanh vào 1 trong 3 kịch bản kinh điển của Template Drift:
1. **Kiểm tra mức `severity` đi kèm của các dòng mẫu mới/hiếm (`evidence.features`):**
   - Nếu `f_sev_FATAL > 0` hoặc `f_sev_ERROR > 0` cùng lúc với `f_n_new_tpl_lines > 0` $\rightarrow$ **Lỗi mới chưa từng gặp trong lịch sử vận hành** (VD thực tế trên BGL: `machine check interrupt (bit=0x06): L3 major internal error` hoặc `Node card is not fully functional`).
2. **Đọc nội dung mẫu log trong `evidence.context.top_templates` (hoặc mở Loki):**
   - Nếu nội dung giống một mẫu đã có nhưng chứa đường dẫn, tham số hoặc mã lỗi mới (VD: `ciod: LOGIN chdir(/home/...) failed: Permission denied`) $\rightarrow$ kiểm tra xem có phải **thay đổi cấu hình / triển khai phần mềm mới** hoặc **thiếu regex masking** trong `config/drain3.ini`.
3. **Kiểm tra quy mô (`f_n_new_tpl_lines`, `f_n_nodes`):**
   - Chỉ 1–2 dòng lẻ tẻ trên 1 node $\rightarrow$ ưu tiên thấp, ghi nhận theo dõi.
   - Bùng phát > 50 dòng trên nhiều node $\rightarrow$ cảnh báo sớm cho một sự cố kiểu mới (Zero-day fault).

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
### 3.1. Truy vấn chính xác các dòng mẫu log mới/hiếm trên Grafana Loki (LogQL — chuẩn H9)
*(Lưu ý H9: Loki dùng 3 stream labels `source`, `severity`, `component` để tránh high-cardinality; ở bản H9 hiện tại chưa gắn `template_id`, kỹ sư lọc trực tiếp theo từ khóa mẫu log từ `evidence.context.top_templates` hoặc theo `component`/`node`).*

Lọc các dòng khớp chuỗi mẫu log mới/hiếm (lấy cụm từ khóa cố định từ `evidence.context.top_templates`):
```logql
{source="bgl"} |= "<CUM_TU_KHOA_MAU_LOG>"
```
Lọc theo `component` thực tế (lấy từ `evidence.context.top_components`, hoặc bỏ nhãn `component` để tìm trên toàn bộ nguồn `bgl`) và `node` bị ảnh hưởng trong cửa sổ 5 phút:
```logql
{source="bgl", component="<COMPONENT>"} | json | node="<NODE_ID>"
```
Thống kê phân bố `severity` theo `component` cho chính cụm mẫu log đang điều tra trong 15 phút:
```logql
sum by (severity, component) (count_over_time({source="bgl"} |= "<CUM_TU_KHOA_MAU_LOG>" [15m]))
```
*(Giai đoạn tích hợp pipeline Tuần 7 — khi `template_id` được bổ sung vào JSON line, không làm stream label — có thể lọc trực tiếp bằng: `{source="bgl"} | json | template_id="-1"`).*

### 3.2. Kiểm tra lịch sử cảnh báo cùng loại trên PostgreSQL
```sql
SELECT ts_utc, severity, score, title, evidence->'context'->'top_templates' AS templates
FROM alerts
WHERE source = 'bgl' AND alert_type IN ('NEW_TEMPLATE', 'RARE_TEMPLATE_BURST')
ORDER BY ts_epoch DESC
LIMIT 20;
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
| Đặc điểm nội dung log mới/hiếm | Mức severity đi kèm | Nguyên nhân gốc khả dĩ | Hướng xử lý |
|---|---|---|---|
| Chứa từ khóa `machine check`, `L2/L3 parity`, `Node card is not fully functional`, `PGOOD` | `FATAL` / `ERROR` | **Sự cố phần cứng/hệ thống mới chưa có trong tập Train** | Xử lý khẩn như sự cố thật (kết hợp PB-001) |
| Chứa `Permission denied`, `No such file`, cấu trúc log ứng dụng mới | `WARNING` / `INFO` / `FATAL` | Triển khai phiên bản phần mềm / cấu hình mới hoặc thao tác người dùng | Xác minh lịch phát hành (Change Management) |
| Nội dung gần giống mẫu cũ nhưng khác số/IP/đường dẫn chưa được che | `INFO` | **Drift do thiếu luật masking** trong `config/drain3.ini` | Ghi nhận cập nhật regex masking ở đợt tái huấn luyện tiếp theo |
| Mẫu hiếm xuất hiện rải rác sau khi khởi động lại dịch vụ (`mmcs_db_server`, `ciodb restarted`) | `INFO` | Sự kiện khởi động / tái đồng bộ hiếm gặp nhưng hợp lệ | Xác nhận `BENIGN` nếu trùng lịch bảo trì |

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
1. **Nếu là sự cố mới thật (kèm `FATAL`/`ERROR`):**
   - Thực hiện cô lập node bị ảnh hưởng theo quy trình **PB-001**.
   - Lưu mẫu log mới vào thư viện sự cố để bổ sung luật nghiệp vụ cho đợt đóng băng cấu hình kế tiếp.
2. **Nếu là thay đổi phần mềm / bảo trì hợp lệ:**
   - Xác nhận với đội triển khai (Change Request). Không can thiệp vào hệ thống đang chạy.
3. **Nếu là lỗi tách mẫu của Drain3 (False Positive):**
   - Tuyệt đối **không mở khóa từ điển Drain3 trực tiếp trên production** (giữ nguyên tắc `inference_only=True`).
   - Ghi nhận mẫu log vào issue bảo trì để tinh chỉnh `[MASKING]` hoặc `sim_th` trong `config/drain3.ini` ở chu kỳ re-train định kỳ.

## 6. Đường leo thang sự cố (Escalation Path)
- **L1 (Kỹ sư trực NOC):** Mở Loki lọc nội dung log theo cụm từ khóa mẫu từ `evidence.context.top_templates` (hoặc `| json | template_id="-1"` khi tích hợp Tuần 7), đối chiếu lịch bảo trì/deploy.
- **L2 (Kỹ sư Hệ thống / Mạng):** Leo thang khi mẫu log mới báo lỗi phần cứng/mạng hoặc ảnh hưởng nhiều node (`f_n_nodes >= 5`).
- **Đội AIOps / ML (Huy & Kiệt):** Chuyển ticket khi xác định nguyên nhân là Drain3 masking drift cần cập nhật `drain3.ini`.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Cập nhật qua `PATCH /alerts/{alert_id}/feedback`:
- `TRUE_POSITIVE`: Phát hiện thành công lỗi mới hoặc lỗi hiếm có tác động thật.
- `BENIGN`: Log mới sinh ra do nâng cấp phần mềm / bảo trì hợp lệ.
- `FALSE_POSITIVE`: Drain3 tách nhầm template do biến động chuỗi chưa được mask.

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
- Tham chiếu: `config/drain3.ini`, `src/templates/log_template_extractor.py`, `docs/loki_logql.md` (nhánh `feat/h9-loki-push`), `reports/drain3/drain3_trial_200k.txt`, `reports/features/h5_templates.csv`.
- `v1.0.0` (28/11/2026): Soạn thảo bản v1 chuẩn NOC/SOC cho Task K10.3.
- `v1.0.1` (04/12/2026): Đồng bộ cú pháp LogQL theo 3 nhãn thực tế của H9 (`source`, `severity`, `component`) và ghi chú hướng tích hợp trường JSON `template_id` ở Tuần 7.
