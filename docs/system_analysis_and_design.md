# N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng

**HKDN UTH – VNPT NET**  
**Tài liệu Phân tích & Thiết kế Hệ thống (Mốc 3)**

| Thông tin | Giá trị |
|---|---|
| Nhánh | `main` (chuẩn bị đóng băng `bgl-freeze-v1.0`) |
| Commit | `9a86386` (+ bản đồng bộ tiền đóng băng K15–K17) |
| Cây mã nguồn | `TREE_HASH: c5826827967e8bc2d8aad91742a2c7d20a2a4048` |
| GVHD UTH | [Chưa cung cấp] |
| Mentor/PM VNPT | [Chưa cung cấp] |
| Ngày nộp chính thức | [Chưa cung cấp] |

| Thành viên | MSSV | Phạm vi phân công |
|---|---|---|
| Anh Kiệt | [Chưa cung cấp] | K1–K21 |
| Huy | [Chưa cung cấp] | H1–H12 |
| Phước | [Chưa cung cấp] | P1–P12 |
| Duy Khang | [Chưa cung cấp] | T1–T12 |

## Mục lục

1. Tổng quan tài liệu và bối cảnh bài toán
2. Phân tích yêu cầu hệ thống
3. Thiết kế kiến trúc tổng thể
4. Thiết kế dữ liệu và lưu trữ
5. Thiết kế chi tiết các phân hệ xử lý và thuật toán
6. Thiết kế giao diện API và trực quan hóa
7. Triển khai, bảo mật và vận hành
8. Kiểm thử và xác minh thiết kế
9. Phụ lục – Checklist rà soát và hướng dẫn biên tập

## Chương 1. Tổng quan tài liệu và bối cảnh bài toán (TASK-01)

### 1.1. Mục đích, phạm vi và đối tượng sử dụng

Tài liệu theo dõi đường đi của một dòng log BGL từ tệp nguồn đến cảnh báo mà kỹ sư có thể kiểm tra lại. Nhóm phát triển dùng các hợp đồng ở mục 3.4 và từ điển dữ liệu ở chương 4 để tích hợp. Kỹ sư vận hành dùng chương 6–7 để tra cứu và phản hồi. Người kiểm thử và hội đồng dùng chương 5 và 8 để đối chiếu kết quả với đúng dữ liệu, cấu hình và phiên bản.

**Đã triển khai (PoC BGL)** chỉ tính các luồng có mã thực thi tại commit trên. Các số đo giữ nguyên phạm vi của từng báo cáo. **Thiết kế mục tiêu / Mở rộng giai đoạn sau** mô tả phần chưa nối hoặc chưa nghiệm thu. Một mã cảnh báo có trong YAML hoặc Playbook chưa đủ chứng minh detector đã chạy.

### 1.2. Bối cảnh NOC/SOC và định hướng AIOps

Khi nhiều thiết bị cùng phát log, số dòng lỗi có thể lớn hơn nhiều số sự cố. NOC cần xác định thời điểm bắt đầu, phạm vi ảnh hưởng và mức ưu tiên. SOC cần đối chiếu thông điệp gốc trước khi kết luận. Hệ thống gom log theo thời gian, so sánh với hành vi bình thường, gộp cảnh báo lặp và giữ bằng chứng giúp người trực kiểm tra giả thuyết. Một cửa sổ trống cũng có thể phản ánh thiếu dữ liệu thu thập.

PoC xử lý tệp cục bộ, không kết nối trực tiếp hệ thống sản xuất và không tự động thay đổi cấu hình mạng. Kỹ sư chịu trách nhiệm xác minh, quyết định xử lý và ghi phản hồi. Nhãn BGL dùng để đánh giá kỹ thuật, chưa chứng minh hiệu quả trên mạng VNPT.

### 1.3. Lộ trình và phạm vi

| Giai đoạn | Nội dung và giới hạn |
|---|---|
| 1 – Core BGL | Trọng tâm trước đóng băng 25/12/2026 và giữa kỳ 31/12/2026. `main` đã nối đầy đủ cả CLI và `POST /ingest` (tác vụ nền `BackgroundTasks`, kiểm tra xung đột HTTP `409`, PR `#131`) qua bundle đóng băng (`--strict-config`, PR `#130`) đến PostgreSQL và tùy chọn Loki. Grafana tra cứu trực tiếp hai kho. |
| 2 – Mở rộng | Lưu bền job qua bảng `ingest_jobs`, hiển thị Markdown trực tiếp trên P7, bổ sung hai detector spike, parser OpenSSH và adapter TelecomTS. Chỉ nạp dữ liệu VNPT sau ẩn danh và phê duyệt. AI/LLM gợi ý điều tra là tùy chọn cần mentor duyệt, không có quyền thực thi. |

### 1.4. Thuật ngữ và từ viết tắt

| Thuật ngữ | Nghĩa trong hệ thống |
|---|---|
| NOC / SOC | Trung tâm vận hành mạng / trung tâm giám sát an toàn thông tin |
| AIOps | Ứng dụng phân tích dữ liệu và học máy để hỗ trợ vận hành |
| Observability | Khả năng hiểu trạng thái hệ thống qua tín hiệu quan sát được, ở đây là log, thống kê và cảnh báo |
| Drain3 | Bộ khai thác mẫu thông điệp bằng cây phân cụm trực tuyến |
| Tumbling Window | Cửa sổ thời gian cố định, liền kề, không chồng lấn |
| Episode | Đợt gồm các dòng mang nhãn bất thường gần nhau theo thời gian |
| Zero Data Leakage | Cô lập dữ liệu tương lai và nhãn khỏi quá trình học đặc trưng và dự đoán |
| Reset State | Khởi tạo lại trạng thái học giữa các lần chia tập |
| OOV | Mẫu ngoài từ điển huấn luyện, mã `-1` |
| Deduplication | Gộp cảnh báo trùng thành sự cố đại diện |
| Evidence | Bằng chứng về cửa sổ, đặc trưng và quyết định của detector |
| Playbook | Hướng dẫn điều tra và xử lý dành cho kỹ sư |
| Quarantine | Vùng lưu riêng dòng không thể chuẩn hóa |
| LogQL | Ngôn ngữ truy vấn log trong Loki |
| Operator Feedback | Trạng thái, nhãn kết luận và ghi chú do kỹ sư cập nhật |

## Chương 2. Phân tích yêu cầu hệ thống (TASK-02)

### 2.1. Tác nhân và ca sử dụng

Người trực xem và xác minh sự cố. Quản trị viên chuẩn bị dữ liệu, huấn luyện và vận hành. Người kiểm thử độc lập đối chiếu hợp đồng, tính tái lập và giới hạn kết quả. Các vai trò này mô tả nghiệp vụ, API PoC chưa phân quyền người dùng.

```mermaid
flowchart LR
  O["NOC/SOC Operator"]
  A["System / ML / Data Admin"]
  T["Independent Tester"]
  subgraph Current["Đã triển khai trên BGL"]
    U["Nạp tệp qua POST /ingest (worker nền + 409)"]
    F["Huấn luyện và chạy CLI"]
    Q["Tra cảnh báo và log gốc"]
    R["Ghi phản hồi qua API"]
    V["Kiểm thử và đánh giá theo thời gian"]
  end
  subgraph Future["Mở rộng giai đoạn sau"]
    B["Lưu bền ingest_jobs và bổ sung nguồn"]
    P["Đọc Markdown trên P7 và nhận gợi ý nếu được duyệt"]
  end
  A --> U
  A --> F
  A --> V
  T --> V
  T --> Q
  O --> Q
  O --> R
  A -.-> B
  O -.-> P
```

### 2.2. Yêu cầu chức năng

Mã và mức ưu tiên dưới đây dùng để truy vết trong tài liệu. P0 là luồng cốt lõi, P1 là phần hoàn thiện vận hành.

| Mã | Tên | Mô tả chi tiết | Ưu tiên | Trạng thái | Module |
|---|---|---|---|---|---|
| FR-01 | Chuẩn hóa | Đọc BGL, giữ vị trí dòng, chuẩn hóa UTC, cách ly lỗi và lập đợt nhãn | P0 | Đã triển khai (PoC BGL) | `parser` |
| FR-02 | Đặc trưng | Học mẫu trên Train, xử lý OOV và tạo cửa sổ 5 phút A/B | P0 | Đã triển khai (PoC BGL) | `templates`, `features` |
| FR-03 | Phát hiện | Chạy ba tầng, lưu và nạp lại bundle, đo theo từng fold | P0 | Đã triển khai (PoC BGL) | `models`, `evaluation`, `pipeline` |
| FR-04 | Quản lý cảnh báo | Tạo Evidence, xếp mức, gộp trùng, gắn Playbook và lưu kết quả | P0 | Đã triển khai (PoC BGL) | `alert`, `storage` |
| FR-05 | Nạp và điều phối | CLI và `POST /ingest` (`BackgroundTasks` + HTTP `409`) đã nối đủ `run_bgl_pipeline()`, còn thiếu bảng `ingest_jobs` lưu bền qua restart | P0 | Đã triển khai (PoC BGL) | `service`, `pipeline`, `loki` |
| FR-06 | Điều tra | P6–P8, Explore và API phản hồi đã có, P7 còn thiếu nội dung Markdown | P1 | Một phần | Grafana, `service`, `loki` |
| FR-07 | Mở rộng | Bổ sung nguồn, luật spike và gợi ý AI/LLM có phê duyệt | Tùy chọn | Mở rộng giai đoạn sau | Parser, adapter và module gợi ý dự kiến |

### 2.3. Yêu cầu phi chức năng

| Mã | Tiêu chí thiết kế | Bằng chứng và giới hạn |
|---|---|---|
| NFR-01 | Hiệu năng trên máy phát triển RAM 8–16 GB với khoảng 4,74 triệu dòng | Parser đọc tuần tự, H6 đo xuất Parquet, H9 đo nạp theo lô. CLI vẫn tạo DataFrame trong bộ nhớ. Chưa có số đo peak RAM toàn bộ stack Docker. |
| NFR-02 | Chống rò rỉ và tái lập | `buffer_gap_mins=60`, `clean_train_only=true`, `reset_state=true`, `random_seed=42` trong `config/experiment.yaml`. Tách theo thời gian trước khi học. |
| NFR-03 | Bảo mật | Cổng host gắn `127.0.0.1`, bí mật tách trong `.env`, Grafana dùng `p7_grafana` chỉ đọc cảnh báo. API chưa bật xác thực. Ẩn danh VNPT thuộc giai đoạn sau. |
| NFR-04 | Độ tin cậy | Xử lý `-1` không làm dừng suy luận. UUIDv5 và `ON CONFLICT DO NOTHING` bảo vệ cảnh báo. Kiểm tra khoảng giao và tính tương thích khi nạp lại. Loki cần đối soát riêng. |
| NFR-05 | Mở rộng và phân phối | Tách hợp đồng log, đặc trưng, detector và cảnh báo. CI kiểm tra tích hợp, CD phát hành image. Khả năng dùng lại với nguồn mới còn cần kiểm thử. |

