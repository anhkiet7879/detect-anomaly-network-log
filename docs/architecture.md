# KIẾN TRÚC HỆ THỐNG VÀ LUỒNG DỮ LIỆU ĐẦU–CUỐI (SYSTEM ARCHITECTURE & ADR)
**Mã Task:** K4 (P0) — Leader & Architect  
**Đề tài:** N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng  
**Đơn vị:** HKDN UTH – VNPT NET  
**Ngày phê duyệt:** 20/11/2026  
**Trạng thái:** ✅ ĐÃ DUYỆT (Chốt stack công nghệ cho toàn nhóm)

---

## 1. Tổng quan Kiến trúc Hệ thống

Hệ thống được thiết kế theo kiến trúc **Microservices dạng Modular Pipeline** triển khai cục bộ qua **Docker Compose** trên máy trạm (8–16 GB RAM), phục vụ giám sát và phát hiện bất thường tự động theo định hướng **AIOps & Observability**.

Hệ thống bao gồm 4 khối chức năng chính:
1. **Data Ingestion & Ingestion Pipeline:** Tiếp nhận log/metric từ đa nguồn (BGL, OpenSSH, TelecomTS), chuẩn hóa theo **Common Log Schema 12 trường (K2)**.
2. **Template Mining & Feature Extraction:** Phân tích cú pháp mẫu log động bằng **Drain3** (với cơ chế *Reset State* chống rò rỉ), tổng hợp cửa sổ thời gian 5 phút (*5-minute tumbling windows*) sinh bộ đặc trưng A (thống kê phân phối) và bộ đặc trưng B (tần suất template).
3. **Multi-layer Anomaly Detection Core:** 3 tầng phát hiện bổ trợ nhau:
   - **Tầng 1 - Luật nghiệp vụ (Rule-based):** Bắt lỗi nghiêm trọng tức thời (FATAL, panic) và mẫu log hiếm/mới lạ.
   - **Tầng 2 - Baseline thống kê (Z-score / MAD):** Phát hiện bão log, tăng đột biến tần suất lưu lượng trong cửa sổ 5 phút.
   - **Tầng 3 - Máy học không giám sát (Isolation Forest):** Phát hiện bất thường tương quan đa chiều trong không gian đặc trưng.
4. **Alert Engine, Observability & Visual UI:**
   - **Alert Factory & Deduplication (K5–K7):** Chuẩn hóa cảnh báo theo **Alert Schema 16 trường (K3)**, gộp cảnh báo lặp, trích xuất bằng chứng giải thích (**Evidence**) và gán mã hướng dẫn điều tra (**Playbook PB-001..PB-004**).
   - **Lưu trữ & Truy vấn:** **PostgreSQL** lưu bảng `alerts` & `log_windows`; **Grafana Loki** lưu log thô đã chuẩn hóa hỗ trợ truy vấn LogQL tốc độ cao.
   - **Trực quan hóa:** **Grafana** (3 Dashboard chuyên dụng) và **FastAPI Backend Service**.

---

## 2. Sơ đồ Kiến trúc & Luồng dữ liệu Đầu–Cuối (End-to-End Pipeline)

