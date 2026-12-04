---
playbook_id: "PB-001"
title: "Xử lý lỗi nghiêm trọng FATAL & Sự cố phần cứng/Kernel"
version: "1.0.1"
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

# [PB-001] XỬ LÝ LỖI NGHIÊM TRỌNG FATAL & SỰ CỐ PHẦN CỨNG / KERNEL

## 1. Tổng quan & Điều kiện kích hoạt (Trigger)
- **Detector phụ trách:** Tầng 1 — Luật nghiệp vụ (`Rule_FATAL`, phiên bản `rule_v1.0` trong `config/detection.yaml`).
- **Loại cảnh báo (`alert_type`):**
  - `RULE_FATAL_LOG`: Cửa sổ 5 phút có `f_sev_FATAL >= 1` (`fatal_min_count = 1`).
  - `RULE_ERROR_SPIKE`: Cửa sổ 5 phút có `f_sev_ERROR >= 50` (`error_spike_threshold = 50`).
- **Quy tắc Severity & Leo thang (`config/severity_rules.yaml`):**
  - `MEDIUM (2)`: Lỗi FATAL đơn lẻ (`1 <= f_sev_FATAL < 100`).
  - `HIGH (3)`: Mật độ FATAL cao (`100 <= f_sev_FATAL < 1000`) hoặc ERROR vượt $\ge 2\times$ ngưỡng.
  - `CRITICAL (4)`: Bão FATAL (`f_sev_FATAL >= 1000`), HOẶC kích hoạt đồng thời với `Isolation_Forest`, HOẶC kéo dài liên tiếp $\ge 3$ cửa sổ (> 10 phút).

## 2. Đánh giá nhanh 2 phút đầu (Triage)
Đọc lần lượt 4 chỉ số trong khối `evidence` JSON:
1. **Phạm vi tác động (`evidence.features.f_n_nodes`):**
   - `f_n_nodes == 1`: Lỗi cục bộ trên 1 compute/IO node đơn lẻ.
   - `f_n_nodes >= 10`: Nguy cơ sự cố lan rộng theo rack/midplane/mạng kết nối (VD: sự cố `KERNSTOR` hoặc `KERNDTLB` trên 512 node của BGL).
2. **Mức độ nghiêm trọng & Chuỗi lặp (`evidence.deduplication`):**
   - Kiểm tra `occurrence_count` và `duration_sec`. Nếu `duration_sec > 600` (kéo dài > 10 phút) $\rightarrow$ xác nhận sự cố đang diễn tiến, không phải xung nhiễu đơn lẻ.
3. **Bối cảnh mẫu log & thành phần (`evidence.context`):**
   - Xem `top_components` (`KERNEL`, `APP`, `LINKCARD`, `MMCS`) và `top_templates` để phân nhóm lỗi ngay (bảng Mục 4).
4. **Xác nhận chéo đa tầng (`evidence.context.corroborating_detectors`):**
   - Nếu có mặt `Isolation_Forest` hoặc `Baseline_ZScore` $\rightarrow$ độ tin cậy sự cố rất cao, ưu tiên xử lý ngay.

## 3. Lệnh truy vấn điều tra (LogQL & SQL)
### 3.1. Truy vấn log thô trên Grafana Loki (LogQL — chuẩn H9)
*(Stream labels chuẩn H9: `source`, `severity`, `component`; trường `node`, `line_no`, `message` nằm trong JSON line).*

Xem toàn bộ dòng log `FATAL` / `FAILURE` trong cửa sổ sự cố (mở rộng ±5 phút quanh `ts_utc`):
```logql
{source="bgl", severity=~"FATAL|FAILURE"}
```
Lọc nhanh các mẫu lỗi Kernel / Panic / Control stream điển hình:
```logql
{source="bgl", severity="FATAL"} |~ "(data TLB error|data storage interrupt|rts panic|machine check|ciod: failed)"
```
Đếm tần suất lỗi `FATAL` theo `component` trong 15 phút gần nhất:
```logql
topk(5, sum by (component) (count_over_time({source="bgl", severity="FATAL"}[15m])))
```
Lọc log của một `node` nghi vấn cụ thể (lấy từ `evidence.context.top_nodes`):
```logql
{source="bgl", severity="FATAL"} | json | node="<NODE_ID>"
```

### 3.2. Truy vấn chuỗi thời gian trên PostgreSQL
```sql
SELECT window_start_utc, n_logs, n_fatal, n_error, n_nodes, n_components
FROM log_windows
WHERE epoch BETWEEN <ts_epoch - 900> AND <ts_epoch + 900>
ORDER BY epoch ASC;
```