**Chỉ tiêu mô hình.** UTH và mentor VNPT sẽ thống nhất ngưỡng sau khi đối chiếu Baseline trên cùng tập kiểm tra. Ngưỡng kích hoạt detector, phân vị học từ Train và kết quả thử nghiệm không phải KPI nghiệm thu.

## Chương 3. Thiết kế kiến trúc tổng thể (TASK-03)

### 3.1. Kiến trúc và đường dữ liệu

```mermaid
flowchart TD
  S["BGL.log hoặc CSV chuẩn"] --> C["scripts/run_pipeline.py"]
  C --> F["fit-bundle trên Train sạch"]
  F --> M["models/bgl"]
  M --> D["run với Drain3 khóa và cửa sổ 5 phút"]
  C --> D
  D --> E["Năm detector và Alert Engine"]
  E --> W["Kiểm tra và ghi theo tùy chọn CLI"]
  D --> W
  W -->|Cửa sổ và cảnh báo| PG["PostgreSQL"]
  W -->|Log sau commit nếu ghi cả hai| L["Loki"]
  U["POST /ingest"] --> I["Kiểm tra 409, lưu tệp và mẫu"]
  I --> J["JobStore trong RAM trả 202 QUEUED"]
  J --> D
  A["FastAPI"] -->|Đọc và cập nhật phản hồi| PG
  A -->|Kiểm tra readiness| L
  A --> U
  G["Grafana P6 và P7"] -->|SQL| PG
  H["P8 và Explore"] -->|LogQL| L
```

Khi bật cả hai đích, CLI ghi PostgreSQL trước rồi gửi các dòng log tương ứng sang Loki. Evidence trong PostgreSQL cho biết lý do phát hiện. Nội dung log nằm ở Loki. API tạo thông tin truy vấn cho ứng dụng khách, dashboard dùng datasource riêng. Phiên API và tiến trình CLI không có hàng đợi chung ở phiên bản này.

### 3.2. Phân rã thành phần

| Thành phần | Tệp và trách nhiệm |
|---|---|
| `src/parser/` | `bgl_parse_v2.py` chuẩn hóa dòng, `bgl_episodes.py` lập đợt từ nhãn |
| `src/templates/` | `log_template_extractor.py` quản lý vòng đời Drain3 |
| `src/features/` | `window_features.py` tổng hợp Bộ A và B, căn cột giữa Train và Test |
| `src/models/` | `isolation_forest.py` huấn luyện, tính điểm, giải thích và lưu IF |
| `src/evaluation/` | `splitter.py` chia thời gian, `runner.py` điều phối detector, `evaluation.py` kiểm tra và tổng hợp chỉ số |
| `src/pipeline/` | `model_bundle.py` quản lý trạng thái học, `detector_bridge.py` chuyển dự đoán thành alert, `bgl_pipeline.py` điều phối đọc, tính và ghi |
| `src/storage/` | `pg_alerts.py` chuyển dòng, kiểm tra nạp lại và ghi PostgreSQL theo lô |
| `src/alert/` | `alert_factory.py`, `severity.py`, `evidence.py`, `dedup.py`, `playbook_loader.py` tạo và giải thích sự cố |
| `src/loki/` | `loki_client.py` đóng gói stream, gửi, flush và truy vấn |
| `src/service/` | `main.py` đăng ký router, `config.py` và `db.py` cấp cấu hình và kết nối, `jobs.py` lưu job, `repository.py` thực thi SQL, `schemas.py` định kiểu, `alert_links.py` và `playbooks.py` bổ sung thông tin điều tra. `routers/health.py`, `ingest.py` và `alerts.py` xử lý HTTP. |
| `scripts/run_pipeline.py` | Điểm vào CLI cho `fit-bundle` và `run` |

### 3.3. Biểu đồ tuần tự

#### 3.3.1. Huấn luyện và đánh giá offline

```mermaid
sequenceDiagram
  actor A as Quản trị viên
  participant R as EvaluationRunner
  participant S as TimeSeriesDataSplitter
  participant F as Đặc trưng và detector
  participant C as CLI fit-bundle
  participant M as BGLModelBundle
  A->>R: Chọn kịch bản và dữ liệu
  R->>S: Chia theo thời gian hoặc episode
  loop Mỗi fold độc lập
    S-->>R: Train sạch và Test sau khoảng đệm
    R->>F: Reset và học trên Train
    opt Có bộ tạo đặc trưng Drain3 theo fold
      F->>F: Khóa từ điển và biến đổi Test
    end
    R->>F: Dự đoán Test
    F-->>R: Nhãn dự đoán và điểm
    R->>R: So sánh với y và tổng hợp
  end
  R-->>A: Báo cáo thực nghiệm
  A->>C: Yêu cầu tạo bundle riêng
  C->>S: Kiểm tra nhãn và chia Train
  S-->>C: Phạm vi huấn luyện sạch
  C->>M: Học trên các dòng thuộc Train
  M-->>A: Bộ tệp phục vụ suy luận
```

Báo cáo từng fold và bộ mô hình vận hành là hai đầu ra độc lập. CLI không tự chọn mô hình theo điểm Test.

#### 3.3.2. Nạp log và phát hiện

```mermaid
sequenceDiagram
  actor A as Quản trị viên
  participant H as FastAPI
  participant J as JobStore
  participant C as Pipeline BGL
  participant D as DetectorAlertPipeline
  participant P as PostgreSQL
  participant L as Loki
  alt CLI hiện hành
    A->>C: run với log hoặc CSV và bundle
    C->>C: Chuẩn hóa và xác định biên
    opt Có kiểm tra khoảng giao
      C->>P: Đọc khoảng đã lưu theo nguồn
      P-->>C: Kết quả kiểm tra overlap
    end
    alt Khoảng giao bị từ chối
      C-->>A: Dừng trước khi tính detector
    else Tiếp tục xử lý
      C->>C: Tạo cửa sổ
      C->>D: Tính điểm và gộp cảnh báo
      D-->>C: Kết quả đã kiểm tra
      opt Cho phép phát lại khoảng giao
        C->>P: Đối chiếu cửa sổ và biên sự cố
      end
      alt Phát lại không tương thích
        C-->>A: Dừng trước khi ghi hoặc đẩy log
      else Kết quả hợp lệ
        opt Bật ghi PostgreSQL
          C->>P: Upsert cửa sổ và insert cảnh báo
          P-->>C: Commit
        end
        opt Bật Loki
          C->>L: Push theo lô rồi flush
        end
      end
    end
  else API hiện hành (PR #131)
    A->>H: POST /ingest
    alt Đang có job QUEUED/RUNNING
      H-->>A: 409 Busy
    else Có thể nhận việc
      H->>H: Lưu tệp và kiểm tra mẫu
      H->>J: Lưu job hợp lệ (try_add_if_idle)
      H-->>A: 202 QUEUED
      H->>C: BackgroundTasks gọi _run_ingest_job
      C-->>J: Cập nhật RUNNING -> DONE / FAILED (kèm summary/error)
    end
  end
```

#### 3.3.3. Điều tra và ghi phản hồi

```mermaid
sequenceDiagram
  actor O as Kỹ sư trực
  participant G as Grafana P6 và P7
  participant P as PostgreSQL
  participant X as Explore hoặc P8
  participant L as Loki
  participant A as FastAPI
  O->>G: Lọc P6 và chọn alert_id
  G->>P: Truy vấn danh sách rồi chi tiết P7
  P-->>G: Evidence và biên thời gian
  G-->>O: Mã Playbook và liên kết Explore
  O->>X: Mở Explore hoặc nhập LogQL ở P8
  X->>L: Truy vấn trong khoảng UTC
  L-->>O: Các dòng log cần đối chiếu
  O->>A: GET /alerts/{alert_id}
  A->>P: Đọc sự cố
  A-->>O: AlertDetail kèm Playbook nếu có
  O->>A: PATCH /alerts/{alert_id}/feedback
  A->>P: Cập nhật các trường được gửi
  P-->>A: Bản ghi sau cập nhật
  A-->>O: 200 AlertDetail
```

### 3.4. Năm hợp đồng giao tiếp

| Mã | Bên tạo → bên nhận | Định dạng và bất biến |
|---|---|---|
| IC-1 | Parser → tạo episode, đặc trưng, bộ chuyển đổi Loki | `data/processed/bgl_parsed.csv` có 12 cột ở mục 4.1, giữ `line_no` và epoch giây. Tập `REQUIRED_COLUMNS` cấp module của `LokiClient`, chỉ gồm `line_no, source, ts_epoch, node, component, severity_raw, message`. |
| IC-2 | `build_episodes` → splitter | CSV 10 cột, mỗi dòng một đợt, có định danh, hai biên giây, thống kê và loại nhãn. Tổng số dòng bất thường phải bảo toàn. |
| IC-3 | `window_features.py` → runner và bundle | Một dòng mỗi cửa sổ theo nguồn. Parquet A gồm 26 cột, chỉ 20 cột `f_*` là đầu vào học. Bổ sung B theo từ điển từng fold, cùng danh sách và thứ tự cột khi suy luận. |
| IC-4 | Detector → runner hoặc cầu nối cảnh báo | `fit(train_df)` học trạng thái, `predict(test_df)` trả cặp `(y_pred, scores)` một chiều cùng chiều dài và thứ tự với Test. Nhãn nhị phân, điểm số càng cao càng bất thường. Cầu nối bổ sung ngưỡng, phiên bản và giải thích. |
| IC-5 | `AlertFactory` và bộ gộp → lưu trữ, API, Grafana | `AlertRecord` 16 trường, Evidence là đối tượng JSON với số hữu hạn. PostgreSQL bổ sung bốn trường nghiệp vụ. ID sự cố ổn định khi phát lại cùng đầu vào và cùng biên. |

## Chương 4. Thiết kế dữ liệu và lưu trữ (TASK-04)

### 4.1. Dòng chuẩn, cửa sổ, đợt sự cố và cách ly

Theo `docs/log_schema.md` và header CSV, tám trường bắt buộc và bốn trường tùy chọn được giữ theo thứ tự sau. Kiểu là kiểu logic khi đọc CSV.