```mermaid
flowchart TD
    subgraph DataSources["1. TẦNG NGUỒN DỮ LIỆU & ĐIỂM VÀO"]
        D1["Log Hệ thống BGL (PoC hiện tại)<br/>BGL.log (~4,74M dòng) / CSV chuẩn"]
        D2["Nguồn mở rộng sau giữa kỳ (PR #101, #128)<br/>OpenSSH (SSH.log) | TelecomTS (KPI CSV)"]
        CLI["CLI Pipeline<br/>scripts/run_pipeline.py<br/>(fit-bundle / run --strict-config)"]
        ING["FastAPI POST /ingest<br/>Kiểm tra 409 → JobStore (RAM)<br/>trả 202 QUEUED (BackgroundTasks)"]
    end

    subgraph ParsingLayer["2. TẦNG CHUẨN HÓA, BUNDLE & ĐẶC TRƯNG"]
        P1["Parser Streaming BGL<br/>(bgl_parse_v2.py)"]
        Q["File Cách ly<br/>(*_quarantine.txt)"]
        CLS[("Common Log Schema 12 Cột<br/>ts_epoch, source, node, component,<br/>severity_norm, message, ...")]
        BUNDLE[("Frozen Model Bundle<br/>models/bgl (fit-bundle trên Train sạch)<br/>Drain3 state + Z-score + IF + manifest")]
        D3M["LogTemplateExtractor (Drain3)<br/>Reset State mỗi fold Train<br/>Khóa từ điển khi Inference"]
        FE["Trích xuất Cửa sổ 5 Phút<br/>(window_features.py)<br/>Bộ A (Thống kê) + Bộ B (Drain3)"]
    end

    subgraph DetectionLayer["3. TẦNG PHÁT HIỆN ĐA TẦNG (5 DETECTOR)"]
        DET1["Tầng 1: Luật Nghiệp Vụ<br/>Rule_FATAL, Rule_NewTemplate,<br/>Rule_RareTemplate"]
        DET2["Tầng 2: Baseline Thống Kê<br/>Baseline_ZScore (median/MAD,<br/>tăng vọt số log cửa sổ 5m)"]
        DET3["Tầng 3: Machine Learning<br/>Isolation_Forest (đa chiều,<br/>score_quantile=0.99)"]
    end

    subgraph AlertEngineLayer["4. ALERT ENGINE, DEDUP & ĐIỀU PHỐI GHI"]
        AF["Alert Factory (alert_factory.py)<br/>Alert Schema 16 trường + Severity"]
        DEDUP["Deduplication (dedup.py)<br/>Sliding Window 15m + UUIDv5"]
        EVI["Evidence & PlaybookLoader<br/>Top đặc trưng lệch + PB-001..PB-004"]
        GATE["Kiểm tra Overlap & Ghi theo tùy chọn<br/>(bgl_pipeline.py / pg_alerts.py)"]
    end

    subgraph StorageObservability["5. LƯU TRỮ KÉP, API & TRỰC QUAN HÓA"]
        PG[("PostgreSQL 16<br/>Bảng 'alerts' & 'log_windows'<br/>(ON CONFLICT DO NOTHING)")]
        LOKI[("Grafana Loki 2.9.2<br/>Lưu trữ log thô + Nhãn<br/>(source, severity, component)")]
        API["FastAPI Backend (:8000)<br/>/health, /alerts, /alerts/{id}, /feedback"]
        G1["Grafana P6 & P7 (:3000)<br/>Tổng quan & Chi tiết Cảnh báo<br/>(SQL role chỉ đọc p7_grafana)"]
        G3["Grafana P8 & Loki Explore<br/>Tìm kiếm & Khám phá LogQL"]
    end

    %% Luồng kết nối
    D1 --> CLI & ING
    D2 -.->|"Giai đoạn sau"| CLI
    CLI -->|"fit-bundle"| BUNDLE
    CLI -->|"run"| P1
    ING -->|"run_bgl_pipeline"| P1

    P1 -.->|"Dòng lỗi"| Q
    P1 --> CLS
    BUNDLE -->|"Nạp state & ngưỡng"| D3M & DET1 & DET2 & DET3
    CLS --> D3M --> FE
    CLS --> FE

    FE --> DET1 & DET2 & DET3
    FE --> GATE
    DET1 & DET2 & DET3 --> AF --> DEDUP --> EVI --> GATE

    GATE -->|"1. Commit cửa sổ & cảnh báo"| PG
    GATE -.->|"2. Push log sau commit PG"| LOKI

    PG -->|"SQL chỉ đọc p7_grafana"| G1
    LOKI -->|"LogQL"| G3
    G1 -.->|"Drill-down alert_loki_bounds"| G3
    API -->|"Đọc alerts & ghi feedback"| PG
    API -->|"Kiểm tra readiness"| LOKI
```

> **Ghi chú đồng bộ:** Sơ đồ 5 tầng trên đã được đồng bộ với mã nguồn thực tế tại tag `bgl-freeze-v1.0` (xem thêm [`docs/system_analysis_and_design.md` §3.1](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/system_analysis_and_design.md)); các nguồn `OpenSSH` và `TelecomTS` (PR `#101`, `#128`) là phần mở rộng sau bảo vệ giữa kỳ.

---

## 3. Kiến trúc Hạ tầng Docker Compose (Tech Stack)

Toàn bộ hệ thống được container hóa qua `docker-compose.yml`, kiểm soát tài nguyên để chạy mượt mà trên môi trường máy trạm cá nhân:

| Dịch vụ (Service) | Công nghệ / Image | Cổng (Port) | Vai trò & Trách nhiệm chính | Phụ trách |
|---|---|:---:|---|---|
| **Database** | `postgres:16-alpine` | `5432` | Lưu trữ cấu trúc bảng `alerts` (khớp Alert Schema) và `log_windows` (chuỗi số liệu vẽ biểu đồ timeline). | Phước (P5) |
| **Log Store** | `grafana/loki:2.9.2` | `3100` | Lưu trữ log thô đã chuẩn hóa, đánh index theo label (`source`, `severity`, `component`), hỗ trợ LogQL. | Huy (H9) |
| **Visualization** | `grafana/grafana:11.5.2` | `3000` | Giao diện quan sát 3 Dashboard, cấu hình tự động provision Datasource (PostgreSQL + Loki). | Phước (P6–P8) |
| **Backend API** | `FastAPI (Python 3.10/3.14)` | `8000` | Cung cấp RESTful API nạp log (`/ingest`), truy vấn danh sách alert (`/alerts`), trả bằng chứng và playbook (`/alerts/{id}`). | Huy (H10–H11) |

---

## 4. Các Quyết định Kiến trúc Cốt lõi (Architecture Decision Records - ADR)

### ADR-01: Kiến trúc Lưu trữ Kép (Polyglot Persistence: Loki + PostgreSQL)
* **Bối cảnh:** Log hệ thống mạng có dung lượng rất lớn (BGL hàng triệu dòng), trong khi cảnh báo cần truy vấn quan hệ có cấu trúc (bộ lọc thời gian, mức độ nghiêm trọng, phân trang, liên kết khóa ngoại).
* **Quyết định:** 
  - Dùng **Grafana Loki** để lưu trữ log text: Loki không đánh index toàn bộ văn bản mà chỉ đánh index nhãn metadata (`source`, `severity`, `component`), dung lượng nén cực nhỏ và tốc độ ghi log nhanh.
  - Dùng **PostgreSQL** để lưu bảng cảnh báo `alerts` và chuỗi chỉ số `log_windows`: Cho phép truy vấn SQL nhanh, dễ liên kết với Dashboard Grafana.
* **Hệ quả:** Tách biệt rõ ràng giữa lưu trữ dữ liệu thô và dữ liệu phân tích cảnh báo, tránh phình to cơ sở dữ liệu quan hệ.

### ADR-02: Phân tách Cửa sổ 5 Phút (5-Minute Tumbling Windows) cho Feature Engineering
* **Bối cảnh:** Dòng log xuất hiện không đều (có lúc hàng nghìn log/giây khi có sự cố, có lúc không có log nào suốt vài chục phút). Không thể đưa trực tiếp từng dòng log vào mô hình học máy.
* **Quyết định:** Áp dụng cửa sổ thời gian cố định **5 phút (300 giây)**. Tổng hợp các đặc trưng tổng số log, phân bố severity, và vector phân bố template Drain3 trong cửa sổ đó.
* **Hệ quả:** Chuẩn hóa bài toán phát hiện bất thường về dạng dữ liệu chuỗi thời gian đa chiều (multivariate time-series); đồng bộ được chu kỳ phát hiện giữa cả 3 detector.

### ADR-03: Nguyên tắc Cách ly Trạng thái (State Isolation & Zero Data Leakage)
* **Bối cảnh:** Cây tiền tố của Drain3 và các thuật toán học máy (Isolation Forest, Z-score) có thể cập nhật trạng thái khi gặp dữ liệu mới. Nếu tiếp tục học trên tập kiểm thử (Test), kết quả đánh giá sẽ bị sai lệch (nhìn trộm dữ liệu tương lai).
* **Quyết định:**
  - Bắt buộc khoảng đệm an toàn `buffer_gap_mins = 60` giữa Train và Test.
  - Ở mỗi fold/scenario, Drain3 và mô hình học máy **bắt buộc Reset State hoàn toàn** trên `train_df`. Khi sang pha `predict(test_df)`, Drain3 chuyển sang chế độ `inference_only = True` (khóa từ điển, không sinh cluster mới). Mọi template lạ chưa từng gặp trong tập Train đều bị gán `template_id = -1` và tính vào đặc trưng `f_n_new_tpl_lines`.
