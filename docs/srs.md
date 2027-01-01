# N3.10 — Đặc tả yêu cầu phần mềm (SRS)

**Đề tài:** Phát hiện bất thường trong log và dữ liệu vận hành mạng.

**Đơn vị:** Trường Đại học Giao thông Vận tải TP. Hồ Chí Minh (UTH) – VNPT NET.

**Nhóm:** N3.10 | **Tài liệu:** Bản nhóm chốt — N3.10-SRS.

**Giảng viên hướng dẫn:** Lê Văn Quốc Anh.

**Mentor/PM VNPT NET:** VNPT Net 1.

**Sinh viên thực hiện:**

- Nguyễn Anh Kiệt (Lead)
- Nguyễn Minh Huy
- Nguyễn Phạm Thiên Phước
- Lý Duy Khang

Đặc tả yêu cầu, dữ liệu và baseline phát hiện bất thường.

[SRS](srs.md) | [SAD](system_analysis_and_design.md) | [Test Plan](test_plan.md)

**Tài liệu kỹ thuật đối chiếu:** [SAD tại mốc freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/system_analysis_and_design.md) | [Giao thức đánh giá](evaluation_framework.md) | [Test Plan K16 tại mốc freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md) | [Freeze manifest K17](bgl_freeze_manifest.md).

> Bản Markdown chuyển từ tệp Word `SRS_N3_10(1).docx` do nhóm chốt. Nội dung và trạng thái nghiệm thu giữ theo tài liệu gốc; không thay thế các hợp đồng kỹ thuật chuẩn tại `docs/`. Chỉ điều chỉnh định dạng đọc trên GitHub, mục lục và liên kết, không công bố MSSV hoặc trang bìa in.

## Kiểm soát tài liệu

Thông tin định danh

| **Thuộc tính** | **Nội dung** |
| --- | --- |
| **Mã tài liệu** | N3.10-SRS |
| **Tên hệ thống** | Detect Anomaly Network Log |
| **Repository** | anhkiet7879/detect-anomaly-network-log |
| **Mốc nguồn** | PR \#132, snapshot ca0a12426e1cd33ce9375eb4e8bf9665b853c042 |
| **Mốc đóng băng mục tiêu** | bgl-freeze-v1.0; ngày trong manifest: 25/12/2026. Xác nhận tag/SHA chính thức trước nghiệm thu. |
| **Người sử dụng** | Hội đồng, GVHD, mentor, nhóm phát triển, kiểm thử viên và kỹ sư vận hành. |
| **Trạng thái** | Dự thảo nâng cấp; không thay thế biên bản nghiệm thu hoặc kết quả chạy thực nghiệm mới. |

### Quy ước quản lý yêu cầu

FR-01 đến FR-07 và NFR-01 đến NFR-05 giữ nguyên mã từ tài liệu phân tích và thiết kế. Hậu tố .01, .02… là phân rã yêu cầu chi tiết được bổ sung cho SRS này, không phải mã task mới. P0 là chức năng cốt lõi; P1 là chức năng hoàn thiện vận hành; Future là phạm vi giai đoạn sau.

“Đã triển khai” là trạng thái mô tả trong snapshot tài liệu/mã nguồn; “Một phần” chỉ phần đã nối và phần còn thiếu; “Đạt” chỉ được sử dụng khi có bằng chứng kiểm thử phù hợp với commit/tag nghiệm thu. Mọi số liệu được phân biệt thành thống kê dataset, tham số cấu hình, kết quả báo cáo và ví dụ tính toán minh họa.

## Mục lục