| Cột | Kiểu | Bắt buộc | Ý nghĩa |
|---|---|---|---|
| `line_no` | int64 | Có | Chỉ số từ 0 trong tệp gốc |
| `source` | string | Có | Mã nguồn, ở đây là `bgl` |
| `ts_epoch` | int64 | Có | Giây UTC dùng để sắp xếp, chia tập và gom cửa sổ |
| `ts_utc` | string | Có | ISO 8601 kết thúc bằng `Z` |
| `node` | string | Có | Nút phát log |
| `component` | string | Có | Thành phần phát log |
| `log_type` | string | Không | Phân loại riêng theo nguồn |
| `severity_raw` | string | Có | Mức nguyên bản |
| `severity_norm` | int 0–7 | Không | Mức ánh xạ, có thể trống |
| `message` | string | Có | Nội dung có thể rỗng |
| `gt_alert_type` | string | Không | Loại nhãn hoặc `NORMAL` |
| `gt_is_alert` | int8 | Không | Nhãn 0/1 để lọc Train và đánh giá |

| `severity_raw` | FAILURE | FATAL | SEVERE | ERROR | WARNING | INFO |
|---|---|---|---|---|---|---|
| `severity_norm` | 1 | 2 | 2 | 3 | 4 | 6 |

Số nhỏ hơn biểu thị log nghiêm trọng hơn. Thang ưu tiên của cảnh báo ở mục 5.5 tăng theo chiều ngược lại.

- `data/features/bgl_windows_A.parquet` có 61.841 dòng × 26 cột. Sáu cột ngoài đặc trưng là `ts_epoch` (int64), `ts_utc`, `source` (chuỗi), `y` (int8), `gt_alert_lines` (int64), `gt_alert_types` (chuỗi). Cửa sổ có ít nhất một dòng bất thường nhận `y=1`.
- `data/processed/bgl_episodes.csv` có 730 đợt, 10 cột `episode_id, start_ts, end_ts, anomaly_count, start_utc, end_utc, duration_s, n_alert_types, main_alert_type, alert_types`. Hai dòng alert kế tiếp cách nhau tối đa 900 giây thuộc cùng đợt. `reports/bgl_episodes.csv` từ `scripts/check_bgl.py` dùng 300 giây và có 820 đợt, sáu cột. Không hoán đổi hai tệp.
- Dòng lỗi được tách sang `*_quarantine.txt` để truy nguyên. Báo cáo toàn BGL ghi 10 dòng cách ly trong 4.747.963 dòng. Thông điệp rỗng hợp lệ vẫn đi qua parser.

### 4.2. PostgreSQL

**Đối chiếu DDL.** `database/init.sql` khai báo **17 cột** ở `log_windows`. Mục thứ 18 trong thân lệnh tạo bảng là ràng buộc `UNIQUE`. ERD và bảng dưới đây giữ đúng 17 cột thực tế thay cho con số 18 trong đề cương. `alerts` có 20 cột.

```mermaid
erDiagram
  log_windows |o..o{ alerts : "Liên kết logic theo source và epoch"
  log_windows {
    BIGINT id PK
    VARCHAR source
    TIMESTAMP window_start_utc
    BIGINT epoch
    INTEGER n_logs
    INTEGER n_info
    INTEGER n_warning
    INTEGER n_severe
    INTEGER n_error
    INTEGER n_fatal
    INTEGER n_failure
    INTEGER n_other_level
    INTEGER n_nodes
    INTEGER n_components
    INTEGER n_alert_lines
    BOOLEAN is_alert_window
    TIMESTAMP created_at
  }
  alerts {
    VARCHAR alert_id PK
    BIGINT ts_epoch
    VARCHAR ts_utc
    VARCHAR source
    VARCHAR detector
    VARCHAR alert_type
    VARCHAR severity
    SMALLINT severity_score
    DOUBLE_PRECISION score
    DOUBLE_PRECISION threshold
    VARCHAR title
    TEXT description
    JSONB evidence
    VARCHAR playbook_id
    VARCHAR dedup_key
    TIMESTAMPTZ created_at
    VARCHAR status
    VARCHAR operator_label
    TEXT operator_note
    TIMESTAMPTZ reviewed_at
  }
```

Đường đứt biểu diễn phép đối chiếu `log_windows.source = alerts.source` và `log_windows.epoch = alerts.ts_epoch`. Không có khóa ngoại vật lý. Một cửa sổ có thể sinh nhiều cảnh báo. Một sự cố gộp có thể trải qua nhiều cửa sổ, cần xem cả biên trong Evidence. DDL chỉ bảo đảm duy nhất theo nguồn và thời điểm UTC bắt đầu.

| Cột `log_windows` | Kiểu và ràng buộc |
|---|---|
| `id` | BIGINT GENERATED ALWAYS AS IDENTITY, PRIMARY KEY |
| `source` | VARCHAR(32) NOT NULL DEFAULT 'bgl' |
| `window_start_utc`, `epoch` | TIMESTAMP và BIGINT, đều NOT NULL. UNIQUE (source, window_start_utc) |
| `n_logs, n_info, n_warning, n_severe, n_error, n_fatal, n_failure, n_other_level` | INTEGER NOT NULL DEFAULT 0 cho từng bộ đếm |
| `n_nodes, n_components, n_alert_lines` | INTEGER NOT NULL DEFAULT 0 |
| `is_alert_window` | BOOLEAN NOT NULL DEFAULT FALSE |
| `created_at` | TIMESTAMP DEFAULT CURRENT_TIMESTAMP, cho phép NULL |

`idx_log_windows_time` trên `window_start_utc` và `idx_log_windows_alert` trên `is_alert_window` hỗ trợ tra theo thời gian và nhãn. Hai trường nhãn ở bảng cửa sổ không đại diện cho kết luận của detector.

| Cột `alerts` | Kiểu, giá trị và ràng buộc |
|---|---|
| `alert_id` | VARCHAR(64) PRIMARY KEY |
| `ts_epoch, ts_utc, source` | BIGINT, VARCHAR(30), VARCHAR(20) |
| `detector, alert_type` | Mỗi cột VARCHAR(50) |
| `severity, severity_score` | VARCHAR(20) CHECK thuộc LOW, MEDIUM, HIGH, CRITICAL và SMALLINT CHECK từ 1 đến 4 |
| `score, threshold` | DOUBLE PRECISION cho từng cột |
| `title, description` | VARCHAR(255), TEXT |
| `evidence` | JSONB CHECK `jsonb_typeof(evidence) = 'object'` |
| `playbook_id, dedup_key` | VARCHAR(20) cho phép NULL, VARCHAR(150) bắt buộc |
| `created_at` | TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP |
| `status` | VARCHAR(20) DEFAULT 'OPEN', CHECK thuộc OPEN, ACK, RESOLVED |
| `operator_label` | VARCHAR(30) cho phép NULL, CHECK thuộc TRUE_POSITIVE, FALSE_POSITIVE, BENIGN |
| `operator_note, reviewed_at` | TEXT và TIMESTAMPTZ, cho phép NULL |

Ngoài bốn cột cho phép NULL đã ghi, các trường đều bắt buộc. Chỉ mục `idx_alerts_epoch` trên `ts_epoch`, `idx_alerts_dedup` trên `dedup_key` và `idx_alerts_severity` trên `severity_score DESC`. Khóa gộp có thể xuất hiện ở nhiều sự cố cách xa nhau.

Hàm SQL `public.alert_loki_bounds(alert_epoch BIGINT, evidence JSONB)` trả `start_epoch, end_epoch` kiểu BIGINT. Hàm chọn thời điểm cửa sổ hợp lệ hoặc dùng epoch cảnh báo, lấy thời lượng hợp lệ hoặc 300 giây. Khi cặp first/last hợp lệ, lấy mốc nhỏ nhất làm đầu và mốc lớn nhất cộng thời lượng làm cuối. Khoảng phải tăng và cả hai biên nằm trong `[-9223372036, 9223372036]` giây để đổi sang nanosecond int64. Ngoài miền, hàm trả hai NULL. API xử lý biên tương ứng trong `alert_links.py`.

`database/p7-grafana-role.sh` yêu cầu mật khẩu riêng, cấp LOGIN, USAGE trên schema `public` và SELECT trên `public.alerts` cho `p7_grafana`. Script không cấp quyền ghi hay SELECT trên `log_windows`.

**Mở rộng.** Dự kiến lưu metric TelecomTS theo nguồn, chuỗi, thời điểm, giá trị và đơn vị. Bảng `ingest_jobs` dự kiến lưu định danh, tệp, trạng thái, thời điểm và lỗi để khôi phục sau khởi động lại. Cả hai chưa có DDL.

### 4.3. Lưu log trên Grafana Loki

`src/loki/loki_client.py` nhóm theo ba nhãn `source`, `severity` (từ `severity_raw`), `component`. Trong từng stream, client sắp ổn định theo epoch và số dòng, đổi giây sang chuỗi nanosecond và gửi `POST /loki/api/v1/push` theo lô. Phần nội dung mỗi dòng là JSON gồm `line_no, node, component, severity, message`. Ví dụ truy vấn một nút sau khi chọn stream là `{source="bgl",severity="FATAL"} | json | node="R01"`.

Đưa từng `node` vào nhãn sẽ nhân số stream theo số nút. `template_id` còn thay đổi theo từ điển mỗi fold. Cả hai đều không làm label. Client không đẩy `gt_*` để người điều tra xem được dữ liệu gốc độc lập với đáp án.

| Bẫy khi nạp lịch sử | Cách kiểm soát theo `docs/loki_logql.md` và `config/loki.yaml` |
|---|---|
| Phần cuối còn trong ingester trong khi truy vấn cũ đọc store | Gọi `POST /flush` sau lô cuối rồi đối chiếu số dòng |
| Chia nhỏ truy vấn làm mất dòng ở mốc chia | Đặt `split_queries_by_interval: 0` |
| Nhiều dòng trùng giây ở biên range vector | Với đoạn `[left,right)`, truy vấn tại `right − 0,5` giây, độ dài `right − left` |
| HTTP 400 `entry too far behind` | Stream có thể từ chối dữ liệu cũ hơn mốc mới nhất khoảng một giờ dù `reject_old_samples: false`. Nạp tăng dần, ghi nhận vị trí dừng và kiểm tra trước khi phát lại. Khởi động lại có thể phục hồi trạng thái từ WAL. |

### 4.4. Alert Schema, Evidence và Playbook

`AlertRecord` gồm đúng 16 trường đầu của bảng `alerts` theo thứ tự `alert_id, ts_epoch, ts_utc, source, detector, alert_type, severity, severity_score, score, threshold, title, description, evidence, playbook_id, dedup_key, created_at`. Bốn trường từ `status` đến `reviewed_at` do tầng lưu trữ và phản hồi quản lý.