* **Hệ quả:** Đảm bảo tính khách quan tuyệt đối cho các công bố khoa học và báo cáo doanh nghiệp.

### ADR-04: Alert Deduplication bằng Cơ chế Sliding Time-Window
* **Bối cảnh:** Khi xảy ra sự cố mạng (ví dụ đứt cáp hoặc sập node mạng), hàng loạt cửa sổ liên tiếp sẽ liên tục kích hoạt cảnh báo, gây ra "bão cảnh báo" làm tê liệt đội ngũ kỹ sư NOC/SOC.
* **Quyết định:** Alert Engine sử dụng khóa `dedup_key = "{source}:{detector}:{alert_type}"`. Nếu cùng một loại cảnh báo xảy ra liên tiếp trong vòng 15 phút (mặc định theo `config/detection.yaml`, khớp khoảng tách episode BGL), hệ thống sẽ tự động gộp vào sự cố ban đầu, cập nhật `evidence.deduplication.first_ts_epoch` / `first_ts_utc`, `last_ts_epoch` / `last_ts_utc` và tăng bộ đếm `occurrence_count` thay vì bắn nhiều thông báo mới. Định danh `alert_id` mặc định được sinh tất định dạng UUIDv5 (36 ký tự, namespace `vnpt-net.n310.alert`) từ `"{dedup_key}:{first_ts_epoch}"` để ghi PostgreSQL idempotent qua `ON CONFLICT (alert_id) DO NOTHING` (vẫn hỗ trợ truyền override chuỗi tối đa 64 ký tự cho script seed/test).
* **Hệ quả:** Giảm thiểu cảnh báo rác, giữ cho bảng điều khiển Grafana trực quan và tập trung vào các sự cố trọng yếu.

### Vận hành pipeline BGL theo lô

- `fit-bundle` lưu `rule_thresholds`, `dedup_window_minutes`, `window_sec`, `versions` và `detection_config_sha256` trong `bundle_manifest.json`. Cả `fit-bundle` và `run` đều nhận `--detection-config` để chọn tệp YAML.
- Ngay sau khi nạp bundle, `run` đọc `detection.yaml` một lần và kiểm tra cấu hình trước khi đọc log, ghi tệp cách ly, kết nối PostgreSQL, gửi sang Loki hoặc xuất JSON. Các bước phát hiện và gộp cảnh báo dùng lại cấu hình đã kiểm tra.
- Với Freeze BGL / Official Test, dùng `run --strict-config` để từ chối bundle cũ thiếu thông tin đóng băng hoặc tệp có SHA-256 khác lúc huấn luyện, kể cả khi chỉ định `--detection-config`. Ngay cả khi SHA-256 khớp, `detection.yaml` vẫn phải có mục `rule` hợp lệ và các giá trị `rule_thresholds`, `dedup_window_minutes`, `window_duration_sec` (`window_sec`) và `versions` phải khớp với metadata của bundle. SHA-256 tính trên byte gốc nên đổi CRLF sang LF cũng làm đổi mã băm. Phạm vi băm không gồm `config/severity_rules.yaml`.
- `AlertDeduplicator.deduplicate()` đặt lại trạng thái đầu mỗi lô. Trong PoC, một sự cố kéo dài qua hai file ingest độc lập sẽ tạo hai cảnh báo. Việc gộp xuyên lô dành cho giai đoạn sau PoC.
- Dùng `quarantine_path` riêng cho từng lô hoặc job. `iter_parse_bgl` mở file bằng chế độ `"w"` nên dùng lại đường dẫn sẽ ghi đè các dòng lỗi của lần trước.
- Kiểm tra chồng lấn chỉ truy vấn `public.log_windows` trong PostgreSQL. Nếu bảng này trống, pipeline không phát hiện được log đã có trong Loki.
- Chỉ dùng `--on-overlap allow` để chạy lại toàn bộ lô với đúng file và dải cửa sổ cũ. Pipeline chặn replay nếu số đếm thay đổi, thiếu cửa sổ có log, cắt ngang sự cố đã gộp hoặc làm đổi `alert_id` của cùng sự cố. Khi chạy nối tiếp, đặt `--start-line` tại dòng đầu tiên của cửa sổ mới, theo biên 5 phút mặc định (mốc epoch chia hết cho `window_duration_sec`).
- Khi bật cả hai đích, pipeline commit PostgreSQL trước khi gửi log sang Loki. Nếu bước sau gặp lỗi, đối chiếu `loki_pushed` và `loki_flushed` trước khi chạy lại. Nếu `loki_flushed=True`, bỏ `--push-loki` khi chạy lại.
- Nếu PostgreSQL đã commit và biết chính xác số dòng Loki đã nhận, dùng lệnh sau để gửi tiếp phần còn lại hoặc thử lại bước `flush()`. Giữ nguyên file đầu vào và các giá trị `--start-line`, `--max-lines` của lô bị lỗi nếu đã đặt. Bỏ `--write-pg`.

  ```bash
  python scripts/run_pipeline.py run --log <path> --push-loki --no-overlap-check --loki-skip-pushed <loki_pushed>
  ```

  - `--loki-skip-pushed N` bỏ qua `N` dòng hợp lệ đầu tiên **sau khi** sắp xếp theo `(ts_epoch, line_no)`. Số này khớp 1-1 với `loki_pushed` ngay cả khi có dòng bị cách ly hoặc `ts_epoch` không tăng theo thứ tự trong file. Nếu lần gửi tiếp cũng bị lỗi, cộng số dòng gửi thành công trong lần đó vào `N` cho lần kế tiếp.
  - Nếu `loki_pushed == n_lines_parsed` và `loki_flushed=False` sau khi gửi hết lô, lệnh trên chỉ gọi `flush()` ở bước Loki, không gửi lại dòng nào.
  - Nếu yêu cầu gửi bị hết thời gian chờ, không chắc Loki đã nhận bao nhiêu dòng hoặc Loki trả HTTP 400 `entry too far behind`, làm theo [Bẫy D trong hướng dẫn Loki](loki_logql.md) để xóa và tạo lại riêng volume `loki_data`, rồi nạp lại từ đầu theo thứ tự thời gian. Thao tác này xóa toàn bộ log trong volume đó.