- [1. Giới thiệu và bối cảnh bài toán](#1-giới-thiệu-và-bối-cảnh-bài-toán)
- [2. Tổng quan hệ thống và ca sử dụng](#2-tổng-quan-hệ-thống-và-ca-sử-dụng)
- [3. Đặc tả yêu cầu chức năng](#3-đặc-tả-yêu-cầu-chức-năng)
- [4. Đặc tả yêu cầu phi chức năng](#4-đặc-tả-yêu-cầu-phi-chức-năng)
- [5. Đặc tả dữ liệu và chất lượng dữ liệu](#5-đặc-tả-dữ-liệu-và-chất-lượng-dữ-liệu)
- [6. Đặc tả baseline và mô hình phát hiện](#6-đặc-tả-baseline-và-mô-hình-phát-hiện)
- [7. Giao thức thực nghiệm và chỉ số đánh giá](#7-giao-thức-thực-nghiệm-và-chỉ-số-đánh-giá)
- [8. Đặc tả giao diện, lưu trữ và tích hợp](#8-đặc-tả-giao-diện-lưu-trữ-và-tích-hợp)
- [9. Quản lý cấu hình, đóng băng và tái lập](#9-quản-lý-cấu-hình-đóng-băng-và-tái-lập)
- [10. Ma trận truy vết và nghiệm thu](#10-ma-trận-truy-vết-và-nghiệm-thu)
- [11. Giả định, giới hạn, rủi ro và hướng mở rộng](#11-giả-định-giới-hạn-rủi-ro-và-hướng-mở-rộng)
- [Phụ lục A. Bảng cấu hình và tài liệu tham chiếu](#phụ-lục-a-bảng-cấu-hình-và-tài-liệu-tham-chiếu)

### Tóm tắt nội dung

Tài liệu đặc tả một hệ thống thử nghiệm AIOps/Observability dựa trên log BGL. Hệ thống chuyển log thô thành sự kiện chuẩn hóa, tổng hợp theo cửa sổ 5 phút, tính điểm bất thường bằng ba tầng phát hiện, tạo cảnh báo có bằng chứng giải thích, lưu trữ và hỗ trợ điều tra. Phần thực nghiệm sử dụng ba detector tham chiếu, chia dữ liệu theo thời gian và đợt sự cố, kiểm soát rò rỉ dữ liệu và đánh giá bằng Precision, Recall, F1, Accuracy và MCC.

Tài liệu không tự đặt mục tiêu F1, latency, throughput hay kết luận mô hình nào tốt nhất khi chưa có báo cáo kết quả trên cùng tập Test và biên bản thống nhất với GVHD/mentor.

## 1. Giới thiệu và bối cảnh bài toán

### 1.1. Bối cảnh và vấn đề nghiên cứu

Trong vận hành mạng, một sự cố có thể phát sinh nhiều dòng log từ nhiều node và component. Việc đọc thủ công từng dòng làm tăng thời gian điều tra, trong khi chỉ dựa vào mức log nghiêm trọng có thể bỏ sót thay đổi bất thường về lưu lượng hoặc tương quan nhiều đặc trưng. Hệ thống được thiết kế để biến các dòng log rời rạc thành cửa sổ định lượng, so sánh với hành vi nền và cung cấp ngữ cảnh để người vận hành xác minh.

### 1.2. Mục tiêu

- Chuẩn hóa dữ liệu và giữ khả năng truy nguyên đến dòng log gốc; phân lập các dòng không hợp lệ.

- Tạo đặc trưng thống kê và template, phát hiện bất thường bằng Rule, robust Z-score và Isolation Forest; bảo toàn quy tắc chống leakage.

- Cung cấp cảnh báo nhất quán, giảm bão cảnh báo bằng deduplication, hiển thị evidence và liên kết log gốc.

- Xây dựng khung đánh giá có thể tái lập, so sánh detector trên cùng fold, phân tích báo nhầm và bỏ sót.

### 1.3. Phạm vi và ranh giới

Sản phẩm hiện là PoC Core BGL chạy cục bộ. Phạm vi được xác định theo tài liệu thiết kế Mốc 3, không đại diện cho hệ thống sản xuất VNPT NET.[^1]

Bảng 1. Ranh giới nghiệm thu

| **Trong phạm vi** | **Ngoài phạm vi hiện tại** |
| --- | --- |
| **Log BGL; CLI fit/run; upload BGL qua API; 5 phút; 5 detector vận hành; 3 detector đánh giá.** | Luồng dữ liệu VNPT production, OpenSSH/TelecomTS đầy đủ, streaming thời gian thực quy mô lớn. |
| **Alert/Evidence, dedup, playbook, PostgreSQL/Loki, Grafana, feedback.** | Tự động khắc phục thiết bị, xác thực/phân quyền production, lưu bền job, tự động tuning/AI tự quyết định. |

## 2. Tổng quan hệ thống và ca sử dụng

### 2.1. Tác nhân và mục tiêu sử dụng

Bảng 2. Vai trò nghiệp vụ (chưa phải RBAC)

| **Tác nhân** | **Mục tiêu** | **Phạm vi** |
| --- | --- | --- |
| **NOC/SOC Operator** | Xem, lọc, mở alert; đối chiếu log; ghi nhận feedback. | API và Grafana |
| **System/ML/Data Admin** | Chuẩn bị dữ liệu, huấn luyện bundle, ingest, kiểm tra storage. | CLI, FastAPI, Docker |
| **Independent Tester** | Kiểm tra hợp đồng, leakage, metrics, freeze, FP/FN. | pytest, runner, báo cáo |
| **GVHD/Mentor** | Đánh giá phương pháp, minh chứng và giới hạn. | Tài liệu, báo cáo |

### 2.2. Luồng dữ liệu ở mức hệ thống

Bảng 3. Luồng và hợp đồng giao tiếp

| **Bước** | **Đầu vào → đầu ra** | **Thành phần** |
| --- | --- | --- |
| **1. Chuẩn hóa** | BGL.log → 12 trường Common Log Schema; quarantine | parser (IC-1) |
| **2. Xây dựng dataset** | Log chuẩn → episode / cửa sổ A, B | features, templates (IC-2/3) |
| **3. Phát hiện** | Fit Train → bundle; predict Test hoặc log mới → nhãn/score | models, evaluation, pipeline (IC-4) |
| **4. Tạo sự cố** | Dự đoán → AlertRecord, evidence và nhóm cảnh báo | alert (IC-5) |
| **5. Vận hành** | Alert/cửa sổ → PostgreSQL; log → Loki; API/Grafana → operator | storage, service, loki |

Luồng đánh giá offline không ghi PostgreSQL/Loki. Luồng vận hành chỉ dùng bundle phù hợp; khi bật cả hai kho, commit PostgreSQL trước rồi gửi Loki. Grafana đọc trực tiếp datasource; API không nằm trên đường truy vấn Grafana.

### 2.3. Đặc tả ca sử dụng

Bảng 4. Ca sử dụng UC-01 đến UC-03

| **Thuộc tính** | **UC-01 – Chuẩn bị và huấn luyện** | **UC-02 – Nạp log** | **UC-03 – Điều tra cảnh báo** |
| --- | --- | --- | --- |
| **Tác nhân** | Admin/ML | Admin | Operator |
| **Tiền điều kiện** | Log hợp lệ, nhãn Train, config phù hợp. | Bundle và DB sẵn sàng; file BGL; không có job hoạt động. | Có alert được lưu; datasource kết nối. |
| **Kích hoạt** | Gọi fit-bundle. | POST /ingest. | Lọc P6 hoặc GET /alerts. |
| **Luồng chính** | Chuẩn hóa → chia Train/Test → lọc Train sạch → học → lưu bundle. | Kiểm tra upload → 202/job_id → RUNNING → chạy pipeline → lưu → DONE. | Chọn alert_id → đọc evidence/playbook → mở LogQL đúng khoảng. |
| **Ngoại lệ** | Nhãn thiếu, config sai, dữ liệu không hợp lệ: dừng, báo lỗi. | 409 nếu đang bận; 4xx upload sai; FAILED nếu lỗi xử lý. | 404 ID không có; 503 DB lỗi; thiếu Loki query vẫn trả chi tiết hợp lệ. |
| **Hậu điều kiện** | Bundle có metadata/phiên bản. | Job summary hoặc error; có thể đã commit PG nếu Loki lỗi. | Người vận hành có căn cứ điều tra, chưa tự kết luận nguyên nhân. |

Bảng 5. Ca sử dụng UC-04, UC-05

| **Thuộc tính** | **UC-04 – Feedback** | **UC-05 – Đánh giá độc lập** |
| --- | --- | --- |
| **Tiền điều kiện** | Alert tồn tại, nội dung feedback hợp lệ. | Dataset và cấu hình chốt; nhận đúng snapshot và bundle nếu kiểm chứng. |
| **Luồng chính** | PATCH feedback → cập nhật trường gửi và reviewed_at → trả alert detail. | Chia 7 scenario → fit riêng từng fold → predict Test → tính chỉ số → xuất CSV. |
| **Ngoại lệ** | Body rỗng/trường lạ/giá trị sai: 422; 404 ID thiếu. | Fold vi phạm gap/schema: dừng, ghi nguyên nhân; không chỉnh threshold từ Test. |
| **Hậu điều kiện** | Phản hồi được lưu; không tác động mô hình tự động. | Raw folds, mean/std, predictions và hồ sơ FP/FN. |

## 3. Đặc tả yêu cầu chức năng

Bảy nhóm FR dưới đây giữ mã và ưu tiên của tài liệu thiết kế; các yêu cầu con được định nghĩa để chuyển thành tiêu chí kiểm thử rõ ràng.[^2]

### 3.1. FR-01 – Chuẩn hóa dữ liệu (P0)

**FR-01.01 – Tiếp nhận và phân tích dòng.** Hệ thống phải đọc log BGL thô hoặc CSV đã chuẩn hóa trong CLI; parser phải bảo toàn line_no từ 0, source, epoch, UTC, node, component, severity, message.

> **Nghiệm thu:** Một dòng đúng định dạng sinh đủ trường schema; epoch giây và ts_utc biểu diễn cùng thời điểm.

**FR-01.02 – Xử lý dòng lỗi.** Dòng không phân tích được phải được tách sang quarantine có khả năng truy nguyên; thông điệp rỗng nhưng cấu trúc hợp lệ không phải dòng lỗi.

> **Nghiệm thu:** Fixture chứa dòng hỏng và message rỗng: dòng hỏng được cách ly, dòng hợp lệ được giữ, không làm hỏng các dòng sau.

**FR-01.03 – Nhãn tham chiếu và episode.** Nhãn BGL “-” là NORMAL/0; nhãn còn lại là 1. Tạo episode từ dòng alert, nối khi khoảng cách ≤ 900 giây.

> **Nghiệm thu:** Tổng anomaly_count bằng số dòng alert hợp lệ; khoảng cách 900 giây nối, 901 giây tách; sử dụng file 730 episode chuẩn.

### 3.2. FR-02 – Đặc trưng (P0)

**FR-02.01 – Tumbling window.** Tổng hợp theo source và \[win, win+300), căn epoch theo bội số 300; khi fill_empty bật, bổ sung cửa sổ rỗng.

> **Nghiệm thu:** Log đúng biên tiếp theo không thuộc cửa sổ cũ; cửa sổ rỗng có bộ đếm 0; mỗi log hợp lệ được đếm đúng một lần.

**FR-02.02 – Bộ A thống kê.** Tạo đúng 20 feature tham chiếu, không có nhãn, nguồn hoặc timestamp trong feature matrix.

> **Nghiệm thu:** Cột/thứ tự A khớp experiment.yaml; tổng theo severity khớp f_n_logs; bộ đếm không âm.

### 3.2. FR-02 – Đặc trưng (tiếp)

**FR-02.03 – Template và Bộ B.** Drain3 học Train, reset theo fold, khóa inference trên Test; ID 0 cho EMPTY, −1 cho OOV, ID dương cho mẫu đã học; hiếm dựa vào tần suất Train.

> **Nghiệm thu:** Fingerprint không đổi sau Test; unseen template nhận −1; mẫu 1–9 lần là hiếm, 0, −1, ≥10 không được tính hiếm.

**FR-02.04 – Căn chỉnh đặc trưng.** Train/Test phải cùng không gian cột và thứ tự, mọi giá trị đầu vào mô hình đúng kiểu số hữu hạn, đúng contract detector.

> **Nghiệm thu:** Cột thiếu/trùng, giá trị sai, hoặc cột nhãn đưa vào học bị phát hiện; không tự bổ sung mẫu từ Test.

### 3.3. FR-03 – Phát hiện bất thường (P0)

**FR-03.01 – Luật xác định.** Detector FATAL phải trả score bằng số dòng FATAL và nhãn bất thường nếu count ≥ fatal_min_count. Luật template dùng ngưỡng mới/hiếm đã cấu hình.

> **Nghiệm thu:** FATAL tại 0/1/2; template tại ngưỡng 1 và 10 cho kết quả đúng điều kiện ≥; kiểu và thứ tự đầu ra đúng.

**FR-03.02 – Baseline thống kê.** Z-score học median/MAD từ Train dương và tính score không âm trên f_n_logs.

> **Nghiệm thu:** Kiểm nghiệm dữ liệu known-answer, ngưỡng z = 3 không flag; z \> 3 flag; đầu vào NaN/Inf/bool/âm bị từ chối.

**FR-03.03 – Isolation Forest.** IF học trên 20 feature A của Train sạch không rỗng; score cao nghĩa bất thường, ngưỡng phân vị Train; dự đoán đúng thứ tự.

> **Nghiệm thu:** Test rỗng không flag; score = threshold không flag; nạp lại mô hình giữ feature_names, ngưỡng và dự đoán tương thích.

**FR-03.04 – Bundle và đánh giá.** Lưu/nạp trạng thái học, metadata, phiên bản; runner sinh kết quả theo scenario/fold, reset giữa fold, xuất ba CSV bắt buộc.

> **Nghiệm thu:** Bundle incompatible bị từ chối; prediction khớp chiều dài Test; metrics known-answer và Mean/Std đúng; đủ ba detector.

### 3.4. FR-04 – Quản lý cảnh báo (P0)

**FR-04.01 – AlertRecord.** Mọi detector đã nối phải chuẩn hóa raw prediction thành bản ghi 16 trường, có score, threshold, severity, evidence và thông tin truy nguyên.

> **Nghiệm thu:** Schema có chính xác 16 trường; các giá trị số hữu hạn; alert_id ổn định với cùng dedup_key và mốc đầu theo quy tắc UUIDv5.

**FR-04.02 – Evidence và Playbook.** Evidence phải chứa window, features, detector_detail; context/dedup tùy tình huống. IF có ít nhất một mục top_features hoặc constant_break_features. Gắn playbook nếu ánh xạ tồn tại.

> **Nghiệm thu:** JSON hợp lệ, không chứa ground truth; tối đa 3 top feature; playbook thiếu/lỗi không làm mất alert; phiên bản detector được ghi.

**FR-04.03 – Severity.** Ánh xạ LOW–CRITICAL thành 1–4; xử lý đồng thuận/leo thang theo cấu hình severity_rules.yaml.

> **Nghiệm thu:** Các mức và điểm nhất quán; kiểm tra biên z-score, FATAL+IF, và chuỗi cảnh báo; không dùng severity_raw của log làm severity_score.

**FR-04.04 – Deduplication.** Gộp theo source:detector:alert_type trong sliding window mặc định 15 phút trong một lô; bảo toàn biên, điểm đỉnh, occurrence_count.

> **Nghiệm thu:** Cùng khóa và khoảng cho phép gộp; khác nguồn/detector/type hoặc ngoài khoảng không gộp; replay tương thích không nhân đôi alert.

**FR-04.05 – Lưu trữ.** Ghi cửa sổ theo unique source+window_start_utc; cảnh báo insert idempotent theo alert_id; giữ feedback khi chạy lại tương thích.

> **Nghiệm thu:** Transaction PG hợp lệ; lỗi trước commit rollback; lần replay không ghi đè feedback; kiểm tra dữ liệu nạp lại.

Quy tắc ID, severity và evidence theo hợp đồng chính thức K3/K8. Không nhầm cửa sổ dedup 15 phút với định nghĩa episode ground truth 15 phút; hai khái niệm phục vụ mục đích khác nhau.[^3]

### 3.5. FR-05 – Nạp và điều phối (P0)

**FR-05.01 – CLI.** Cung cấp fit-bundle và run; lựa chọn ghi PG/Loki qua cờ rõ ràng; strict-config kiểm tra detection hash và metadata bundle.

> **Nghiệm thu:** Chạy offline không gọi kho; config hoặc metadata không khớp bị chặn trước suy luận; không ghi nhầm frozen bundle khi rebuild.

**FR-05.02 – API ingest.** POST /ingest nhận multipart file, source=bgl, push_to_loki mặc định true; kiểm tra dung lượng, NUL, file trắng, tỷ lệ lỗi mẫu; mỗi thời điểm một job.

> **Nghiệm thu:** File đúng trả 202 + job_id; 409 khi job QUEUED/RUNNING; 422 thiếu/invalid source; 413 vượt giới hạn; 400 file lỗi.

**FR-05.03 – Vòng đời job.** JobStore lưu RAM; tác vụ nền chuyển QUEUED → RUNNING → DONE hoặc FAILED; cung cấp GET trạng thái và thống kê/error.

> **Nghiệm thu:** Job thành công có summary; lỗi ghi nguyên nhân phù hợp; 202 chỉ có nghĩa nhận việc, không phải đã xử lý thành công.

**FR-05.04 – Trùng thời gian và ghi kho.** Pipeline từ chối overlap mặc định, kiểm tra replay khi cho phép; commit PG trước Loki khi bật cả hai. Nếu lỗi Loki sau commit, giữ summary.

> **Nghiệm thu:** Upload trùng thời gian vẫn có thể trả 202, job FAILED và không ghi thêm; Loki lỗi sau commit không báo đã rollback PG.

**FR-05.05 – Loki ingestion.** Gửi log theo stream source/severity/component, sắp xếp epoch và line_no; flush, truy vấn theo biên UTC; loại ground truth.

> **Nghiệm thu:** Payload chỉ dùng 3 label; nội dung JSON sạch; thất bại gửi log có thể đối soát bằng summary và CLI theo runbook.

API ingest hiện dùng BackgroundTasks và JobStore trong RAM; không có bảng ingest_jobs, message broker hoặc hàng đợi bền. Dedup không duy trì xuyên job.[^4]

### 3.6. FR-06 – Điều tra (P1, một phần) và FR-07 (Future)

**FR-06.01 – Danh sách và chi tiết.** API truy vấn alert với filter, sort whitelist, limit/offset; list không tải evidence; detail trả evidence, playbook, Loki query khi hợp lệ.

> **Nghiệm thu:** Khoảng from gồm, to không gồm; limit tối đa 500; ID không có trả 404; lỗi DB trả 503; khoảng Loki ngoài miền không phát query.

**FR-06.02 – Phản hồi người vận hành.** PATCH feedback cập nhật status, operator_label, operator_note theo whitelist; reviewed_at cập nhật tự động.

> **Nghiệm thu:** Body rỗng, trường lạ, enum sai trả 422; chỉ trường gửi thay đổi; lỗi SQL rollback; feedback không tự chỉnh ngưỡng.

**FR-06.03 – Dashboard và drilldown.** P6 tổng quan, P7 chi tiết evidence/playbook ID, P8 tìm log theo LogQL. Dùng khoảng truy vấn nhất quán giữa API và SQL.

> **Nghiệm thu:** Kiểm tra provisioning, datasource, drilldown theo alert_id, biên dedup và P8. Hiển thị Markdown playbook trực tiếp P7 chưa hoàn thành.

### 3.7. FR-07 – Mở rộng (Future)

**FR-07.01 – Adapter nguồn mới.** Thiết kế cho phép thêm parser OpenSSH và dữ liệu TelecomTS/VNPT sau khi có dữ liệu được phép sử dụng và adapter chuẩn.

> **Nghiệm thu:** Chỉ nghiệm thu khi có luồng chạy, schema, kiểm thử và đánh giá riêng; hiện không thuộc Core BGL.

**FR-07.02 – Tăng cường vận hành.** Định hướng bổ sung detector spike, job persistence, Markdown playbook trên P7 và gợi ý AI/LLM có kiểm soát.

> **Nghiệm thu:** Yêu cầu dự kiến, chưa tuyên bố hoàn thành; không có hành động tự động lên thiết bị thực.

Các tiêu chí “nghiệm thu” là điều kiện cần kiểm chứng; không phải kết quả chạy test của phiên bản 2.0.

## 4. Đặc tả yêu cầu phi chức năng

Mã NFR giữ nguyên năm nhóm chính thức. Chỉ tiêu hiệu năng và chất lượng mô hình chưa được thiết lập thành SLA/KPI; những yêu cầu kiểm định dưới đây phục vụ nghiệm thu PoC.[^5]

Bảng 6. Yêu cầu phi chức năng và phương pháp đo

| **Mã / tiêu chí** | **Ràng buộc định lượng hoặc kiểm soát** | **Phương pháp xác minh** |
| --- | --- | --- |
| **NFR-01.01 Hiệu năng** | Mục tiêu môi trường máy phát triển RAM 8–16 GB; parser tuần tự; CSV theo khối 50.000 dòng; không cam kết peak RAM toàn stack. | Đo thời gian parse, tạo feature, fit, inference, PG/Loki; ghi cấu hình máy và peak RAM nếu đo được. |
| **NFR-02.01 Leakage** | Train trước Test; gap ≥ 3.600 giây; clean Train; không shuffle; Test không học. | Kiểm tra fold, nhãn Train, fingerprint Drain3 trước/sau Test và danh sách feature. |
| **NFR-02.02 Tái lập** | Seed 42, reset state; ghi config hash, phiên bản mô hình, môi trường, dữ liệu. | So sánh metadata, score/threshold và CSV khi tái chạy đúng điều kiện. |
| **NFR-03.01 Bảo mật** | Local 127.0.0.1; secret .env; DB Grafana chỉ đọc; API chưa auth; không lộ DSN trong lỗi. | Kiểm tra compose, quyền SELECT, lỗi API; kiểm tra không có credential trong log/report. |
| **NFR-04.01 Tin cậy** | Schema/validation, OOV không làm dừng pipeline; idempotent PG; kiểm tra overlap, phục hồi Loki tách riêng. | Negative tests, replay, lỗi dependency, rollback/partial commit, health. |
| **NFR-05.01 Mở rộng và phân phối** | Module độc lập theo IC-1..5; CI unit/contract, smoke và tích hợp có điều kiện. | pytest, ruff, smoke, kiểm tra compose; nguồn mới cần test riêng. |

### 4.1. Chỉ tiêu chất lượng chưa được phê duyệt

Không đặt giá trị F1, Recall, MCC tối thiểu hoặc latency tối đa theo ý chủ quan. Trước nghiệm thu chính thức, nhóm phải thống nhất ngưỡng với GVHD/mentor dựa trên kết quả cùng fold, giới hạn vận hành và chi phí báo nhầm/bỏ sót.

## 5. Đặc tả dữ liệu và chất lượng dữ liệu

### 5.1. Nguồn dữ liệu và các artifact

BGL là dataset tham chiếu của PoC. Tập log có nhãn sự kiện, dùng để lọc Train và đánh giá định lượng; không phải mẫu log production VNPT. Các số thống kê dưới đây thuộc mốc báo cáo dự án, không khẳng định tổng quát hóa.[^6]

Bảng 7. Danh mục dữ liệu

| **Tệp / artifact** | **Nội dung** | **Mục đích** |
| --- | --- | --- |
| **BGL.log** | Log gốc, 4.747.963 dòng. | Nguồn parser |
| **data/processed/bgl_parsed.csv / .parquet** | 12 trường; 4.747.953 dòng hợp lệ đã báo cáo. | Đầu vào pipeline |
| **data/features/bgl_windows_A.parquet** | 61.841 cửa sổ × 26 cột; 20 feature và 6 metadata/label. | Evaluation runner |
| **data/processed/bgl_episodes.csv** | 730 episode; 10 cột; gap 900 giây. | Episode split |
| **reports/bgl_episodes.csv** | 820 episode; gap 300 giây; báo cáo cũ. | Không dùng cho episode split hiện hành |
| **\*\_quarantine.txt** | Dòng không parse được, kèm truy nguyên. | Kiểm tra chất lượng |

### 5.2. Kiểm kê và phân bố

Bảng 8. Thống kê hiện có và tỷ lệ tính từ số đếm

| **Chỉ tiêu** | **Số lượng** | **Tỷ lệ / diễn giải** |
| --- | --- | --- |
| **Dòng parse thành công** | 4.747.953 | 99,9998% tổng nguồn |
| **Dòng cách ly** | 10 | 0,00021% tổng nguồn |
| **Dòng nhãn alert** | 348.460 | 7,34% dòng hợp lệ |
| **Message rỗng** | 34.470 | 0,73% dòng hợp lệ |
| **Cửa sổ không rỗng** | 14.494 | 23,44% tổng cửa sổ |
| **Cửa sổ rỗng** | 47.347 | 76,56% tổng cửa sổ |
| **Cửa sổ y=1** | 1.054 | 1,70% tổng cửa sổ |

Số đếm theo reports/parser/bgl_parsed_quality.txt và reports/features/h6_export_summary.txt được tổng hợp tại chương 8 tài liệu thiết kế. Số cửa sổ rỗng = 61.841 − 14.494. Cần cập nhật nếu thay đổi dữ liệu.

### 5.3. Từ điển Common Log Schema (IC-1)

Bảng 9. Schema log chuẩn hóa – 12 trường

| **Trường** | **Kiểu logic** | **Bắt buộc** | **Ràng buộc / ý nghĩa** |
| --- | --- | --- | --- |
| **line_no** | int64 | Có | Chỉ số dòng gốc từ 0; truy nguyên lỗi. |
| **source** | string | Có | bgl trong Core PoC. |
| **ts_epoch** | int64 | Có | Unix epoch giây UTC; hợp lệ. |
| **ts_utc** | string | Có | ISO 8601 UTC có Z; đồng nhất epoch. |
| **node** | string | Có | Node phát log. |
| **component** | string | Có | Thành phần phát log. |
| **log_type** | string | Không | Phân loại riêng theo nguồn. |
| **severity_raw** | string | Có | Mức log nguồn, giữ nguyên. |
| **severity_norm** | int 0–7 | Không | Mức chuẩn hóa; có thể trống. |
| **message** | string | Có | Thông điệp; chuỗi rỗng hợp lệ. |
| **gt_alert_type** | string | Không | NORMAL hoặc nhãn BGL. |
| **gt_is_alert** | int8 | Không | 0/1; chỉ lọc Train, lập episode và đánh giá. |

Bảng 10. Ánh xạ severity của log

| **severity_raw** | **FAILURE** | **FATAL** | **SEVERE** | **ERROR** | **WARNING** | **INFO** |
| --- | --- | --- | --- | --- | --- | --- |
| **severity_norm** | 1 | 2 | 2 | 3 | 4 | 6 |

Mức số nhỏ hơn biểu thị log nghiêm trọng hơn; ngược với alert severity_score 1–4. Trường nhãn không bắt buộc cho inference log mới, nhưng huấn luyện sạch và đánh giá cần ground truth thích hợp. Không sử dụng múi giờ local để thay thế epoch đã ghi.

### 5.4. Quy tắc kiểm tra dữ liệu

- Kiểm tra dữ liệu thiếu, kiểu số không hợp lệ, timestamp và ngày giờ; dòng sai format tách quarantine.

- Kiểm tra thống kê: N nguồn = N hợp lệ + N quarantine; tổng đếm theo severity phải khớp số log khi bao gồm other.

- Giữ thứ tự thời gian cho tập đánh giá; parser không suy diễn nhãn từ dự đoán.

### 5.5. Đặc tả cửa sổ (IC-3)

Đặt win = ts_epoch − (ts_epoch mod 300). Mỗi log thuộc đúng một khoảng \[win, win + 300). Cửa sổ được xác định theo epoch UTC thay vì thời gian hiển thị địa phương; khi fill_empty bật, bổ sung các cửa sổ giữa hai mốc với bộ đếm bằng 0.

Bảng 11. Bộ A – đúng 20 đặc trưng theo thứ tự cấu hình

| **Nhóm** | **Tên trường / thứ tự** | **Cách tính** |
| --- | --- | --- |
| **3 bộ đếm** | f_n_logs, f_n_nodes, f_n_components | Số dòng, node phân biệt, component phân biệt. |
| **7 severity** | f_sev_INFO, f_sev_WARNING, f_sev_SEVERE, f_sev_ERROR, f_sev_FATAL, f_sev_FAILURE, f_sev_other | Số dòng ứng với từng mức, other gồm mức ngoài danh sách. |
| **10 component** | f_comp_APP, f_comp_BGLMASTER, f_comp_CMCS, f_comp_DISCOVERY, f_comp_HARDWARE, f_comp_KERNEL, f_comp_LINKCARD, f_comp_MMCS, f_comp_MONITOR, f_comp_SERV_NET | Số dòng ứng với từng component cố định của BGL. |

Bảng 12. Sáu trường không phải feature

| **Trường** | **Kiểu** | **Ý nghĩa** |
| --- | --- | --- |
| **ts_epoch** | int64 | Epoch đầu cửa sổ. |
| **ts_utc** | string | Mốc ISO UTC. |
| **source** | string | Nguồn dữ liệu. |
| **y** | int8 | 1 nếu có ≥ 1 dòng nhãn alert; còn lại 0. |
| **gt_alert_lines** | int64 | Số dòng nhãn alert. |
| **gt_alert_types** | string | Loại nhãn tham chiếu trong cửa sổ. |

### Ví dụ biên thời gian (minh họa)

Nếu ba log có epoch 600, 899, 900 thì hai log đầu thuộc cửa sổ \[600, 900); log cuối thuộc \[900, 1200). Nếu log epoch 899 mang nhãn bất thường thì y của cửa sổ đầu bằng 1; nhãn này không được đưa vào Bộ A/B.

### 5.6. Template Drain3 và Bộ B

Drain3 giảm độ đa dạng nội dung log do giá trị động. Ở mỗi fold cần reset(), fit trên Train, khóa inference_only, transform Test và kiểm tra fingerprint từ điển không thay đổi.[^7]

Bảng 13. Tham số Drain3 và quy tắc ID

| **Thuộc tính** | **Giá trị / yêu cầu** |
| --- | --- |
| **sim_th / depth** | 0,5 / 4 |
| **max_children / max_clusters** | 100 / 1.024 |
| **Masking** | IP, HEX, REG, CORE, NUM theo thứ tự cấu hình. |
| **template_id \> 0** | Mẫu đã học, tần suất tính từ Train. |
| **template_id = 0** | Thông điệp EMPTY; không tính rare. |
| **template_id = −1** | OOV; không tạo cụm mới khi inference. |

Bảng 14. Đặc trưng Bộ B

| **Tên** | **Quy tắc tính** |
| --- | --- |
| **f_n_templates** | Số ID template phân biệt trong window. |
| **f_n_new_tpl_lines** | Số dòng ID −1 (OOV). |
| **f_n_rare_tpl_lines** | Số dòng ID dương với 0 \< tần suất Train \< rare_max=10. |
| **f_tpl\_\*** | Bộ đếm template theo từ điển Train; Test căn cột theo schema Train. |

### Ví dụ tần suất và khóa từ điển (minh họa)

Bảng 15. Kiểm tra ID và mẫu hiếm

| **ID** | **Số lần ở Train** | **Phân loại Test** |
| --- | --- | --- |
| **0** | 0 hoặc nhiều thông điệp rỗng | EMPTY; không hiếm |
| **−1** | Chưa biết | OOV; đếm template mới |
| **7** | 1 | Hiếm |
| **8** | 9 | Hiếm |
| **9** | 10 | Không hiếm |

Masking Drain3 không phải cơ chế ẩn danh dữ liệu production. Nguồn thật cần quy trình bảo vệ dữ liệu riêng.

### 5.7. Đặc tả episode và quy tắc toàn vẹn (IC-2)

Episode là nhóm các dòng có nhãn bất thường có thời gian liên tiếp gần nhau. Chỉ các dòng nhãn alert tham gia lập episode; khoảng cách giữa hai dòng kế tiếp ≤ 900 giây vẫn thuộc cùng episode. Khi khoảng cách \> 900 giây, bắt đầu episode mới. Các episode dùng để tránh cắt đôi cùng đợt khi chia Train/Test.

Bảng 16. Schema bgl_episodes.csv – 10 trường

| **Trường** | **Ý nghĩa** |
| --- | --- |
| **episode_id** | Định danh đợt sự cố. |
| **start_ts / end_ts** | Epoch giây của dòng alert đầu và cuối. |
| **anomaly_count** | Số dòng alert trong episode. |
| **start_utc / end_utc** | Biểu diễn UTC theo ISO 8601. |
| **duration_s** | Khoảng cách end_ts − start_ts tính bằng giây. |
| **n_alert_types** | Số loại nhãn khác nhau. |
| **main_alert_type** | Loại nhãn chính của episode. |
| **alert_types** | Danh sách hoặc biểu diễn tập loại nhãn. |

### 5.8. Bất biến dữ liệu từ nguồn đến mô hình

Bảng 17. Data Quality Rules (DQR)

| **Mã** | **Điều kiện kiểm soát** | **Bằng chứng** |
| --- | --- | --- |
| **DQR-01** | Tổng dòng hợp lệ + quarantine = tổng nguồn. | Parser report |
| **DQR-02** | Tổng anomaly_count = tổng dòng abnormal được lập episode. | Episode CSV, kiểm đếm |
| **DQR-03** | Mỗi window có mốc bội số 300; khóa nguồn + mốc duy nhất. | Window table |
| **DQR-04** | Đúng thứ tự 20 cột A; không dùng y/gt\_\*. | Feature schema/config |
| **DQR-05** | Train sạch; Test giữ nhãn thật để chấm điểm. | SplitFold và predictions |
| **DQR-06** | Không lẫn file episode 730/900s với 820/300s. | Input path và repo snapshot |

## 6. Đặc tả baseline và mô hình phát hiện

### 6.1. Mục tiêu và giao diện chung

Ba phương pháp được đối chiếu trong evaluation runner là Rule_FATAL, Baseline_ZScore và Isolation_Forest. Pipeline vận hành nối thêm luật mẫu mới và hiếm (tổng năm detector nội bộ). Không coi tất cả loại alert được khai báo là detector đã triển khai.[^8]

Tất cả detector thực hiện fit(train_df) để học trạng thái từ Train nếu cần, và predict(test_df) trả (y_pred, scores) một chiều, đúng chiều dài, cùng thứ tự dữ liệu Test. Quy ước 0 = bình thường, 1 = bất thường; score càng cao càng bất thường trong thang đo riêng của detector.

Bảng 18. So sánh kỹ thuật baseline

| **Phương pháp** | **Đặc trưng** | **Ngưỡng / quy tắc** | **Giới hạn** |
| --- | --- | --- | --- |
| **Rule_FATAL** | f_sev_FATAL | Count ≥ 1 | Không thấy bất thường không có FATAL. |
| **Baseline_ZScore** | f_n_logs | Robust z \> 3,0 | Chỉ bắt tăng đột biến lưu lượng. |
| **Isolation_Forest** | 20 feature A | Score \> phân vị 0,99 của Train | Phụ thuộc phân phối; điểm không phải xác suất. |

### 6.2. Baseline 1 – Rule_FATAL

Detector xác định dựa trên tri thức nghiệp vụ, không cần học phân phối. Với mỗi window w, đặt x = f_sev_FATAL(w), t = fatal_min_count = 1.

**score(w) = x; ŷ(w) = 1 nếu x ≥ t, ngược lại 0.**

Đầu vào phải đúng kiểu số và không âm theo hợp đồng detector. Điểm là số dòng FATAL chứ không phải xác suất sự cố. Trường hợp bằng ngưỡng được tính là bất thường, khác với Z-score và IF.

Bảng 19. Ví dụ boundary test Rule_FATAL (minh họa)

| **f_sev_FATAL** | **Score** | **Dự đoán** | **Giải thích** |
| --- | --- | --- | --- |
| **0** | 0 | 0 | Chưa đạt ngưỡng |
| **1** | 1 | 1 | Bằng ngưỡng, kích hoạt |
| **2** | 2 | 1 | Vượt ngưỡng |

Báo cáo thô BGL ghi 348.398/348.460 dòng alert thuộc FATAL và 62 thuộc FAILURE. Luật theo từng dòng FATAL đạt Precision 40,74% và Recall 99,98% trong báo cáo thống kê thô; đây không phải metric phát hiện theo cửa sổ T7, không dùng để so trực tiếp với IF/Z-score.[^9]

### 6.3. Baseline 2 – Robust Z-score/MAD

Phát hiện tăng bất thường về tổng số log trong 5 phút. Sử dụng log1p để giảm ảnh hưởng của bão log cực lớn, median và MAD để ước lượng vị trí và độ phân tán bền vững.

### Bước 1. Học tham số Train

Với giá trị x = f_n_logs ≥ 0, dùng u = ln(1 + x). Chỉ giữ u \> 0 trong Train sạch. Tính m = median(u) và d = median(\|u − m\|). Nếu d nhỏ hơn 10⁻⁶, thay d bằng độ lệch chuẩn tổng thể; nếu std = 0 dùng 1. Nếu Train không có giá trị dương, đặt m = 0, d = 1.

### Bước 2. Tính điểm Test

**s = 1,4826 × d nếu d \> 10⁻⁶; ngược lại s = 1.**

**z = max(0, (ln(1 + x) − m) / s)**

**ŷ = 1 nếu z \> 3,0; ngược lại ŷ = 0.**

Không học lại median/MAD từ Test. Điểm âm bị cắt về 0 nên mô hình không nhằm phát hiện giảm lưu lượng. Kiểm tra ngưỡng và input số thực hữu hạn không âm, từ chối NaN/Inf/bool và tràn float64.

Bảng 20. Ví dụ tính Z-score (minh họa; m=2, d=0,5 ⇒ s=0,7413)

| **Số log x** | **ln(1+x)** | **z (xấp xỉ)** | **Dự đoán** |
| --- | --- | --- | --- |
| **0** | 0,000 | 0,000 | 0 |
| **7** | 2,079 | 0,107 | 0 |
| **49** | 3,912 | 2,579 | 0 |
| **99** | 4,605 | 3,514 | 1 |

Bảng 21. Biên điểm và ánh xạ mức

| **Miền z** | **Mức cấu hình** | **Dự đoán mặc định** |
| --- | --- | --- |
| **2 ≤ z ≤ 3** | LOW | 0; không phát alert |
| **3 \< z ≤ 5** | MEDIUM | 1 |
| **5 \< z \< 10** | HIGH | 1 |
| **z ≥ 10** | CRITICAL | 1 |

Các số m,d ở ví dụ là giả định phục vụ tính tay; không trích từ frozen bundle. Mapping severity không thay đổi điều kiện z \> 3.

### 6.4. Detector 3 – Isolation Forest

Isolation Forest là phương pháp học không giám sát dựa trên khả năng cô lập điểm bất thường qua các cây phân hoạch ngẫu nhiên. Hệ thống dùng 20 feature A để phát hiện bất thường đa chiều thay vì chỉ dựa vào một số đếm.

Bảng 22. Hợp đồng và tham số mặc định

| **Thuộc tính** | **Giá trị / quy tắc** |
| --- | --- |
| **Feature** | 20 cột A đúng thứ tự config/experiment.yaml. |
| **Dữ liệu học** | Train sạch; loại cửa sổ f_n_logs=0. |
| **Biến đổi** | vⱼ = ln(1 + max(xⱼ, 0)). |
| **n_estimators** | 100 cây. |
| **contamination** | 0,01; tham số mô hình, không là tỷ lệ thực tế dự đoán. |
| **random_state** | 42\. |
| **score_quantile** | 0,99; lấy từ score trên Train không rỗng. |
| **Điểm a** | −score_samples(v); cao hơn = bất thường hơn; không phải xác suất. |
| **Ngưỡng t** | Q₀,₉₉(a_train). ŷ=1 nếu a\>t; bằng ngưỡng không flag. |
| **Cửa sổ rỗng** | Không fit; không phát hiện khi predict. |

### Giải thích mô hình

Tính μⱼ và σⱼ từ Train trong cùng không gian biến đổi log1p. Nếu σⱼ ≥ 10⁻⁶, tính zⱼ = (vⱼ − μⱼ)/σⱼ; xếp hạng \|zⱼ\| giảm dần, tối đa 3 đặc trưng, hòa theo tên. Nếu σⱼ nhỏ hơn 10⁻⁶ và thay đổi tuyệt đối vượt 10⁻¹², ghi vào constant_break_features với z=0; không giới hạn danh sách này bởi top_k.

Giải thích là mức độ lệch so với thống kê Train, không chứng minh quan hệ nhân quả. Score IF không thể so trực tiếp với số FATAL hoặc z-score để chọn detector tốt hơn.

### Ví dụ quyết định tại biên

Với ngưỡng minh họa t=0,65: score=0,64 → 0; score=0,65 → 0; score=0,66 → 1 nếu cửa sổ không rỗng. Ngưỡng thực tế học theo từng fold; không sử dụng ngưỡng frozen bundle cho mọi fold.

### 6.5. Detector template và quản lý cảnh báo

Bảng 23. Detector bổ sung trong pipeline

| **Detector / alert type** | **Điều kiện** | **Ghi chú** |
| --- | --- | --- |
| **Rule_NewTemplate / NEW_TEMPLATE** | f_n_new_tpl_lines ≥ 1 | ID OOV −1 theo Train. |
| **Rule_RareTemplate / RARE_TEMPLATE_BURST** | f_n_rare_tpl_lines ≥ 10 | Mẫu dương có 1–9 lượt trên Train. |
| **RULE_ERROR_SPIKE** | Khai báo error_spike_threshold=50 | Chưa nối detector Core. |
| **ZSCORE_SEVERITY_SPIKE** | Khai báo loại alert/mapping | Chưa nối detector Core. |
| **IF_TEMPLATE_DRIFT** | Xét feature template chi phối evidence | Nhánh có điều kiện; IF mặc định Bộ A, không tuyên bố đo drift template. |

### 6.6. Alert engine, mức cảnh báo và chống trùng

Bảng 24. Ý nghĩa severity và playbook

| **Severity** | **Điểm** | **Diễn giải cơ sở** |
| --- | --- | --- |
| **LOW** | 1 | Bất thường nhẹ (mapping mức thấp). |
| **MEDIUM** | 2 | Ví dụ FATAL đơn lẻ, z-score qua ngưỡng 3. |
| **HIGH** | 3 | Ví dụ IF vượt ngưỡng hoặc z-score \>5. |
| **CRITICAL** | 4 | Quy tắc leo thang như FATAL+IF hoặc điều kiện chuỗi cửa sổ theo config. |

Cảnh báo cùng source:detector:alert_type được gộp trong sliding window mặc định 15 phút với first/last, occurrence_count, peak_score, merged_alert_ids và window_timestamps. Nếu nhiều detector cùng cảnh báo, đánh dấu đồng thuận và áp dụng severity cao nhất theo rule.

Ví dụ ba cửa sổ liên tiếp ở epoch 600, 900, 1200: first=600, last=1200, occurrence_count=3; dedup duration=600 giây nhưng phạm vi tra log là \[600,1500), dài 900 giây. Đây là minh họa, không phải incident thực tế.

## 7. Giao thức thực nghiệm và chỉ số đánh giá

### 7.1. Nguyên tắc Zero Data Leakage

Khung T7 dùng ba detector, chia theo thời gian hoặc episode; mỗi fold phải kiểm soát thời gian, buffer gap, clean Train và reset state. Việc giám sát bằng nhãn chỉ dùng cho lọc Train và chấm điểm ngoại tuyến.[^10]

Bảng 25. Bảy kịch bản đánh giá

| **Scenario** | **Chiến lược** | **Số fold cấu hình** |
| --- | --- | --- |
| **holdout_80_20** | 80% Train / 20% Test theo thời gian | 1 |
| **holdout_75_25** | 75% / 25% | 1 |
| **holdout_70_30** | 70% / 30% | 1 |
| **holdout_60_40** | 60% / 40% | 1 |
| **holdout_episodes_70_30** | 70% / 30% theo episode; không cắt đợt | 1 |
| **expanding_cv** | Walk-forward 4 fold; Train đầu tối thiểu 40% | 4 |
| **rolling_cv** | 4 fold, Train 40%, Test 15%, trượt thời gian | 4 |

Dự kiến 13 fold theo cấu hình (5 holdout + 4 expanding + 4 rolling), tương ứng 39 tổ hợp detector/fold nếu tất cả fold thực thi hợp lệ. Đây là số cấu hình, không phải số lượt thực nghiệm đã chạy. Số dòng Train/Test thực tế có thể giảm do buffer gap và clean Train.

### 7.2. Trình tự một fold

- Xác định Train/Test theo mốc thời gian; vùng gap không dùng học hoặc chấm điểm.

- Kiểm tra min(ts_Test) − max(ts_Train) ≥ 3.600 giây; với episode split, giữ nguyên vẹn từng episode.

- Loại window/dòng Train có nhãn bất thường. Khởi tạo detector mới; khi tạo template theo fold, học Drain3 riêng và khóa Test.

- Fit/ước lượng ngưỡng chỉ trên Train; predict Test; kiểm tra số dòng, nhãn dự đoán và score. So sánh với y của Test, lưu kết quả và metadata.

Không sử dụng Test để chọn ngưỡng, tính tần suất template hoặc chọn detector. Lịch sử H7 đã xem các tập Test BGL; T7 là kiểm chứng độc lập sau freeze, không gọi là blind test chưa từng thấy.

### 7.3. Định nghĩa chỉ số và cách đọc kết quả

Bảng 26. Confusion matrix ở mức cửa sổ

| **Nhãn thực** | **Dự đoán 1** | **Dự đoán 0** |
| --- | --- | --- |
| **y = 1** | TP – phát hiện đúng | FN – bỏ sót |
| **y = 0** | FP – cảnh báo nhầm | TN – bình thường đúng |

Bảng 27. Các chỉ số đánh giá

| **Chỉ số** | **Công thức** | **Ý nghĩa** |
| --- | --- | --- |
| **Precision** | TP / (TP + FP) | Tỷ lệ dự đoán bất thường là đúng. |
| **Recall** | TP / (TP + FN) | Tỷ lệ cửa sổ bất thường được phát hiện. |
| **F1** | 2 × P × R / (P + R) | Cân bằng Precision và Recall. |
| **Accuracy** | (TP + TN) / N | Tỷ lệ dự đoán đúng tổng thể. |
| **MCC** | (TP×TN − FP×FN) / √\[(TP+FP)(TP+FN)(TN+FP)(TN+FN)\] | Tương quan nhị phân, hữu ích khi mất cân bằng. |

Hợp đồng evaluation.py từ chối danh sách rỗng, lệch chiều dài hoặc nhãn ngoài 0/1; Precision/Recall/F1 và MCC xử lý mẫu số 0 thành 0. Bảng fold phải có count nguyên không âm, tổng \>0, không trùng scenario/fold/detector.

### Ví dụ tính tay (dữ liệu giả định)

Giả sử TP=40, FP=10, FN=20, TN=930 (N=1.000). Precision=0,800; Recall=0,667; F1≈0,727; Accuracy=0,970; MCC≈0,715. Accuracy cao dù bỏ sót 20/60 cửa sổ bất thường, do tập âm tính lớn. Ví dụ này không phải thành tích của dự án.

### 7.4. Tổng hợp theo fold

Với k fold hợp lệ của từng scenario và detector, mean = Σmᵢ/k; std = √\[Σ(mᵢ − mean)²/k\] (ddof=0). Runner T7 ghi std=0 khi chỉ có một fold; hàm summarize_folds() của T3 tại evaluation.py ghi NaN/n/a cho trường hợp này và bổ sung Overall. Nêu rõ script tạo bảng, không diễn giải std=0 là ổn định trên mọi dữ liệu.[^11]

### 7.5. Quy trình T7–T9 và artifact thực nghiệm

Bảng 28. Hồ sơ đánh giá bắt buộc

| **Artifact** | **Nội dung cần có / mục đích** |
| --- | --- |
| **evaluation_folds_raw.csv** | scenario, fold, detector, train_size, test_size, gap_size; TP/FP/FN/TN và các metric. |
| **evaluation_mean_std_summary.csv** | scenario, detector, folds, từng metric_mean, metric_std, chuỗi Mean±Std; ddof=0. |
| **baseline_predictions.csv** | scenario, fold, detector, ts_epoch, y_true, y_pred, score; cả ba detector. Không có threshold trong CSV chuẩn. |
| **Bằng chứng T8** | Bundle ID, hash 4 config, hash 6 artifact khi nhận chính thức, log strict-config, diff src/config. |
| **Bằng chứng T9** | Tối đa 5 FP và 5 FN mỗi detector; ít hơn thì báo cáo toàn bộ. Kèm scenario/fold, thời gian, score, threshold nếu có, ground truth, prediction và diễn giải. |

Lệnh runner (chạy từ thư mục gốc repository):

> **python src/evaluation/runner.py --config config/experiment.yaml**

### Mẫu bảng kết quả cần hoàn thiện sau khi chạy T7

Bảng 29. Mẫu tổng hợp (chưa có kết quả xác minh trong lần soạn SRS)

| **Detector** | **Prec.** | **Recall** | **F1** | **MCC** | **Accuracy** |
| --- | --- | --- | --- | --- | --- |
| **Rule_FATAL** | — | — | — | — | — |
| **Baseline_ZScore** | — | — | — | — | — |
| **Isolation_Forest** | — | — | — | — | — |

Lặp lại bảng cho từng scenario; ghi Mean ± Std, số fold, số mẫu Test và đường dẫn artifact. Dấu “—” không phải bằng 0. Không có kết quả mới được suy diễn từ cấu hình.

### 7.6. Kiểm thử nhiễu tổng hợp T6

Tạo missing segment, duplicate logs và timestamp shift có seed cố định. Bảo toàn dữ liệu gốc; kiểm tra đúng phần log bị tác động, schema và biên thời gian. Synthetic fault phục vụ kiểm thử hành vi, không thay thế nhãn BGL hoặc dữ liệu thực.

## 8. Đặc tả giao diện, lưu trữ và tích hợp

### 8.1. REST API – sáu endpoint

API phục vụ ingest, truy vấn và feedback trong môi trường local; Grafana dùng trực tiếp PostgreSQL và Loki. Hợp đồng chi tiết lưu tại API design H10/H11.[^12]

Bảng 30. Giao diện API

| **Method / path** | **Đầu vào** | **Đầu ra chính / lỗi** |
| --- | --- | --- |
| **GET /health** | Không | Sức khỏe API và readiness PostgreSQL/Loki. |
| **POST /ingest** | multipart: file, source, push_to_loki | 202 job_id; 409 busy; 400/413/422 validation. |
| **GET /ingest/{job_id}** | job_id | Trạng thái, summary/error; 404 nếu không tồn tại. |
| **GET /alerts** | Filter, sort, limit, offset | 200 total/limit/offset/items; list không evidence. |
| **GET /alerts/{alert_id}** | ID ≤64 ký tự | 200 AlertDetail + playbook + loki_query; 404/422/503. |
| **PATCH /alerts/{alert_id}/feedback** | status, operator_label, operator_note | 200 bản ghi đã sửa; 422 lỗi validation; 404/503. |

### 8.2. Ràng buộc đầu vào

- Upload giới hạn mặc định 200 MiB (cấu hình được), kiểm tra NUL/file trắng; mẫu kiểm tra 1.000 dòng, nếu tỷ lệ quarantine \>20% thì từ chối.

- GET /alerts: from gồm, to không gồm, so epoch; source, severity, min_severity_score 1–4, detector, alert_type, status, min_score. Sort whitelist ts_desc, ts_asc, severity_desc; limit mặc định 50, tối đa 500.

- Feedback: status OPEN/ACK/RESOLVED, không null; operator_label TRUE_POSITIVE/FALSE_POSITIVE/BENIGN hoặc null; note ≤2.000 ký tự hoặc null. Body rỗng hoặc trường lạ trả 422.

- Job QUEUED hoặc RUNNING khiến request mới 409. File bị overlap khi xử lý nền chuyển FAILED (không nhầm với 409).

### 8.3. Đặc tả AlertRecord và Evidence (IC-5)

Bản ghi cảnh báo có 16 trường cốt lõi. PostgreSQL lưu thêm bốn trường feedback; không gộp hai hợp đồng thành một schema detector.[^13]

Bảng 31. Data dictionary AlertRecord

| **Trường** | **Kiểu / quy tắc** | **Ý nghĩa** |
| --- | --- | --- |
| **alert_id** | string, ≤64 | UUIDv5 tất định mặc định; định danh sự cố. |
| **ts_epoch / ts_utc** | int64 / ISO UTC | Mốc đầu cửa sổ. |
| **source** | string | Nguồn log. |
| **detector / alert_type** | string | Detector và mã loại cảnh báo. |
| **severity / severity_score** | enum / int 1–4 | LOW, MEDIUM, HIGH, CRITICAL. |
| **score / threshold** | float hữu hạn | Điểm và ngưỡng detector. |
| **title / description** | string | Tiêu đề và nội dung mô tả. |
| **evidence** | object JSON | Bằng chứng có cấu trúc. |
| **playbook_id** | string hoặc null | Mã hướng dẫn xử lý. |
| **dedup_key** | string | source:detector:alert_type. |
| **created_at** | ISO UTC | Thời điểm tạo cảnh báo. |

Bảng 32. Evidence schema

| **Khối** | **Yêu cầu / dữ liệu** |
| --- | --- |
| **window (bắt buộc)** | ts_epoch, ts_utc, duration_sec=300, total_logs. |
| **features (bắt buộc)** | Snapshot số feature; cấm y/gt\_\*; không NaN/Inf. |
| **detector_detail (bắt buộc)** | method, detector_version, score, threshold; severity_rule nếu có; top_features và constant_break_features khi IF. |
| **context (tùy chọn)** | top_templates, nodes, components, cửa sổ lân cận/detector đồng thuận. |
| **deduplication (khi gộp)** | incident_key, first/last epoch/UTC, occurrence_count, duration_sec, peak_score, merged_alert_ids, window_timestamps. |

Evidence snapshot tại factory chuẩn hóa giá trị không hữu hạn theo contract; validator vẫn từ chối payload ngoài không hợp lệ. Ground truth phải ở dữ liệu offline.

### 8.4. PostgreSQL – đặc tả lưu trữ

DDL có 17 cột log_windows và 20 cột alerts. Khóa liên kết source + epoch là quan hệ logic, không có khóa ngoại vật lý giữa hai bảng.[^14]

Bảng 33. Bảng log_windows (17 cột)

| **Cột / nhóm** | **Kiểu dữ liệu và ràng buộc** |
| --- | --- |
| **id** | BIGINT identity PRIMARY KEY. |
| **source** | VARCHAR(32) NOT NULL DEFAULT bgl. |
| **window_start_utc, epoch** | TIMESTAMP, BIGINT; NOT NULL; UNIQUE(source, window_start_utc). |
| **n_logs, n_info, n_warning, n_severe, n_error, n_fatal, n_failure, n_other_level** | INTEGER NOT NULL DEFAULT 0 cho từng cột. |
| **n_nodes, n_components, n_alert_lines** | INTEGER NOT NULL DEFAULT 0. |
| **is_alert_window** | BOOLEAN NOT NULL DEFAULT FALSE. |
| **created_at** | TIMESTAMP DEFAULT CURRENT_TIMESTAMP. |

Bảng 34. Bảng alerts (20 cột)

| **Cột / nhóm** | **Kiểu dữ liệu và ràng buộc** |
| --- | --- |
| **16 trường AlertRecord** | alert_id VARCHAR(64) PK; epoch BIGINT; score/threshold DOUBLE PRECISION; evidence JSONB object; severity enum và score 1–4; created_at TIMESTAMPTZ; các trường text theo DDL. |
| **status** | VARCHAR(20) NOT NULL DEFAULT OPEN; OPEN/ACK/RESOLVED. |
| **operator_label** | VARCHAR(30) nullable; TRUE_POSITIVE/FALSE_POSITIVE/BENIGN. |
| **operator_note** | TEXT nullable. |
| **reviewed_at** | TIMESTAMPTZ nullable. |

log_windows.n_alert_lines và is_alert_window không tự động diễn giải là kết luận detector. PostgreSQL upsert window, insert alert ON CONFLICT(alert_id) DO NOTHING trong cùng transaction; không tự ghi đè feedback. Cảnh báo có thể trải qua nhiều window; dùng evidence.deduplication để xem phạm vi sự cố.

### 8.5. Loki, Grafana và hạ tầng triển khai

### Loki log schema và khoảng truy vấn

Loki client nhóm đúng ba label source, severity (từ severity_raw), component. Nội dung JSON gồm line_no, node, component, severity, message. Không đưa ground truth, node hoặc template_id lên label; ground truth cũng không nằm trong nội dung log.

Khoảng LogQL \[start,end): lấy đầu cửa sổ từ evidence hợp lệ, fallback alert epoch; duration mặc định 300 giây nếu sai/thiếu. Khi dedup hợp lệ, start=min(window_start,first); end=max(window_start,last)+duration. Hai biên phải nằm trong miền giây của int64 nanosecond (−9.223.372.036 đến 9.223.372.036); ngoài miền trả alert nhưng không tạo Loki query.

Bảng 35. Dashboard và vai trò

| **Dashboard** | **Nội dung và giới hạn** |
| --- | --- |
| **P6 – Alert Overview** | 8 panel; tổng quan cảnh báo và điều hướng sang P7. |
| **P7 – Alert Detail** | 4 panel; evidence và playbook ID; Markdown playbook trực tiếp chưa hoàn thành. |
| **P8 – Log Exploration** | 1 panel; LogQL, tối đa 500 dòng theo cấu hình dashboard. |

Bảng 36. Môi trường PoC

| **Thành phần** | **Vai trò / cấu hình** |
| --- | --- |
| **FastAPI** | API local, cổng 8000; profile api, bundle mount read-only. |
| **PostgreSQL 16** | Dữ liệu aggregate/alert; cổng host 5432; quyền p7_grafana chỉ đọc alerts. |
| **Loki 2.9.2** | Log gốc đã chuẩn hóa; cổng 3100. |
| **Grafana** | Dashboard và Explore; cổng 3000. |
| **Python / Docker Compose** | CI dùng Python 3.11; chạy stack cục bộ, quản lý env riêng. |

Do Loki và PG không cùng một giao dịch phân tán, job FAILED sau commit PG có thể chứa summary. Đối soát Loki, không gửi lại ingest tùy tiện.

## 9. Quản lý cấu hình, đóng băng và tái lập

### 9.1. Frozen model bundle

Thông số sau được trích từ hồ sơ đóng băng ngày 25/12/2026; chỉ áp dụng cho bundle chính thức được ghi trong manifest, không áp dụng mặc định cho mỗi fold đánh giá.[^15]

Bảng 37. Metadata frozen bundle

| **Thông số** | **Giá trị đã được ghi nhận** |
| --- | --- |
| **version_id** | v_20261225T152524Z_1f4e093651a4 |
| **bundle_version / source** | bgl_bundle_v1.0 / bgl |
| **created_at** | 2026-12-25T15:25:24Z |
| **Train range epoch (dòng)** | 1117838570 đến 1132679173 |
| **Số dòng Train sạch** | 3.753.146 |
| **Cửa sổ Train** | 49.470; 11.401 không rỗng; 38.069 rỗng |
| **Số template** | 189 |
| **IF threshold** | 0.6591664513618092 |
| **sklearn_version** | 1.9.1 |
| **Detector versions** | rule_v1.0, zscore_v1.0, if_bgl_v1.0, drain3_v1.0 |

### 9.2. Thủ tục xác minh

- Nhận bundle chính thức từ nhóm và xác minh 6 artifact bằng mã băm trong manifest. Không ghi đè models/bgl/CURRENT khi thử huấn luyện lại.

- Kiểm tra tag/SHA chính thức sau merge; đối chiếu SHA-256 byte gốc của 4 config với manifest (LF). Strict-config chỉ kiểm tra detection.yaml và metadata tương thích; không thay thế hash 4 config.

- Nếu rebuild, dùng thư mục models/bgl_rebuild; so sánh threshold, số window/template, metadata và hash Z-score. Không bắt buộc joblib tái tạo có hash giống hệt do thư viện/nền tảng.

- Chạy offline để xác minh, không bật write-pg/push-loki. Sau T7–T9, xác nhận git diff tag -- src/ config/ rỗng và lưu command, SHA, kết quả.

### 9.3. Hồ sơ kiểm toán cấu hình

Bảng 38. SHA-256 cấu hình theo manifest

| **Tệp** | **SHA-256 (64 ký tự, theo manifest)** |
| --- | --- |
| **config/detection.yaml** | 09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047 |
| **config/experiment.yaml** | 629030e5989df85d22185dd9a9b70e4c12ad7d0d2d220013a8cb716e070902af |
| **config/severity_rules.yaml** | b4f24c12088ba3ed945a82d5566111c90cadfd39153cfbf992f0670a795036b9 |
| **config/drain3.ini** | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 |

Bảng 39. SHA-256 artifact bundle chính thức

| **Artifact** | **SHA-256 theo manifest** |
| --- | --- |
| **bundle_manifest.json** | 9eb06407e579c6ad663ca4f89d7daba69c58c64a679ca09f234307b6f0c6afc8 |
| **drain3.ini** | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 |
| **drain3_state.bin** | eb08dc4a03ef1ce4bf67f29bae9cac1f29db76832b99cdd2b504cffbf125a62b |
| **isolation_forest.joblib** | ad555804034232dc06d52d38d1199716fb2ce4b98fedb4c14135e912ee4211c0 |
| **manifest.json** | 0495e505051ee0a3f20adab3035f0fe10a0a70037462f4e071135cc397a346a5 |
| **zscore_baseline.json** | 31cfe6f039af1bf0a122c95d1ce4bf98d82de3d68fab96a4bc650da2dfbc75e3 |

### Ví dụ lệnh xác minh trên Windows PowerShell

> Get-FileHash config/detection.yaml -Algorithm SHA256
>
> Get-FileHash config/experiment.yaml -Algorithm SHA256
>
> Get-FileHash config/severity_rules.yaml -Algorithm SHA256
>
> Get-FileHash config/drain3.ini -Algorithm SHA256
>
> git diff bgl-freeze-v1.0 -- src/ config/

Các hash trên là giá trị được báo cáo trong manifest, không phải kết quả tính lại tại máy người đọc. Dùng lệnh sau khi tag/bundle đã được nhận và xác minh.

## 10. Ma trận truy vết và nghiệm thu

### 10.1. Truy vết yêu cầu – module – kiểm thử

Ma trận dưới đây ánh xạ các nhóm yêu cầu con về test file thực có trong Test Plan tổng thể (40 file / 448 hàm test\_\*). Một file test có thể xác minh nhiều yêu cầu, một yêu cầu có thể cần nhiều test. Đây là RTM ở cấp module; ID TC chi tiết tra trong Test Plan.

Bảng 40. RTM yêu cầu chức năng (FR-01 đến FR-03)

| **Yêu cầu con** | **Module** | **Test file có liên quan (tests/)** |
| --- | --- | --- |
| **FR-01.01–01.03** | parser, pipeline, episode splitter | test_bgl_pipeline.py; test_pre_k11_fixes.py; test_splitter.py; test_splitter_contract_fixes.py |
| **FR-02.01–02.02** | features | test_window_features.py; test_pre_k11_fixes.py; test_bgl_pipeline.py |
| **FR-02.03–02.04** | templates, features, models | test_template_extractor.py; test_rule_template.py; test_pre_k11_fixes.py; test_isolation_forest.py |
| **FR-03.01** | models / rule detectors | test_rule_fatal.py; test_rule_template.py; test_detector_bridge.py; test_bundle_rule_thresholds.py |
| **FR-03.02** | evaluation / Z-score | test_zscore_baseline.py; test_baseline_validation.py |
| **FR-03.03** | models / IF | test_isolation_forest.py; test_isolation_forest_detector.py; test_if_evidence.py |
| **FR-03.04** | evaluation, model_bundle | test_evaluation.py; test_baseline_validation.py; test_model_bundle.py; test_bundle_rule_thresholds.py; test_splitter.py |

Ví dụ truy vết cụ thể: SPLITTER-01 tương ứng test_buffer_gap_must_be_at_least_60_minutes; RULE_FATAL-01 tương ứng test_predict_returns_labels_and_float_counts_in_row_order; EVALUATION-01 tương ứng test_calculate_metrics_known_answer. Các mã TC giữ theo Test Plan hiện có.

### 10.2. Truy vết FR-04 đến FR-07 và NFR

Bảng 41. RTM yêu cầu vận hành và phi chức năng

| **Yêu cầu** | **Module** | **Test file liên quan / bằng chứng** |
| --- | --- | --- |
| **FR-04.01–04.03** | alert, detector_bridge | test_alert_factory.py; test_evidence.py; test_if_evidence.py; test_evidence_regressions.py; test_severity.py; test_playbook_loader.py; test_playbooks.py |
| **FR-04.04–04.05** | dedup, storage | test_dedup.py; test_pg_alerts.py; test_grafana_dedup.py |
| **FR-05.01–05.05** | pipeline, service, loki | test_bgl_pipeline.py; test_model_bundle.py; test_bundle_rule_thresholds.py; test_api_ingest.py; test_api_ingest_pipeline.py; test_loki_client.py |
| **FR-06.01–06.02** | service, alert_links | test_api_alerts.py; test_api_alert_detail.py; test_api_alert_loki_bounds.py; test_alert_query_builder.py; test_alert_links.py; test_alert_links_sql_parity.py |
| **FR-06.03** | Grafana provisioning | test_grafana_provisioning.py; test_grafana_dedup.py; integration P6/P7/P12 |
| **FR-07.01–07.02** | Mở rộng | Chưa áp dụng nghiệm thu Core; cần test riêng. |
| **NFR-01.01** | pipeline, storage | Đo hiệu năng máy thực, smoke; chưa có SLA. |
| **NFR-02.01–02.02** | evaluation, templates | test_splitter.py; test_splitter_contract_fixes.py; test_template_extractor.py; test_h7_experiment_tune.py; freeze manifest |
| **NFR-03.01–04.01** | service, pipeline, DB/Loki | test_api_health.py; test_api_ingest_pipeline.py; test_pg_alerts.py; test_bgl_pipeline.py; test_alert_links.py |
| **NFR-05.01** | CI / module contracts | pytest; ruff; scripts/ci_smoke_test.py; test_synthetic_fault_injection.py |

Các liên hệ RTM là đề xuất truy vết theo phạm vi kiểm thử thực có; cần bổ sung mức assertion/ID tham số hóa nếu hội đồng yêu cầu truy vết từng dòng.

### 10.3. Tiêu chí nghiệm thu và bằng chứng

Freeze manifest ghi kết quả tại mốc đóng băng: collected 921 items, 888 passed, 33 skipped, 3 warnings trong 44,17 giây; exit code 0. Số item pytest đã mở rộng tham số hóa khác số hàm test\_\* (448). Không phải lượt chạy lại trong quá trình biên soạn SRS này.[^16]

Bảng 42. Checklist nghiệm thu PoC

| **Gate** | **Tiêu chí chấp nhận** | **Bằng chứng cần lưu** |
| --- | --- | --- |
| **G-01 Dữ liệu** | Đúng 12 trường, bảo toàn count; window 300 giây, episode 900 giây; đúng dataset chuẩn. | Parser report, quarantine, artifact thống kê. |
| **G-02 Leakage** | Không shuffle; gap ≥60 phút; nhãn Train sạch; reset state; feature không gt/y. | Test splitter, fingerprint, cấu hình và split report. |
| **G-03 Baseline** | Ba detector xuất predictions và metrics theo fold; công thức và biên đúng. | Raw/summary/predictions CSV; tests known-answer. |
| **G-04 Alert** | Schema 16 trường, evidence sạch, severity/dedup hợp đồng. | pytest, mẫu alert JSON, playbook. |
| **G-05 Tích hợp** | API/PG/Loki/Grafana hoạt động trên stack cô lập; kiểm tra lỗi và replay. | Compose log, smoke, integration results. |
| **G-06 Freeze** | Hash config/artifact và metadata khớp; no diff src/config. | Manifest, output Get-FileHash, git diff. |
| **G-07 Báo cáo** | FP/FN có bằng chứng, kê khai limitation và tình trạng skip. | T9, bảng nghiệm thu, danh sách lỗi tồn. |

### 10.4. Quy tắc trạng thái kiểm thử

PASS: đã chạy và assertion đạt. FAIL: lỗi assertion hoặc contract. SKIP: pytest không chạy theo điều kiện đã nêu. BLOCKED: thiếu hạ tầng/dataset/credential dùng riêng cho test. Không quy đổi SKIP/BLOCKED thành PASS; 33 skipped tại freeze gồm SQL parity 1, P7 20, P12 4, P6 8. Cần chạy lại các ca tích hợp khi môi trường đã sẵn sàng.

## 11. Giả định, giới hạn, rủi ro và hướng mở rộng

Bảng 43. Danh mục rủi ro và kiểm soát

| **Rủi ro** | **Hệ quả** | **Biện pháp kiểm soát / giới hạn** |
| --- | --- | --- |
| **R-01 Leakage** | Chỉ số bị thổi phồng. | Chia theo thời gian, gap, reset, khóa Test; lưu hash và audit. |
| **R-02 Nhãn BGL thiên về FATAL/FAILURE** | Baseline luật có lợi thế đặc thù. | So sánh cùng fold, báo cáo FP/FN, không suy diễn sang VNPT. |
| **R-03 Mất cân bằng** | Accuracy cao nhưng Recall thấp. | Báo confusion matrix, F1, MCC, tỷ lệ cửa sổ rỗng. |
| **R-04 Test exposure H7** | Không phải blind test hoàn toàn mới. | Ghi nhận exposure; kiểm chứng độc lập trên freeze, không tuning Test. |
| **R-05 JobStore RAM** | Mất trạng thái khi restart, không multi-worker an toàn. | Giới hạn local một worker; lưu bền job ở giai đoạn sau. |
| **R-06 PG commit/Loki lỗi** | Hai kho lệch, retry ingest gây overlap. | Giữ summary sau commit, đối soát Loki theo runbook. |
| **R-07 Thiếu auth và dữ liệu VNPT** | Rủi ro khi đưa PoC ra production. | Chỉ local; cần phê duyệt, ẩn danh, auth/RBAC trước mở rộng. |
| **R-08 Hiệu năng chưa đo toàn stack** | Không cam kết SLA. | Benchmark có môi trường, thời gian, RAM, throughput xác định rõ. |

### 11.1. Điều kiện hoàn tất tài liệu tốt nghiệp

Nhóm bổ sung họ tên/MSSV, GVHD, mentor, ngày nộp; xác nhận tag freeze và bundle chính thức; đính kèm báo cáo T7–T9, log kiểm thử tích hợp và thống nhất KPI. Các phần Future, một phần hoặc chưa đo được phải giữ trạng thái trung thực.

Kết quả nghiên cứu được đánh giá trên khả năng tái lập và minh chứng theo dataset đã chọn, không chỉ dựa vào số lượng tính năng hay số test. SRS là chuẩn đối chiếu yêu cầu và điều kiện nghiệm thu, không phải báo cáo kết quả cuối cùng.

## Phụ lục A. Bảng cấu hình và tài liệu tham chiếu

Bảng A.1. Tham số cốt lõi

| **Nhóm** | **Giá trị tham chiếu** |
| --- | --- |
| **Chia tập** | random_seed=42; buffer_gap_mins=60; clean_train_only=true; reset_state=true; không shuffle. |
| **Window / Episode** | window_duration_sec=300; gap episode 900 giây; dedup_window_minutes=15. |
| **Rule** | fatal_min_count=1; new_template_min_lines=1; rare_template_burst_min=10; rare_template_train_max=10. |
| **Z-score** | feature_col=f_n_logs; threshold_low=2; medium=3; high=5; critical=10. |
| **Isolation Forest** | n_estimators=100; contamination=0.01; score_quantile=0.99; random_state=42. |
| **Runner output** | Rule_FATAL, Baseline_ZScore, Isolation_Forest; accuracy, precision, recall, f1_score, mcc. |

### A.2. Danh mục tài liệu dự án

**1. Tài liệu đặc tả và thiết kế**

- [README.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/README.md?utm_source=chatgpt.com) – Phạm vi dự án, hướng dẫn cài đặt và vận hành hệ thống.

- [system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/system_analysis_and_design.md?utm_source=chatgpt.com) – Đặc tả FR/NFR chính thức, hợp đồng dữ liệu, kiến trúc và thiết kế hệ thống.

**2. Tài liệu kiểm thử và đánh giá thực nghiệm**

- [evaluation_framework.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/evaluation_framework.md?utm_source=chatgpt.com) – Khung đánh giá thực nghiệm.

- [test_plan.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/test_plan.md?utm_source=chatgpt.com) – Kế hoạch kiểm thử và giao thức đánh giá độc lập.

- [bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/bgl_freeze_manifest.md?utm_source=chatgpt.com) – Thông số đóng băng, mã băm SHA-256 và kết quả kiểm thử tại mốc freeze.

**3. Tài liệu giao diện và hợp đồng dữ liệu**

- [api_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/api_design.md?utm_source=chatgpt.com) – Thiết kế giao diện API.

- [alert_schema.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/alert_schema.md?utm_source=chatgpt.com) – Đặc tả cấu trúc dữ liệu cảnh báo.

- [evidence_schema.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/evidence_schema.md?utm_source=chatgpt.com) – Đặc tả cấu trúc bằng chứng bất thường.

**4. Tài liệu cấu hình và cơ sở dữ liệu**

- [init.sql](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/database/init.sql?utm_source=chatgpt.com) – Cấu trúc cơ sở dữ liệu PostgreSQL.

- [experiment.yaml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/config/experiment.yaml?utm_source=chatgpt.com) – Cấu hình thực nghiệm và các kịch bản đánh giá.

- [detection.yaml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/config/detection.yaml?utm_source=chatgpt.com) – Cấu hình các phương pháp phát hiện bất thường.

- [severity_rules.yaml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/config/severity_rules.yaml?utm_source=chatgpt.com) – Quy tắc phân loại mức độ nghiêm trọng.

- [drain3.ini](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/config/drain3.ini?utm_source=chatgpt.com) – Cấu hình thuật toán Drain3.

**5. Tài liệu kiểm thử tổng thể**

\- **Test Plan tổng thể (Word):** Thống kê 40 file kiểm thử, 448 hàm kiểm thử, danh mục mã TC và mục tiêu kiểm tra theo thống kê của bản báo cáo.

Repository: anhkiet7879/detect-anomaly-network-log. Tài liệu tham chiếu tại snapshot PR \#132, SHA ca0a12426e1cd33ce9375eb4e8bf9665b853c042; chú thích nguồn dẫn đến đúng snapshot.

### A.3. Thuật ngữ và chữ viết tắt

SRS: đặc tả yêu cầu phần mềm; PoC: bản chứng minh khả thi; AIOps: phân tích/học máy hỗ trợ vận hành CNTT; NOC/SOC: trung tâm vận hành mạng/giám sát an toàn thông tin; OOV: mẫu ngoài từ điển Train; MAD: median absolute deviation; MCC: Matthews correlation coefficient; RTM: ma trận truy vết yêu cầu; SLA: cam kết mức dịch vụ; LogQL: ngôn ngữ truy vấn Loki.

[^1]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), chương 1–2, snapshot PR \#132.

[^2]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), mục 2.2 và các hợp đồng IC-1 đến IC-5, snapshot PR \#132.

[^3]: Nhóm đề tài N3.10, [docs/alert_schema.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/alert_schema.md), mục 2–5 và 8, snapshot PR \#132.

[^4]: Nhóm đề tài N3.10, [docs/api_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/api_design.md), mục 5–7, snapshot PR \#132.

[^5]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), mục 2.3 và chương 7, snapshot PR \#132.

[^6]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), chương 4 và 5, snapshot PR \#132.

[^7]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), mục 5.2–5.3, snapshot PR \#132.

[^8]: Nhóm đề tài N3.10, [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/system_analysis_and_design.md), mục 5.4, snapshot PR \#132.

[^9]: Nhóm đề tài N3.10, [reports/bgl_summary.txt](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/reports/bgl_summary.txt), mục 2–3, snapshot PR \#132.

[^10]: Nhóm đề tài N3.10, [docs/evaluation_framework.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/evaluation_framework.md), mục 1–3, snapshot PR \#132.

[^11]: Nhóm đề tài N3.10, [src/evaluation/evaluation.py](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/src/evaluation/evaluation.py), calculate_metrics, validate_fold_data và summarize_folds; đối chiếu src/evaluation/runner.py, run_all, snapshot PR \#132.

[^12]: Nhóm đề tài N3.10, [docs/api_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/api_design.md), mục 1–5, snapshot PR \#132.

[^13]: Nhóm đề tài N3.10, [docs/alert_schema.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/alert_schema.md), mục 2, 5, 8, snapshot PR \#132.

[^14]: Nhóm đề tài N3.10, [database/init.sql](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/database/init.sql), CREATE TABLE log_windows, alerts và alert_loki_bounds, snapshot PR \#132.

[^15]: Nhóm đề tài N3.10, [docs/bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/bgl_freeze_manifest.md), mục 1–3, snapshot PR \#132.

[^16]: Nhóm đề tài N3.10, [docs/bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ca0a12426e1cd33ce9375eb4e8bf9665b853c042/docs/bgl_freeze_manifest.md), mục 3, snapshot PR \#132.