`dedup_key = "{source}:{detector}:{alert_type}"`. Namespace là UUIDv5 của `vnpt-net.n310.alert` trong `NAMESPACE_DNS`. Với ID mặc định, tên đầu vào UUIDv5 là `"{dedup_key}:{first_ts_epoch}"`. Lúc tạo, mốc đầu là epoch của bản ghi. Nếu gộp dòng đến muộn làm lùi mốc đầu, bộ gộp cập nhật ID tất định tương ứng.

**Evidence.** Ba đối tượng bắt buộc là `window`, `features` và `detector_detail`. `context` chứa thông tin bổ trợ như detector đồng thuận. `deduplication` lưu số lần, biên đầu/cuối, thời lượng và điểm đỉnh sau gộp. Cấm đưa `total_alerts_gt`, `y` hoặc nhãn ground-truth vào bằng chứng. Các ví dụ sau minh họa cấu trúc rút gọn, không phải số đo thực nghiệm.

**Tầng 1 – Luật FATAL**

```json
{
  "window": {"ts_epoch": 1117838400, "ts_utc": "2005-06-03T22:40:00Z", "duration_sec": 300, "total_logs": 20},
  "features": {"f_n_logs": 20, "f_sev_FATAL": 2},
  "detector_detail": {"method": "rule_fatal", "detector_version": "rule_v1.0", "score": 2, "threshold": 1},
  "context": {},
  "deduplication": {"occurrence_count": 1, "first_ts_epoch": 1117838400, "last_ts_epoch": 1117838400, "duration_sec": 0, "peak_score": 2}
}
```

**Tầng 2 – Lưu lượng vượt Baseline**

```json
{
  "window": {"ts_epoch": 1117838700, "ts_utc": "2005-06-03T22:45:00Z", "duration_sec": 300, "total_logs": 800},
  "features": {"f_n_logs": 800},
  "detector_detail": {"method": "zscore_mad", "detector_version": "zscore_v1.0", "score": 5.4, "threshold": 3},
  "context": {}
}
```

**Tầng 3 – Isolation Forest**

```json
{
  "window": {"ts_epoch": 1117839000, "ts_utc": "2005-06-03T22:50:00Z", "duration_sec": 300, "total_logs": 99},
  "features": {"f_n_logs": 99, "f_sev_ERROR": 1},
  "detector_detail": {
    "method": "isolation_forest", "detector_version": "if_bgl_v1.0", "score": 0.72, "threshold": 0.61,
    "top_features": [{"name": "f_n_logs", "value": 99, "train_mean": 2, "train_std": 0.5, "z": 5.2103}],
    "constant_break_features": [{"name": "f_sev_ERROR", "value": 1, "train_mean": 0, "train_std": 0, "z": 0, "is_constant_break": true}]
  },
  "context": {}
}
```

**Playbook.** `docs/playbooks/template.md` mở bằng YAML Frontmatter gồm `playbook_id, title, version, status, owner, sources, alert_types, default_severity, sla_minutes`. Tám đề mục từ `## 1.` đến `## 8.` lần lượt trình bày điều kiện kích hoạt, đánh giá nhanh, truy vấn LogQL/SQL, ma trận nguyên nhân, cô lập và khắc phục, leo thang, đóng sự cố và phản hồi, tài liệu tham chiếu và lịch sử thay đổi.

| Mã và tệp trong `docs/playbooks/` | Loại đã nối | Khai báo cho giai đoạn sau |
|---|---|---|
| `PB-001_fatal_error.md` | `RULE_FATAL_LOG` | `RULE_ERROR_SPIKE` |
| `PB-002_zscore_spike.md` | `ZSCORE_LOG_VOLUME` | `ZSCORE_SEVERITY_SPIKE` |
| `PB-003_new_rare_template.md` | `NEW_TEMPLATE`, `RARE_TEMPLATE_BURST` | — |
| `PB-004_isolation_forest.md` | `IF_MULTIVARIATE`, `IF_TEMPLATE_DRIFT` tùy đặc trưng | — |

## Chương 5. Thiết kế chi tiết các phân hệ xử lý và thuật toán (TASK-05)

### 5.1. Parser và tiền xử lý

`RX` tách nhãn, epoch, ngày, nút, thời gian cục bộ và các trường thông điệp. `parse_bgl_line` kiểm tra cấu trúc, khả năng chuyển epoch sang UTC và tính hợp lệ của ngày giờ qua `_check_bgl_calendar`. Nhãn `-` ánh xạ thành `NORMAL` và 0, các nhãn khác thành 1. `iter_parse_bgl` sinh lần lượt bản ghi hợp lệ và hỗ trợ cách ly dòng lỗi. Báo cáo chất lượng kiểm tra chênh lệch UTC với giờ địa phương, kỳ vọng 7 giờ theo PDT hoặc 8 giờ theo PST. Đây là phép kiểm tra thống kê riêng, không dùng offset để thay thế epoch.

CLI đọc CSV theo khối 50.000 dòng, kiểm tra kiểu trước khi ghép. `bgl_episodes.py` đọc ba cột theo khối một triệu dòng, chỉ giữ dòng alert, sắp ổn định nếu thời gian đảo và bắt đầu đợt mới khi khoảng cách vượt 900 giây. Đọc tuần tự giảm nhu cầu giữ văn bản thô, nhưng các bước ghép bảng và tạo đặc trưng vẫn cần RAM.

**Mở rộng.** Parser OpenSSH cần xác định năm, múi giờ và host trước khi xuất IC-1. Adapter TelecomTS cần giữ đơn vị và thời điểm đo, phân biệt mất mẫu với giá trị 0, rồi cung cấp đặc trưng theo cửa sổ. Chưa có luồng chạy hai nguồn này.

### 5.2. Khai thác mẫu Drain3

`config/drain3.ini` đặt `sim_th=0.5`, `depth=4`, `max_children=100` và `max_clusters=1024`. Năm phép che theo thứ tự IP (IPv4 và cổng tùy chọn), HEX (số hệ 16), REG (mẫu thanh ghi), CORE (tên core kèm số), NUM (số nguyên có thể mang dấu) giảm phân mảnh do giá trị động. Che mẫu không đủ để ẩn danh dữ liệu thật.

`LogTemplateExtractor.reset()` xóa trạng thái học. `fit_transform()` học trên Train, sau đó `inference_only=True` chặn học thêm. `transform()` so khớp mà không tạo cụm. ID dương biểu thị mẫu đã học, `0` dành cho `<EMPTY>`, `-1` dành cho mẫu chưa biết. So sánh `fingerprint()` trước và sau Test giúp phát hiện thay đổi từ điển ngoài ý muốn.

### 5.3. Đặc trưng cửa sổ năm phút

Mỗi dòng thuộc khoảng nửa mở `[win, win + 300)` với `win = ts_epoch - ts_epoch % 300`. Dòng đúng biên phải thuộc cửa sổ kế tiếp. Khi bật `fill_empty`, lưới thời gian thêm các cửa sổ trống với bộ đếm bằng 0.

| Nhóm Bộ A trên Parquet BGL | Cột và cách tính |
|---|---|
| 3 thống kê | `f_n_logs` đếm dòng, `f_n_nodes` và `f_n_components` đếm giá trị phân biệt |
| 7 mức log | Tiền tố `f_sev_` với INFO, WARNING, SEVERE, ERROR, FATAL, FAILURE, other |
| 10 thành phần | Tiền tố `f_comp_` với APP, BGLMASTER, CMCS, DISCOVERY, HARDWARE, KERNEL, LINKCARD, MMCS, MONITOR, SERV_NET |

Bộ B có `f_n_templates` đếm ID phân biệt, `f_n_new_tpl_lines` đếm dòng ID −1, `f_n_rare_tpl_lines` đếm dòng thỏa `(tid >= 1) & (n_train > 0) & (n_train < rare_max)` và `f_tpl_*` đếm theo từ điển Train. Với `rare_max=10`, chỉ mẫu dương xuất hiện 1–9 lần trên Train được coi là hiếm. Mẫu rỗng và OOV không góp vào số dòng hiếm.

`build_fold_features()` học mẫu từ Train, biến đổi Test bằng từ điển khóa, tính tần suất mẫu và danh sách component từ Train rồi tạo hai bảng cùng không gian đặc trưng. Không dùng tần suất Test để quyết định mẫu hiếm. Không đưa cột thời gian, nguồn, `y` hay `gt_*` vào ma trận học.

### 5.4. Ba tầng phát hiện và Model Bundle

`DetectorAlertPipeline` trong `src/pipeline/detector_bridge.py` kết nối năm detector. Từng detector có thang điểm riêng. Điểm IF không so trực tiếp với số dòng FATAL.

| Tầng | Lớp và tên detector | Điều kiện theo cấu hình hiện hành |
|---|---|---|
| 1 | `RuleFatalDetector` / `Rule_FATAL` | Cầu nối so `f_sev_FATAL >= fatal_min_count`, mặc định 1 |
| 1 | `RuleNewTemplateDetector` / `Rule_NewTemplate` | `f_n_new_tpl_lines >= new_template_min_lines`, mặc định 1 |
| 1 | `RuleRareTemplateDetector` / `Rule_RareTemplate` | `f_n_rare_tpl_lines >= rare_template_burst_min`, mặc định 10 |
| 2 | `ZScoreBaselineDetector` / `Baseline_ZScore` | `f_n_logs` có điểm lớn hơn `threshold_medium=3.0` |
| 3 | `IsolationForestModel` / `Isolation_Forest` | Điểm lớn hơn phân vị 0,99 của điểm Train không rỗng |

**Baseline bền vững.** Với số dòng không âm $x$, đặt $u=\ln(1+x)$. Trên các giá trị Train có $u>0$, tính

$$
m=\operatorname{median}(u),\qquad d=\operatorname{median}(|u-m|).
$$

Nếu $d<10^{-6}$, thay bằng độ lệch chuẩn tổng thể của các giá trị này, dùng 1 nếu độ lệch chuẩn bằng 0. Khi không có giá trị dương, đặt $m=0,d=1$. Công thức suy luận là

$$
s=\begin{cases}1.4826d & d>10^{-6}\\1 & \text{còn lại}\end{cases},
\qquad z=\max\left(0,\frac{\ln(1+x)-m}{s}\right),\qquad \hat y=\mathbf{1}[z>3].
$$

Cắt phần âm làm detector tập trung vào tăng đột biến. Điểm đúng bằng ngưỡng không phát cảnh báo. `ZScoreBaselineDetector` (PR `#129`) kiểm tra ngưỡng và cột đầu vào phải là số thực hữu hạn không âm, chặn `NaN`/`Inf`/`bool`/giá trị âm và tràn `float64` (kể cả `Decimal("1e10000")`). `RULE_ERROR_SPIKE` và `ZSCORE_SEVERITY_SPIKE` mới có quy ước cấu hình, phân mức và Playbook. Cầu nối hiện chỉ nhận `f_n_logs` cho Z-score.