---

## 5. Phân định Trách nhiệm Thực thi Giao diện Kỹ thuật

| Thành phần | Đầu vào | Đầu ra | Người sở hữu |
|---|---|---|---|
| **Common Log Schema** | Log thô (`.log`, `.txt`) | Parquet / CSV 12 trường | Kiệt thiết kế (K2), Huy triển khai (H1, H12) |
| **Drain3 & Windows** | Cột `message` + `ts_epoch` | `w_train.csv`, `w_test.csv` (Bộ A + B) | Huy (H3–H5) |
| **Detectors Interface** | `train_df`, `test_df` | `(y_pred, anomaly_scores)` | Huy (IF H7), Phước (Rule P1, Z-score P3) |
| **Alert Engine & Playbook**| Điểm bất thường từ Detectors | `alerts` record (JSON 16 trường) | Kiệt (K3, K5–K10) |
| **DB & Dashboards** | Alert record + Log thô | PostgreSQL tables + Grafana Panels | Phước (P5–P8, P9) |
| **Independent Testing** | Toàn bộ hệ thống | Báo cáo kiểm thử, Precision/Recall/F1/MCC | Khang (T1–T6) |

> **Ghi chú chuẩn hóa Hợp đồng Detectors Interface (Dòng 137):**
> - **Chiều điểm số (`anomaly_scores`):** Quy ước thống nhất toàn hệ thống là **điểm càng cao càng bất thường** (với Isolation Forest: `score = -score_samples()`, không coi là xác suất).
> - **Ngưỡng quyết định (`threshold`):** Lấy theo giá trị phân vị 99% (quantile 0.99) của `score` trên tập `train_df`.
> - **Phân loại nhãn cảnh báo (`alert_type`):**
>   - Nếu đặc trưng lệch nhất nằm trong nhóm template (`f_n_new_tpl_lines`, `f_n_rare_tpl_lines`, `f_tpl_*`) $\rightarrow$ gán `IF_TEMPLATE_DRIFT`.
>   - Ngược lại (lệch về tổng log, node, severity...) $\rightarrow$ gán `IF_MULTIVARIATE`.
> - **Cấu trúc Evidence:** Trả về top 3 đặc trưng có độ lệch chuẩn (z-score) lớn nhất so với phân phối tập Train: `{"name", "value", "train_mean", "train_std", "z"}`.