## 4. Ma trận phân tích nguyên nhân gốc (Root Cause Matrix)
| Nhóm mẫu log thực tế (BGL) | Component | Phạm vi (`f_n_nodes`) | Nguyên nhân gốc khả dĩ | Hành động ưu tiên |
|---|---|---|---|---|
| `data TLB error interrupt` (`KERNDTLB`) | `KERNEL` | 1 – 512 | Lỗi bộ nhớ đệm TLB / lỗi ứng dụng truy cập vùng nhớ sai lặp hàng loạt | Kiểm tra job đang chạy & cô lập node lỗi |
| `data storage interrupt` (`KERNSTOR`) | `KERNEL` | 10 – 512 | Lỗi truy cập bộ nhớ/storage diện rộng trên midplane | Kiểm tra trạng thái RAM/storage & leo thang L2 |
| `machine check ...` (`KERNMC`) | `KERNEL` | 1 – 10 | Lỗi phần cứng vật lý (CPU, L2/L3 cache parity, DDR) | Đánh dấu node bảo trì, kiểm tra phần cứng |
| `rts panic! - stopping execution` (`KERNRTSP`) | `KERNEL` | 1 – 50 | Kernel runtime dừng đột ngột do lỗi không phục hồi được | Thu thập core dump & khởi động lại node |
| `ciod: failed to read message prefix ...` (`APPSEV`/`APPREAD`) | `APP` | 1 – 512 | Đứt kết nối socket control stream giữa I/O node và compute node | Kiểm tra kết nối mạng nội bộ & daemon `ciod` |
| `LINKCARD` / `LINKDISC` / `Node card is not fully functional` | `LINKCARD` / `HARDWARE` | 1 – 64 | Lỗi card liên kết quang/mạng hoặc nguồn cấp node card | Kiểm tra tầng vật lý (link/port/nguồn) |

## 5. Hành động cô lập & Khắc phục (Mitigation & Remediation)
1. **Cô lập tức thời (Containment):**
   - Nếu lỗi tập trung ở 1–2 node (`f_n_nodes <= 2`): đưa node vào trạng thái *drain/maintenance* để ngăn cấp phát tiến trình mới.
   - Nếu là bão lỗi `ciod` / `LINKCARD` diện rộng: kiểm tra switch/link kết nối midplane trước khi khởi động lại hàng loạt.
2. **Khắc phục triệt để (Remediation):**
   - Lưu trích xuất log thô từ Loki làm hồ sơ sự cố trước khi reboot node.
   - Với lỗi `KERNMC` / `ddr errors` tái diễn: tạo ticket thay thế thanh RAM / node card vật lý.
   - Với lỗi `APPSEV` / `KERNDTLB` do job người dùng: phối hợp đội ứng dụng dừng job gây lỗi.
3. **Kiểm chứng sau xử lý (Verification):**
   - Theo dõi ít nhất **3 cửa sổ 5 phút liên tiếp (15 phút)** trên Grafana Dashboard 1: xác nhận `f_sev_FATAL == 0` và không còn cảnh báo lặp.

## 6. Đường leo thang sự cố (Escalation Path)
- **L1 (Kỹ sư trực NOC):** Thực hiện Triage trong 5 phút (CRITICAL) / 15 phút (HIGH), xác định `component` đứng đầu trên Loki và lọc theo `node` (`| json | node="<NODE_ID>"`) cùng cụm từ khóa từ `evidence.context.top_templates` (`|= "<CUM_TU_KHOA>"`).
- **L2 (Kỹ sư Hệ thống / Mạng lõi):** Leo thang ngay khi `f_n_nodes >= 10`, hoặc lỗi kéo dài > 10 phút (`duration_sec > 600`), hoặc liên quan `LINKCARD` / `KERNSTOR`.
- **L3 / Vendor Phần cứng:** Leo thang khi lỗi `KERNMC` / `PGOOD IS NOT ASSERTED` / `ddr excessive soft failures` lặp lại sau khi khởi động lại.

## 7. Đóng sự cố & Phản hồi vận hành (Operator Feedback)
Gọi API `PATCH /alerts/{alert_id}/feedback` sau khi xử lý xong:
```json
{
  "status": "RESOLVED",
  "operator_label": "TRUE_POSITIVE",
  "operator_note": "Đã cô lập node lỗi data TLB error interrupt và chuyển L2 kiểm tra RAM"
}
```
*(Gắn `FALSE_POSITIVE` nếu dòng FATAL thực tế chỉ là log thông tin cấu hình/diagnostic không ảnh hưởng dịch vụ, giúp đội AIOps tinh chỉnh danh sách loại trừ).*

## 8. Tài liệu tham chiếu & Lịch sử thay đổi
- Tham chiếu: `docs/alert_schema.md`, `docs/evidence_schema.md`, `docs/loki_logql.md` (nhánh `feat/h9-loki-push`), `config/detection.yaml`, `reports/parser/bgl_parsed_quality.txt`.
- `v1.0.0` (28/11/2026): Soạn thảo bản v1 chuẩn NOC/SOC cho Task K10.1.
- `v1.0.1` (04/12/2026): Đồng bộ cú pháp LogQL theo 3 nhãn thực tế của H9 (`source`, `severity`, `component`) và lọc `node` qua `| json`.