**Isolation Forest.** Mô hình bỏ cửa sổ `f_n_logs == 0` khi học và không phát hiện trên cửa sổ rỗng. Mỗi biến đổi thành $v_j=\ln(1+\max(x_j,0))$. Cấu hình gồm `n_estimators=100`, `contamination=0.01`, `random_state=42`. Điểm $a=-\operatorname{score\_samples}(v)$ tăng khi quan sát dễ bị cô lập. Với $q=0.99$, ngưỡng $t=Q_q(a_{Train})$ và $\hat y=\mathbf{1}[a>t]$. Khi có `score_quantile`, phân vị này quyết định ngưỡng.

`build_feature_deviation_details` tính $z_j=(v_j-\mu_j)/\sigma_j$ theo thống kê Train trên thang log, giữ giá trị gốc trong `value`. Chọn tối đa ba đặc trưng theo độ lớn tuyệt đối của z giảm dần, hòa thì theo tên. Khi $\sigma_j<10^{-6}$ và độ lệch tuyệt đối vượt $10^{-12}$, giữ riêng mọi biến phá vỡ trạng thái gần hằng trong `constant_break_features` với `is_constant_break=true` và `z=0`. Xếp hạng này giải thích độ lệch so với Train, không chứng minh nguyên nhân sự cố.

Nếu phần tử đầu `top_features` là `f_tpl_*`, `f_n_new_tpl_lines` hoặc `f_n_rare_tpl_lines`, chọn `IF_TEMPLATE_DRIFT`. Khi danh sách trống, kiểm tra các biến gần hằng bị phá vỡ theo cùng tiêu chí. Còn lại chọn `IF_MULTIVARIATE`. Danh sách IF mặc định trong `config/experiment.yaml` chỉ có Bộ A, do đó muốn quan sát drift theo nhánh này cần bundle có đặc trưng template phù hợp.

**Đóng gói.** `fit_bgl_bundle()` cần ít nhất một trong hai cột `gt_is_alert` hoặc `gt_alert_type` để xác minh Train sạch. `BGLModelBundle.fit_from_clean_train()` học trạng thái dùng chung. Sáu tệp mặc định dưới `models/bgl/` là `bundle_manifest.json` (cửa sổ, `dedup_window_minutes`, component, tần suất, phiên bản, ngưỡng luật và `detection_config_sha256`), `drain3.ini`, `drain3_state.bin`, `zscore_baseline.json`, `isolation_forest.joblib` và `manifest.json` của IF. Khi chạy `run --strict-config` (PR `#130`), pipeline đọc `detection.yaml` một lần duy nhất và từ chối bundle cũ thiếu metadata đóng băng hoặc lệch mã băm SHA-256 trước khi đọc log hay chạm DB/Loki. Giữ trọn bộ khi chuyển môi trường và chỉ nạp artifact tin cậy.

### 5.5. Alert Engine

`AlertFactory` chuẩn hóa dự đoán dương, tạo tiêu đề và mô tả, gắn Evidence, mức ưu tiên, khóa gộp và mã Playbook. `SeverityMapper` dùng `config/severity_rules.yaml` với LOW = 1, MEDIUM = 2, HIGH = 3, CRITICAL = 4. Ma trận dưới đây áp dụng sau khi detector đã phát tín hiệu.

| Loại | LOW | MEDIUM | HIGH | CRITICAL |
|---|---|---|---|---|
| `RULE_FATAL_LOG` | — | 1–99 | 100–999 | ≥ 1.000 dòng FATAL |
| `NEW_TEMPLATE` | 1–4 | 5–50 | ≥ 51 | Theo leo thang |
| `RARE_TEMPLATE_BURST` | — | 10–49 | 50–499 | ≥ 500 |
| `ZSCORE_LOG_VOLUME` | z ≤ 3 nếu gọi mapper riêng | 3 < z ≤ 5 | 5 < z < 10 | z ≥ 10 |
| `IF_MULTIVARIATE` | — | Dự phòng dưới ngưỡng | Điểm ≥ ngưỡng | Theo leo thang |
| `IF_TEMPLATE_DRIFT` | — | Dự phòng dưới ngưỡng | Như IF khi chưa đạt mức 4 | ≥ 200 dòng mẫu mới |
| `RULE_ERROR_SPIKE` (mục tiêu) | — | Tỷ số điểm/ngưỡng < 2 | Từ 2 đến dưới 5 | ≥ 5 |
| `ZSCORE_SEVERITY_SPIKE` (mục tiêu) | z ≤ 3 | 3 < z ≤ 5 | 5 < z < 8 | z ≥ 8 |

Ba điều kiện độc lập có thể nâng cảnh báo lên **CRITICAL** theo cấu hình mặc định.

1. Có FATAL và tín hiệu IF trong cùng ngữ cảnh cửa sổ.
2. Có ít nhất ba cửa sổ liên tiếp hoặc thời lượng sự cố lớn hơn 600 giây.
3. Có ít nhất ba detector phân biệt cùng xác nhận.

`AlertDeduplicator` đối chiếu detector theo `(source, ts_epoch)` để ghi `corroborating_detectors` và xét leo thang. Bộ gộp sắp theo thời gian và duy trì sự cố đang hoạt động theo `source:detector:alert_type`. Khoảng trượt 15 phút tính từ biên sự cố, gồm cả đúng 900 giây. Tín hiệu tại phút 0, 10 và 20 có thể thuộc một sự cố dù tổng thời gian vượt 15 phút. Bộ gộp phân biệt bản sao chính xác với lần xuất hiện mới, cập nhật biên, điểm đỉnh và số lần. `consolidate_by_window` là lựa chọn riêng để lấy đại diện theo mức, điểm rồi tên detector. Gộp theo thời gian và leo thang chéo không mặc nhiên xóa các loại cảnh báo khác nhau.

`PlaybookLoader` đọc `PB-*.md`, phân tích YAML, kiểm tra cấu trúc và lập tra cứu theo ID hoặc loại cảnh báo. API bỏ đường dẫn tệp máy chủ khi trả nội dung. Thiếu Playbook vẫn có thể trả chi tiết cảnh báo.

### 5.6. Khung thực nghiệm Zero Data Leakage

`TimeSeriesDataSplitter` chuẩn hóa thời gian, chia theo thứ tự và loại dữ liệu bất thường khỏi Train. Khoảng đệm 60 phút tách hai phần. Với chia theo đợt, splitter căn biên theo cửa sổ và tránh cắt ngang một episode. Không xáo trộn. `EvaluationRunner` thực thi từng fold độc lập, reset detector và học lại từ điển khi dùng bộ tạo đặc trưng Drain3. Cấu hình `output.prediction_detectors` trong `config/experiment.yaml` chọn đủ cả ba detector `["Rule_FATAL", "Baseline_ZScore", "Isolation_Forest"]` để xuất `baseline_predictions.csv` phục vụ phân tích FP/FN ở T9.

| Kịch bản trong `config/experiment.yaml` | Cách chia trước khi lọc và đặt khoảng đệm |
|---|---|
| `holdout_80_20` | 80% / 20% theo thời gian |
| `holdout_75_25` | 75% / 25% theo thời gian |
| `holdout_70_30` | 70% / 30% theo thời gian |
| `holdout_60_40` | 60% / 40% theo thời gian |
| `holdout_episodes_70_30` | 70% / 30% theo đợt |
| `expanding_cv` | 4 fold, Train ban đầu tối thiểu 40%, mở rộng dần |
| `rolling_cv` | 4 fold, dịch dải Train 40% và Test 15% |

Ở cấp cửa sổ, TP và TN là số dự đoán đúng lớp bất thường và bình thường, FP là báo nhầm, FN là bỏ sót. `src/evaluation/evaluation.py` hỗ trợ tính từ dự đoán hoặc số đếm, kiểm tra dữ liệu fold và tổng hợp theo kịch bản và detector.

$$
P=\mathrm{Precision}=\frac{TP}{TP+FP},\quad
R=\mathrm{Recall}=\frac{TP}{TP+FN},\quad
F_1=\frac{2TP}{2TP+FP+FN}.
$$

$$
\mathrm{Accuracy}=\frac{TP+TN}{TP+TN+FP+FN},\qquad
\mathrm{MCC}=\frac{TP\,TN-FP\,FN}{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}}.
$$

Với $k$ fold và chỉ số $m_i$, báo cáo $\text{Mean}\pm\text{Std}$ dùng `ddof=0`.

$$
\bar m=\frac{1}{k}\sum_{i=1}^{k}m_i,\qquad
\sigma=\sqrt{\frac{1}{k}\sum_{i=1}^{k}(m_i-\bar m)^2}.
$$

Khi một luật không phát tín hiệu, đọc thêm ma trận nhầm lẫn để tránh diễn giải sai điểm 0. Tỷ lệ cửa sổ rỗng lớn có thể làm Accuracy cao dù Recall thấp. So sánh mô hình trên cùng tập và cách xử lý cửa sổ rỗng.

### 5.7. Số liệu đo thực tế và phạm vi sử dụng

| Nguồn bằng chứng | Phạm vi và kết quả ghi nhận |
|---|---|
| `reports/parser/bgl_parsed_quality.txt` | 4.747.953 / 4.747.963 dòng hợp lệ (99,9998%), 10 cách ly, 348.460 dòng alert, 34.470 message rỗng, 0 dòng lùi epoch |
| `reports/parser/bgl_episodes_quality.txt` | 730 đợt theo gap 900 giây, tổng `anomaly_count` bằng 348.460. Ba đợt lớn nhất chiếm 55,4% số dòng alert. |
| `reports/features/h6_export_summary.txt` | 61.841 cửa sổ, 14.494 có log, 1.054 có alert. Parquet 1,0 MB, đọc 4,2 giây, tổng 7,5 giây. Tổng bộ đếm khớp dữ liệu đầu vào. |
| `reports/drain3/drain3_trial_200k.txt` | Train/Test 160.000/40.000 dòng, 59 mẫu, học 2,8 giây, suy luận 0,2 giây, 246 OOV (0,61%) |
| `reports/drain3/drain3_trial_949k.txt` | Train/Test 759.673/189.919 dòng, 132 mẫu, học 14,6 giây, suy luận 1,0 giây, 1.396 OOV (0,74%) |
| `reports/loki/h9_push_summary.txt` | 50.000 dòng, 10 lô, 3,866 giây, 12.932,6 dòng/giây |
| `reports/loki/h9_benchmark.txt` | Phép đối chiếu riêng trên 949.592 dòng. Chênh lệch `pandas - loki = 0` theo từng mức và thành phần. Bốn truy vấn mỗi chiều mất lần lượt 0,461 và 0,482 giây. |

**H7.** `reports/h7/h7_summary.md` dùng Bộ A, seed 42, chọn tham số thử nghiệm trên phần cuối Train. Riêng `holdout_80_20`, Precision/Recall/F1 của Rule_FATAL là 0,708/1,000/0,829, Baseline_ZScore là 0,375/0,194/0,255 và IF_default là 0,826/0,245/0,378. IF_default có 8 FP nhưng bỏ sót nhiều hơn luật FATAL. Nhãn BGL gắn chặt với log FATAL/FAILURE. Quyết định ngày 15/12/2026 giữ `score_quantile=0.99` để IF bổ sung tín hiệu. Không suy rộng thứ hạng này sang mạng VNPT.

**Giới hạn tái lập.** Đối chiếu trực tiếp `split_by_scenario` với Parquet và CSV đợt hiện tại cho 38.132 cửa sổ Train sạch và 22.814 Test ở `holdout_episodes_70_30`. Đặc tả Mốc 3 lưu ý chênh một cửa sổ so với lần chạy H7. Bản tóm tắt H7 không ghi kích thước từng fold để xác định lại chiều lệch. Cần chạy lại cùng splitter trước khi dùng kịch bản này làm chuẩn nghiệm thu. Với `holdout_80_20` hiện tại, Train sạch có 48.574 cửa sổ và Test có 12.357. Kích thước fold trong `reports/evaluation/evaluation_folds_raw.csv` không khớp, nên loại bảng cũ khỏi kết quả toàn BGL hiện hành.

**P2 cục bộ.** `docs/p2-week6.md` dùng 100.000 dòng đầu của `bgl_first20.csv`, 504 cửa sổ, fold 0 của `holdout_80_20`. Train sạch 395, gap 12, Test 89 cửa sổ, trong đó 33 có log và 12 có nhãn dương. NEW_TEMPLATE có TP/FP/FN/TN = 12/1/0/76, F1 = 0,9600. RARE_TEMPLATE_BURST có 0/0/12/77, F1 = 0. Có 56 cửa sổ rỗng góp vào TN và giới hạn dòng có thể cắt cửa sổ cuối. Kết quả này chỉ mô tả mẫu cục bộ.

## Chương 6. Thiết kế giao diện API và trực quan hóa Observability (TASK-06)

### 6.1. REST API FastAPI

Ứng dụng `src/service/main.py` khai báo phiên bản `0.1.0`. Bảng sau dùng tên mô hình Pydantic trong `src/service/schemas.py`. Lỗi nghiệp vụ thường nằm trong `detail`.

| Phương thức và đường dẫn | Đầu vào | Thành công | Lỗi hoặc giới hạn |
|---|---|---|---|
| `GET /health` | Không tham số | 200 `HealthResponse` gồm `status, postgres, loki, version` | Một kho chưa sẵn sàng vẫn trả 200 với `degraded` |
| `POST /ingest` | multipart/form-data gồm `file`, `source=bgl` bắt buộc, `push_to_loki` mặc định true | 202 `IngestAccepted` | 400 mẫu lỗi, 409 đang có job chạy, 413 quá lớn, 422 thiếu trường hoặc nguồn chưa hỗ trợ |
| `GET /ingest/{job_id}` | ID đường dẫn | 200 `IngestJob` | 404 không có trong tiến trình |
| `GET /alerts` | Bộ lọc, sắp xếp và phân trang bên dưới | 200 `AlertListResponse` gồm `total, limit, offset, items` kiểu danh sách `AlertSummary` | 422 sai tham số, 503 mất kết nối PostgreSQL |
| `GET /alerts/{alert_id}` | ID dài 1–64 ký tự | 200 `AlertDetail` | 404 thiếu bản ghi, 422 ID sai, 503 PostgreSQL |
| `PATCH /alerts/{alert_id}/feedback` | ID và JSON `FeedbackRequest` | 200 `AlertDetail` sau cập nhật | 404 không tìm thấy, 422 thân yêu cầu sai, 503 PostgreSQL |

| Query của `GET /alerts` | Kiểu và quy tắc |
|---|---|
| `from`, `to` | datetime có múi giờ, đổi sang epoch giây, khoảng `[from,to)` và `from < to` khi có cả hai |
| `source`, `detector`, `alert_type` | Chuỗi tùy chọn |
| `severity`, `status` | Có thể lặp tham số, dùng các giá trị CHECK tại mục 4.2 |
| `min_severity_score`, `min_score` | Số nguyên 1–4 và số thực hữu hạn |
| `sort` | `ts_desc` mặc định, `ts_asc` hoặc `severity_desc` |
| `limit`, `offset` | Mặc định 50 và 0, giới hạn 1–500 và offset không âm |

Ví dụ `GET /alerts?source=bgl&severity=HIGH&severity=CRITICAL&status=OPEN&limit=20` khi không có bản ghi phù hợp trả về

```json
{"total": 0, "limit": 20, "offset": 0, "items": []}
```

`AlertSummary` trả ID, hai mốc thời gian, nguồn, detector, loại, mức và điểm mức, điểm phát hiện, ngưỡng, tiêu đề, mã Playbook, trạng thái và nhãn vận hành. `AlertDetail` bổ sung mô tả, Evidence, khóa gộp, thời điểm tạo, ghi chú, thời điểm rà soát, `playbook` và `loki_query`. `LokiQuery` gồm `logql, start, end, start_epoch, end_epoch`. Khi không dựng được khoảng hợp lệ, API giữ chi tiết và trả `loki_query=null`.

Ví dụ thân yêu cầu `PATCH /alerts/{alert_id}/feedback` sau khi xác minh log gốc

```json
{"status": "ACK", "operator_label": "TRUE_POSITIVE", "operator_note": "Đã đối chiếu log gốc trong cửa sổ cảnh báo."}
```

Chỉ cập nhật các trường gửi lên và đặt `reviewed_at=CURRENT_TIMESTAMP`. Phải gửi ít nhất một trường, không chấp nhận khóa lạ. `operator_note` tối đa 2.000 ký tự. Có thể gửi null để xóa nhãn hoặc ghi chú, `status` không được null. Điểm và Evidence được giữ nguyên. Ví dụ phản hồi 404 nếu ID không tồn tại

```json
{"detail": "Không tìm thấy alert"}
```

**Nạp hiện hành (PR `#131`).** Router kiểm tra `source` (`422`) và trạng thái bận (`409` nếu đang có job `QUEUED`/`RUNNING`), làm sạch tên tệp, ghi từng khối 1 MiB vào `data/incoming/<job_id>/` (giới hạn mặc định 200 MiB). Khi lấy tối đa 1.000 dòng không rỗng, router kiểm tra byte NUL, giải mã UTF-8 hoặc Latin-1 và thử `RX.match`. Mẫu rỗng, có NUL hoặc tỷ lệ không khớp **lớn hơn** 20% bị từ chối (`400`). Thư mục tạm được dọn khi thất bại. Khi hợp lệ, router dùng `try_add_if_idle()` đăng ký job, trả HTTP `202` với `status: "QUEUED"` và xếp `_run_ingest_job` chạy nền qua `BackgroundTasks` gọi `run_bgl_pipeline()` (ghi PostgreSQL + tùy chọn Loki, `check_overlap=True`, `on_overlap="error"`). Job chuyển `RUNNING` → `DONE` (kèm `summary`) hoặc `FAILED` (kèm `error`; riêng `PipelineExecutionError` sau khi đã commit PG giữ lại `summary` để hỗ trợ chạy bù `--loki-skip-pushed`).

`JobStore` lưu trong RAM từng tiến trình (cần chạy Uvicorn 1 worker). Khởi động lại có thể mất tra cứu dù tệp còn trên volume. Lưu bền `ingest_jobs` trong PostgreSQL là mục mở rộng giai đoạn sau.

### 6.2. Grafana và provisioning

`config/grafana/datasources.yaml` đặt `vnpt-postgres` tại `postgres:5432` với user do Compose cấp là `p7_grafana` và `vnpt-loki` tại `http://loki:3100`. Ba provider `p6.yaml`, `p7.yaml`, `p8.yaml` dưới `config/grafana/provisioning/dashboards/` dùng `allowUiUpdates: false`. Nguồn cấu hình là các tệp JSON trong `config/grafana/dashboards/`.

| Dashboard và UID | Thiết kế đã triển khai |
|---|---|
| P6 – `p6-sample-alerts` | 8 panel gồm tổng, OPEN, HIGH, CRITICAL, diễn biến theo thời gian, phân bố severity, detector và danh sách. Lọc `source`, `severity` và thời gian. Bảng giới hạn 200 bản ghi và dẫn sang P7 theo `alert_id`. |
| P7 – `p7-alert-detail` | 4 panel thông tin, cửa sổ, Evidence, Top features và annotation đánh dấu sự cố. SQL dựng `loki_url` từ biên hợp lệ để mở Explore. Panel hiện hiển thị `playbook_id`. Render Markdown trực tiếp thuộc giai đoạn sau. |
| P8 – `p8-log-exploration` | 1 panel kết quả, truy vấn `${logql:raw}` trên Loki, tối đa 500 dòng. Chọn khoảng UTC của BGL trước khi truy vấn. |

Cả ba dashboard đặt UTC. Khi bảng P6 có cảnh báo nhưng Explore trống, kiểm tra thứ tự biên, múi giờ, trạng thái push và flush trước khi kết luận log bị mất. Giới hạn hiển thị của bảng hoặc panel không phản ánh tổng số bản ghi.

## Chương 7. Triển khai, bảo mật và vận hành (TASK-07)

### 7.1. Docker Compose

```mermaid
flowchart TD
  H["Máy phát triển và CLI"]
  H --> G["Grafana 127.0.0.1:3000"]
  H --> A["API profile api 127.0.0.1:8000"]
  H --> P["PostgreSQL 127.0.0.1:5432"]
  H --> L["Loki 127.0.0.1:3100"]
  G -->|SQL chỉ đọc| P
  G -->|LogQL| L
  A -->|SQL| P
  A -->|Readiness| L
  P --> VP["postgres_data"]
  L --> VL["loki_data"]
  G --> VG["grafana_data"]
  A --> VA["api_incoming"]
  C["Cấu hình gắn chỉ đọc"] --> G
  C --> L
  I["DDL và script tạo role"] --> P
```

Các địa chỉ trên là cổng công bố trên host mặc định. Container gọi nhau bằng tên dịch vụ trong mạng Compose. CLI chạy trên máy phát triển.

| Dịch vụ và image | Cổng host → container | Volume và kiểm tra sức khỏe |
|---|---|---|
| `postgres` – `postgres:16-alpine` | 5432 → 5432 | `postgres_data:/var/lib/postgresql/data`. `pg_isready` mỗi 5 giây, timeout 5 giây, 10 lần thử |
| `loki` – `grafana/loki:2.9.2` | 3100 → 3100 | `loki_data:/loki`, lưu filesystem, schema v11, boltdb-shipper. Chưa có healthcheck Compose |
| `grafana` – `grafana/grafana:11.5.2` | 3000 → 3000 | `grafana_data:/var/lib/grafana`, chờ PostgreSQL healthy. Chưa có healthcheck Compose |
| `api` – `n310-api:local` theo profile `api` | 8000 → 8000 | `api_incoming:/app/data/incoming` và `./models:/app/models:ro` (`MODEL_BUNDLE_DIR=/app/models/bgl`). Dockerfile dùng `python:3.11-slim` và HEALTHCHECK gọi `/health`. Chờ PostgreSQL healthy |

Kiểm tra HTTP của image API có thể thành công cả khi thân phản hồi ghi `degraded`. Cần đọc hai cờ phụ thuộc trước buổi demo. Compose chưa đặt `mem_limit` hay giới hạn CPU. Chưa có số đo peak RAM cho toàn stack.

| Overlay kiểm thử | Cơ sở dữ liệu | Cổng host theo thứ tự PostgreSQL, Loki, Grafana, API |
|---|---|---|
| `docker-compose.p6.yml` | `vnpt_log_p6` | 25432, 23100, 23000, 28000 |
| `docker-compose.p7.yml` | `vnpt_log_p7` | 35432, 33100, 33000, 38000 |

Dùng project Compose riêng cho từng bộ fixture để tách volume. P7 khai báo `p7-test` và yêu cầu cung cấp mật khẩu riêng. Overlay đổi cổng bằng `!override`. Cổng API chỉ có khi kích hoạt profile tương ứng.

### 7.2. Bảo mật và cấu hình

`src/service/config.py` ưu tiên biến môi trường của tiến trình, sau đó đến `.env` ở gốc dự án rồi mới dùng mặc định. `get_settings()` có cache. Khi thay đổi cấu hình cần nạp lại tiến trình. Các giá trị mật khẩu mẫu chỉ dùng cục bộ.

| Biến | Nguồn và ý nghĩa |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER` | `.env.example` và API mặc định `vnpt_log`, `vnpt` cho ứng dụng |
| `POSTGRES_PASSWORD` | Mật khẩu DB ứng dụng. API độc lập mặc định chuỗi rỗng nếu thiếu, Compose có giá trị mẫu riêng |
| `P7_GRAFANA_DB_PASSWORD` | Mật khẩu cho `p7_grafana`, phải khác mật khẩu ứng dụng. Compose ánh xạ thành `POSTGRES_PASSWORD` trong container Grafana |
| `GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD` | Tài khoản quản trị giao diện, chuyển thành `GF_SECURITY_ADMIN_USER` và `GF_SECURITY_ADMIN_PASSWORD` |
| `POSTGRES_HOST`, `POSTGRES_PORT` | API trên host dùng `127.0.0.1` và 5432. Trong Compose dùng `postgres` và 5432 |
| `LOKI_URL` | API trên host dùng `http://127.0.0.1:3100`, trong Compose dùng `http://loki:3100` |
| `INGEST_MAX_MB`, `INGEST_SAMPLE_LINES`, `INGEST_MAX_BAD_RATIO` | Mặc định 200, 1.000 và 0,2. Giới hạn byte tính theo 1.024 × 1.024 |
| `INGEST_DIR` | Mặc định `data/incoming` dưới gốc dự án |
| `LOKI_PORT`, `GRAFANA_PORT`, `API_PORT`, `API_IMAGE`, `MODEL_BUNDLE_DIR` | Biến Compose chọn cổng host, image và đường dẫn bundle mô hình trong container (`/app/models/bgl`), mặc định theo mục 7.1 |

Compose cơ sở chỉ truyền một số biến vào API. Muốn đổi `INGEST_*` trong container cần truyền rõ các biến đó. `vnpt` phục vụ thao tác ghi, dashboard dùng tài khoản tách biệt. Container API chạy Uvicorn với `appuser` không phải root. API chưa có xác thực, Loki đặt `auth_enabled: false` và datasource PostgreSQL dùng `sslmode: disable`. Chỉ sử dụng trong môi trường cục bộ cách ly. Cổng host gắn loopback dù Uvicorn lắng nghe mọi giao diện bên trong container.

`.gitignore` loại `.env`, dữ liệu thô, upload, mô hình và nhiều tệp sinh ra, có ngoại lệ cho CSV episode chuẩn. `.dockerignore` loại dữ liệu, báo cáo, tests, Git và tệp môi trường bí mật khỏi ngữ cảnh build, giữ `.env.example`. Quy tắc bỏ qua tệp không bảo vệ bản sao đã được chia sẻ.

**Mục tiêu cho dữ liệu VNPT.** Xác nhận quyền sử dụng và phạm vi trường cần thiết. Xử lý trong vùng cách ly, thay định danh host, IP và thuê bao bằng mã nhất quán, loại thông tin xác thực, rà soát cả message, quarantine, Evidence và ví dụ lỗi API. Tách bảng ánh xạ khỏi tập phân tích. Kiểm tra khả năng tái nhận dạng, duyệt mẫu, quy định người được truy cập và thời hạn lưu trước khi nạp bản ẩn danh. Không gửi log thật cho dịch vụ AI bên ngoài.

### 7.3. Khởi tạo, vận hành, migration và CI/CD

**Khởi tạo.** Chuẩn bị `.env` từ `.env.example` với mật khẩu riêng, kiểm tra cấu hình và khởi động. Các lệnh dưới đây là hướng dẫn tái hiện trong môi trường được cấp phép.

```sh
docker compose config --quiet
docker compose --profile api up -d --build
docker compose ps
```

Với volume PostgreSQL trống, các hook `01-init.sql` và `02-p7-grafana-role.sh` chạy theo thứ tự. Với volume hiện hữu, thay đổi tệp hoặc khởi động lại không tự cập nhật schema. Sao lưu, đối chiếu cột, constraint, chỉ mục, hàm và quyền hiện tại với DDL, thử migration trên bản sao và áp dụng phần chênh lệch có kiểm soát. Xác minh lại khả năng SELECT của Grafana và ghi phản hồi của API. `CREATE TABLE IF NOT EXISTS` không tự bổ sung cột thiếu. Không xóa volume để nâng cấp.

**CLI vận hành.** Cài môi trường từ một tệp duy nhất `requirements.txt`. Ví dụ sau minh họa cú pháp với hai đường dẫn do người vận hành cung cấp. Chọn tệp suy luận nằm sau phần huấn luyện khi đánh giá.

```sh
python scripts/run_pipeline.py fit-bundle --input TRAIN.csv --bundle-dir models/bgl --train-ratio 0.8 --buffer-gap-mins 60
python scripts/run_pipeline.py run --csv INFERENCE.csv --bundle-dir models/bgl --write-pg --push-loki --on-overlap error
```

1. `fit-bundle` chia dữ liệu đầu vào theo tỷ lệ Train, có thể dùng `--episodes`. `run` nhận một trong `--log` và `--csv`. Hai cờ ghi kho mặc định tắt. Có thể dùng `--out-alerts-json` để xuất cảnh báo. Không bật `--include-ground-truth` cho vận hành thông thường.
2. Chuẩn hóa và xác định biên. Khi kiểm tra overlap, truy vấn `log_windows` theo nguồn và khoảng epoch trước bước tính detector. Ngay cả chạy chỉ đẩy Loki cũng cần kết nối PostgreSQL khi kiểm tra được bật. `--on-overlap error` mặc định dừng nếu giao khoảng. `--no-overlap-check` bỏ lớp kiểm tra này, có nguy cơ trùng log.
3. Tính cửa sổ, phát hiện, gộp và chuyển hàng DB trước các thao tác ghi kho. Với `--on-overlap allow` và khoảng trùng, `check_replay_compatibility` đối chiếu bộ đếm, cửa sổ có log bị thiếu và sự cố bị cắt hoặc đổi ID khi dịch biên. Phát lại đầy đủ lô, tránh chia giữa cửa sổ hoặc sự cố. `--start-line` chỉ định vị dòng, không tự bảo toàn biên nghiệp vụ.
4. Trong giao dịch PostgreSQL, `upsert_log_windows` dùng `ON CONFLICT (source, window_start_utc) DO UPDATE`. `insert_alerts` dùng `ON CONFLICT (alert_id) DO NOTHING` để giữ phản hồi đã có. Kích thước khối PG mặc định 1.000. Nếu ghi thất bại thì rollback.
5. Sau commit mới đẩy Loki theo lô mặc định 5.000 dòng và flush. Không có giao dịch nguyên tử xuyên hai kho. Nếu push hoặc flush lỗi, giữ nguyên dữ liệu PG, đọc số dòng đã gửi và trạng thái flush, đối soát Loki theo thời gian và stream trước khi nạp bù. Không suy ra Loki đã đủ từ việc API thấy cảnh báo.

**CI/CD.** `.github/workflows/ci.yml` chạy cho PR vào `main` và qua `workflow_call`. Bốn job là `lint-and-config` (Ruff và kiểm tra cấu hình), `unit-tests` (pytest), `integration-postgres-smoke` (API với PostgreSQL kèm kiểm tra đối chiếu Python/SQL `tests/test_alert_links_sql_parity.py` qua `N310_TEST_PG_DSN`), `docker-build-check` (build và kiểm tra provisioning). `.github/workflows/cd.yml` kích hoạt khi push `main`, tag `v*.*.*` hoặc gọi thủ công. Job `verify` dùng lại CI, sau đó `build-and-publish` kiểm tra image cục bộ và phát hành lên GHCR theo metadata nhánh, phiên bản và SHA. Khi rollback, đặt `API_IMAGE` về tag `sha-<commit>` đã phát hành trên GHCR, kéo image, tạo lại API không build và kiểm tra `/health` cùng truy vấn alert. Khôi phục image không hoàn tác thay đổi schema.

## Chương 8. Kiểm thử và xác minh thiết kế (TASK-08)

### 8.1. Kiểm thử đơn vị, hợp đồng và chống rò rỉ

Danh mục dưới đây gồm 40 tệp. Mỗi tên trong cột cuối được ghép theo mẫu `tests/test_<tên>.py`.

| Nhóm | Số tệp | Tên rút gọn |
|---|---:|---|
| Dữ liệu và chia tập | 6 | `template_extractor`, `window_features`, `splitter`, `splitter_contract_fixes`, `pre_k11_fixes`, `synthetic_fault_injection` |
| Detector và thực nghiệm | 9 | `rule_fatal`, `rule_template`, `zscore_baseline`, `baseline_validation`, `isolation_forest`, `isolation_forest_detector`, `if_evidence`, `h7_experiment_tune`, `evaluation` |
| Cảnh báo và Playbook | 7 | `alert_factory`, `dedup`, `evidence`, `evidence_regressions`, `severity`, `playbooks`, `playbook_loader` |
| Bundle, pipeline và lưu trữ | 6 | `model_bundle`, `bundle_rule_thresholds`, `detector_bridge`, `bgl_pipeline`, `pg_alerts`, `loki_client` |
| API, SQL và biên truy vấn | 9 | `alert_links`, `alert_links_sql_parity`, `alert_query_builder`, `api_alerts`, `api_alert_detail`, `api_alert_loki_bounds`, `api_health`, `api_ingest`, `api_ingest_pipeline` |
| Grafana | 3 | `grafana_dedup`, `grafana_provisioning`, `p6_alert_overview` |

**Bằng chứng đóng băng** 

```text
TREE_HASH: c5826827967e8bc2d8aad91742a2c7d20a2a4048
EXIT_CODE: 0
collected 921 items
888 passed, 33 skipped, 3 warnings in 44.17s
```

| Nhóm integration bị bỏ qua | Số ca | Điều kiện còn thiếu theo log |
|---|---:|---|
| Đối chiếu hàm SQL và Python | 1 | `N310_TEST_PG_DSN` (đã chạy trên CI `integration-postgres-smoke`) |
| P7 và gộp sự cố | 20 | Stack P7 riêng và `P7_COMPOSE_TEST=1` |
| Provisioning P12 | 4 | Stack P12 riêng và `P12_COMPOSE_TEST=1` |
| Tổng quan P6 | 8 | Fixture trên stack nghiệm thu riêng và `P6_OVERVIEW_TEST=1` |

Tổng 888 + 33 = 921. `EXIT_CODE: 0` không xác nhận 33 ca tích hợp đã chạy cục bộ. Kiểm tra `git status --short tests/` và `git diff HEAD -- tests/` không ghi nhận thay đổi.

### 8.2. Độ bền vững với lỗi tổng hợp

`scripts/generate_synthetic_faults.py` tạo dữ liệu cơ sở có thể tái lập, mặc định 120 dòng với seed 42. `tests/test_synthetic_fault_injection.py` kiểm tra schema, tính tái lập, đầu vào sai và tác động đã định.

| Kịch bản | Hàm | Bất biến cần kiểm tra |
|---|---|---|
| Missing segment | `inject_missing_segment` | Chỉ bỏ đoạn thời gian được chọn, thay đổi số dòng trong cửa sổ liên quan |
| Duplicate logs | `inject_duplicates` | Thêm bản sao chính xác của dòng được chỉ định |
| Timestamp shift | `inject_timestamp_shift` | Chỉ thay mốc thời gian của các dòng được chọn |

**Cần bổ sung** kịch bản log storm và kiểm thử end-to-end đưa dữ liệu đã tiêm lỗi qua cả ba nhóm Rule, Baseline và IF để so sánh cảnh báo, báo nhầm và độ ổn định. Kiểm thử bộ sinh hiện tại chưa xác nhận khả năng phát hiện từng loại lỗi.

### 8.3. Hồi quy, smoke test và cài đặt sạch

- **PR #122.** Kiểm tra `f_n_rare_tpl_lines` tại biên tần suất Train, loại ID rỗng và OOV. Đối chiếu `test_pre_k11_fixes.py`, `test_window_features.py` và `test_rule_template.py`.
- **PR #125.** `test_bgl_pipeline.py` kiểm tra CSV thiếu nhãn bị từ chối trước splitter, lỗi tính toán xảy ra trước giao dịch ghi và push, rollback khi insert lỗi, báo cáo phần đã ghi sau commit và từ chối replay không tương thích. `test_pg_alerts.py` kiểm tra tầng SQL.
- **Smoke test.** `scripts/ci_smoke_test.py` kiểm tra health và kết nối PostgreSQL, tạo bản ghi thử, đọc danh sách và chi tiết, kiểm tra LogQL, PATCH phản hồi rồi đọc lại và dọn bản ghi. Phép thử này không xác minh toàn bộ dữ liệu Loki.
- **Cài đặt sạch.** Chưa có báo cáo nghiệm thu end-to-end độc lập trên máy mới. Khi nghiệm thu cần ghi nhận phiên bản, tài nguyên, volume mới cách ly, kết quả khởi tạo role, huấn luyện và chạy CLI, đối soát hai kho, P6 → P7 → Explore/P8 và phản hồi API sau khi đọc lại.

### 8.4. Ma trận truy vết yêu cầu

Tên tệp kiểm thử trong bảng dùng cùng quy ước rút gọn ở mục 8.1. Trạng thái phản ánh phạm vi bằng chứng.

| Mã | Thành phần thiết kế | Test hoặc bằng chứng | Trạng thái |
|---|---|---|---|
| FR-01 | IC-1, IC-2, parser (4.1, 5.1) | Báo cáo parser và episodes, `bgl_pipeline` | Đã triển khai (PoC BGL) |
| FR-02 | Drain3 và cửa sổ (5.2–5.3) | `template_extractor`, `window_features`, H6 | Đã triển khai (PoC BGL) |
| FR-03 | Bundle và năm detector (5.4, 5.6) | `detector_bridge`, `model_bundle`, `evaluation`, H7 và P2 | Đã triển khai (PoC BGL) |
| FR-04 | IC-5, Alert Engine, PostgreSQL (4.2, 4.4, 5.5) | `alert_factory`, `severity`, `dedup`, `evidence`, `pg_alerts` | Đã triển khai (PoC BGL) |
| FR-05 | CLI và ingest (6.1, 7.3) | `api_ingest`, `api_ingest_pipeline`, `bgl_pipeline`, H9 | Đã triển khai (PoC BGL — CLI + `BackgroundTasks` + HTTP `409`; lưu bền `ingest_jobs` thuộc mở rộng) |
| FR-06 | Dashboard, liên kết và feedback (6.1–6.2) | `api_alert_detail`, `alert_links`, `grafana_provisioning`, smoke test | Một phần, P7 mới có mã Playbook |
| FR-07 | Adapter và detector mở rộng (5.1, 5.4) | YAML và Playbook chỉ mô tả hai loại spike, chưa có bằng chứng chạy nguồn mới hay AI | Mở rộng giai đoạn sau |
| NFR-01 | Streaming và xử lý lô (5.1, 5.7) | Parser, H6, H9 | Một phần, thiếu peak RAM toàn stack |
| NFR-02 | Chia thời gian và reset (5.2, 5.6) | `splitter`, `splitter_contract_fixes`, `model_bundle`, fingerprint P2 | Đã triển khai (PoC BGL), cần đối soát fold H7 |
| NFR-03 | Phân quyền và giới hạn truy cập (7.2) | Script tạo role, Compose, `grafana_provisioning` | Một phần, API chưa có auth và chưa nghiệm thu dữ liệu thật |
| NFR-04 | OOV, UUIDv5 và replay (4.4, 7.3) | `pre_k11_fixes`, `pg_alerts`, `bgl_pipeline`, `loki_client` | Đã triển khai cho BGL và PG, Loki cần đối soát |
| NFR-05 | Hợp đồng module và CI/CD (3.4, 7.3) | Hai workflow, `ci_smoke_test.py` và kiểm thử provisioning | Một phần, chưa xác minh đa nguồn và cài sạch độc lập |

## Phụ lục. Checklist rà soát và lưu ý kỹ thuật (TASK-09)

### A. Các điểm cần rà soát trước đóng gói

- [x] **Dependency API.** Đã hợp nhất `requirements-api.txt` vào `requirements.txt` (khai báo đủ `pandas`, `PyYAML`, `numpy`, `drain3`, `scikit-learn`, `fastapi`, `psycopg[binary]`, `pytest`) và xóa `requirements-api.txt` (`TASK-DEBT-01`).
- [x] **Dọn script MVP cũ.** Đã xóa `demo_train_visual.py`, `mvp_step2_windows.py`, `mvp_step3_models.py` khỏi thư mục gốc và `.dockerignore` (`TASK-DEBT-02`).
- [x] **Dữ liệu tổng hợp.** Đã đồng bộ `SEVERITY_MAP` trong `scripts/generate_synthetic_faults.py` theo `src/parser/bgl_parse_v2.py` (`FAILURE = 1`, `SEVERE = 2`), thống nhất với bảng `severity_norm` ở mục 4.1.
- [ ] **Episode.** Ghi cả đường dẫn và gap trong biên bản. Dùng `data/processed/bgl_episodes.csv` 900 giây cho splitter hiện tại, tránh nhầm bản 300 giây trong `reports/`.
- [ ] **Kiểm tra ingest.** Regex trên mẫu không xác nhận lịch hợp lệ và không kiểm tra phần còn lại của tệp. Chỉ kết luận chất lượng sau parser đầy đủ và thống kê quarantine.
- [ ] **DDL và số liệu.** Đối chiếu 17 cột thực của `log_windows`, kiểm tra lại fold episode H7 và giữ bảng đánh giá cũ ngoài kết quả hiện hành.
- [ ] **Nghiệm thu.** Lưu bằng chứng riêng cho các ca integration còn thiếu, peak RAM toàn stack và cài đặt sạch. Giữ các mục mở rộng tách khỏi phần demo đã chạy.

### B. Hướng dẫn biên tập Word/PDF cho Duy Khang

1. Áp dụng Heading 1 cho chương, Heading 2–3 cho tiểu mục và tạo lại mục lục tự động. Giữ nhánh, commit và TREE_HASH ở trang thông tin.
2. Render từng khối Mermaid bằng trình hỗ trợ Mermaid, xuất SVG để giữ độ nét. Đánh số bảy hình theo thứ tự ca sử dụng, kiến trúc, huấn luyện, nạp log, điều tra, ERD và triển khai. Kiểm tra nét đứt, dấu tiếng Việt và chiều mũi tên khi in.
3. Chuyển công thức LaTeX sang Equation của Word hoặc định dạng toán tương đương. Kiểm tra căn thức MCC, chỉ số dưới, dấu bất đẳng thức và dấu ±.
4. Lặp tiêu đề bảng khi sang trang, dùng trang ngang cho ma trận truy vết hoặc ERD nếu cần. Giữ nguyên tên cột, dấu gạch dưới, mã HTTP và đơn vị. Đối chiếu lại các dòng đánh dấu chưa cung cấp trước khi xuất PDF.
