# N3.10 — Kế hoạch kiểm thử tổng thể (Test Plan)

**Đề tài:** Phát hiện bất thường trong log và dữ liệu vận hành mạng.

**Đơn vị:** Trường Đại học Giao thông Vận tải TP. Hồ Chí Minh (UTH) – VNPT NET.

**Nhóm:** N3.10 | **Tài liệu:** 3.0 — N3.10-TP-3.0 (29/12/2026).

**Giảng viên hướng dẫn:** Lê Văn Quốc Anh.

**Mentor/PM VNPT NET:** VNPT Net 1.

**Sinh viên thực hiện:**

- Nguyễn Anh Kiệt (Lead)
- Nguyễn Minh Huy
- Nguyễn Phạm Thiên Phước
- Lý Duy Khang

Danh mục test case, ma trận truy vết và đánh giá độc lập BGL.

[SRS](srs.md) | [SAD](system_analysis_and_design.md) | [Test Plan](test_plan.md)

**Tài liệu kỹ thuật đối chiếu:** [SAD tại mốc freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/system_analysis_and_design.md) | [Giao thức đánh giá](evaluation_framework.md) | [Test Plan K16 tại mốc freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md) | [Freeze manifest K17](bgl_freeze_manifest.md).

> Bản Markdown chuyển từ tệp Word `Test_Plan_N3_10(1).docx` do nhóm chốt. Nội dung và trạng thái nghiệm thu giữ theo tài liệu gốc; không thay thế các hợp đồng kỹ thuật chuẩn tại `docs/`. Chỉ điều chỉnh định dạng đọc trên GitHub, mục lục và liên kết, không công bố MSSV hoặc trang bìa in.

## Kiểm soát tài liệu

Thông tin định danh

| **Thuộc tính** | **Nội dung** |
| --- | --- |
| **Mã tài liệu** | N3.10-TP-3.0 |
| **Repository** | anhkiet7879/detect-anomaly-network-log |
| **Baseline nghiệm thu** | bgl-freeze-v1.0 (tag đã được xác minh trên GitHub)<br>Commit: ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6 |
| **Tài liệu liên quan** | SRS N3.10 v2.0; docs/test\_plan.md K16; docs/bgl\_freeze\_manifest.md K17; docs/evaluation\_framework.md |
| **Phạm vi** | Core BGL: unit, contract, integration, synthetic T6, đánh giá T7–T9; 40 file test, 448 hàm test\_\*. |
| **Trạng thái** | Cập nhật đến 29/12/2026: T6 đạt tại freeze; T7 đã merge; T8–T9 Technical PASS, PR đang mở. Chưa phải biên bản chấp thuận cuối cùng. |

Lịch sử phiên bản

| **Phiên bản** | **Ngày** | **Thay đổi** |
| --- | --- | --- |
| **1.0** | 20/12/2026 | K16: khóa giao thức test độc lập; bản Word tổng hợp danh mục. |
| **2.0** | 26/12/2026 | Đối chiếu tag chính thức; rà soát 40 file, bổ sung 4 test P6 còn thiếu trong bảng cũ; bổ sung dữ liệu/thao tác, điều kiện kỳ vọng, RTM, thủ tục và biểu mẫu. |
| **3.0** | 29/12/2026 | Bổ sung kết quả T6–T9, audit 13 folds, 21 nhóm Mean ± Std, 30 FP/FN, CI, hash và trạng thái nghiệm thu; giữ nguyên 448 mã TC. |

### Quy ước về số lượng

448 là số hàm test\_\* khai báo trong 40 file Python. 109 hàm có decorator parametrize; một hàm có thể sinh nhiều item thực thi. Manifest tại mốc đóng băng ghi 921 item được thu thập; không được gán một dòng kết quả cho từng hàm nếu chưa thực thi hoặc chưa có node ID thực tế.

Giữ 448 mã TC, 40 file tại tag freeze; không gán PASS theo từng node nếu thiếu JUnit. Kết quả thực thi T6–T9 trình bày tại Mục 6–7; Phụ lục A giữ nguyên oracle nguồn.

## Mục lục

- [1. Mục tiêu, phạm vi và căn cứ](#1-mục-tiêu-phạm-vi-và-căn-cứ)
- [2. Chiến lược, điều kiện thực thi và rủi ro](#2-chiến-lược-điều-kiện-thực-thi-và-rủi-ro)
- [3. Môi trường, dữ liệu và quy trình kiểm thử](#3-môi-trường-dữ-liệu-và-quy-trình-kiểm-thử)
- [4. Danh mục và ma trận truy vết yêu cầu](#4-danh-mục-và-ma-trận-truy-vết-yêu-cầu)
- [5. Test case trọng yếu – dữ liệu và chống leakage](#5-test-case-trọng-yếu--dữ-liệu-và-chống-leakage)
- [6. Giao thức đánh giá độc lập T6–T9](#6-giao-thức-đánh-giá-độc-lập-t6t9)
- [7. Nghiệm thu, số liệu mốc đóng băng và báo cáo](#7-nghiệm-thu-số-liệu-mốc-đóng-băng-và-báo-cáo)
- [8. Quản lý lỗi, trách nhiệm và bàn giao](#8-quản-lý-lỗi-trách-nhiệm-và-bàn-giao)
- [Phụ lục A. Danh mục đầy đủ 448 hàm kiểm thử](#phụ-lục-a-danh-mục-đầy-đủ-448-hàm-kiểm-thử)
- [Phụ lục B. Tài liệu tham chiếu và biểu mẫu bổ sung](#phụ-lục-b-tài-liệu-tham-chiếu-và-biểu-mẫu-bổ-sung)

### Cách sử dụng tài liệu

Phần chính quy định tiêu chí, trình tự và bằng chứng thực tế T6–T9; Phụ lục A là danh mục toàn bộ test case tại freeze để truy vết và tái kiểm tra. PASS thuộc lần thực thi/audit được nêu, không thay cho một lượt chạy mới hoặc phê duyệt cuối cùng.

Trong phụ lục, mỗi mã TC chỉ đến tên hàm Python, số dòng, fixture/tham số hoặc thao tác tiêu biểu, điều kiện kiểm chứng trích từ assertion/raises và mã yêu cầu liên quan ở cấp module. Ký hiệu “…”, hoặc “+ n điều kiện khác”, thể hiện trích lược để tài liệu đọc được; mã nguồn tại tag vẫn là đặc tả chính xác đầy đủ.

## 1. Mục tiêu, phạm vi và căn cứ

### 1.1. Mục tiêu kiểm thử

Test Plan v3.0 kế thừa giao thức K16 tại tag bgl-freeze-v1.0, bổ sung kết quả kiểm thử độ bền T6, đánh giá độc lập T7, kiểm chứng bundle T8 và phân tích lỗi T9. Mục tiêu là cung cấp hồ sơ nghiệm thu Core BGL có thể truy vết, không mở rộng tuyên bố sang dữ liệu mạng VNPT thực tế.[^1]

- Kiểm tra chức năng và các bất biến đầu vào/đầu ra từ log thô đến cảnh báo, evidence và playbook.

- Kiểm tra huấn luyện độc lập theo từng fold, bảo toàn trục thời gian, sạch Train, không sử dụng nhãn/đặc trưng Test để học.

- Kiểm tra giao tiếp FastAPI–PostgreSQL–Loki–Grafana, trường hợp lỗi, biên và phát lại dữ liệu.

- Tạo bằng chứng có thể kiểm chứng lại: commit, môi trường, input/hash, command, JUnit log, prediction và metrics.

### 1.2. Phạm vi

Bảng 1. Phạm vi kiểm thử

| **Trong phạm vi Core BGL** | **Ngoài phạm vi hoặc chưa nghiệm thu** |
| --- | --- |
| **Parser, Drain3, feature A/B, splitter, T6 synthetic.** | Nguồn log thực của VNPT, adapter OpenSSH/TelecomTS chưa thuộc freeze. |
| **Rule_FATAL, Rule_NewTemplate, Rule_RareTemplate, Z-score, Isolation Forest; bundle.** | Rule spike chưa nối; mô hình Logistic Regression/Random Forest từ MVP cũ. |
| **Alert factory/evidence/dedup/severity, Playbook, API, PostgreSQL, Loki, Grafana P6–P8.** | Auth/RBAC production, xử lý tự động, lưu bền job và HA; không tự công bố SLA latency/throughput. |
| **T7 runner 7 scenario, T8 bổ sung pipeline freeze, T9 FP/FN.** | Không chỉnh ngưỡng hoặc detector dựa trên Official Test. |

## 2. Chiến lược, điều kiện thực thi và rủi ro

Bảng 2. Các lớp kiểm thử

| **Lớp** | **Mục tiêu và phương pháp** | **Bằng chứng** |
| --- | --- | --- |
| **Unit / Contract** | Test hàm đơn lẻ, input hợp lệ/lỗi, boundary, kiểu dữ liệu. | pytest, JUnit XML. |
| **Regression / Leakage** | Đưa lỗi cũ thành assertion; kiểm tra gap, reset state và nhãn. | Các test hồi quy, fold audit. |
| **Integration** | Đối chiếu API–DB, Python–SQL, dashboard/Grafana và Loki. | Smoke log, SQL/Grafana results. |
| **Robustness T6** | Missing segment, duplicate và timestamp shift. | Synthetic fixtures + test log. |
| **Independent T7–T9** | Runner chính, frozen inference bổ sung, FP/FN. | 3 CSV, bundle JSON, manifest, FP/FN report. |

### 2.1. Tiêu chí bắt đầu và dừng

- Bắt đầu unit khi đúng commit, Python/dependency đủ; integration khi stack cô lập, fixture và role đã cấu hình; T7 chỉ bắt đầu sau khi verified tag và đủ 4 hash cấu hình.

- Dừng/Block nếu test thu thập lỗi, thiếu fixture/dataset/bundle, hash/config drift, overlap không hợp lệ, hoặc phát hiện nguy cơ leakage. Không sửa detector để chạy qua Official Test.

### 2.2. Rủi ro và cách xử lý

Bảng 3. Rủi ro ưu tiên

| **Rủi ro** | **Biện pháp** |
| --- | --- |
| **Leakage, split qua episode** | Kiểm tra disjoint, gap ≥3.600 s, sạch Train, reset khóa Drain3. |
| **Class imbalance / nhãn BGL** | Báo Recall, Precision, F1, MCC, confusion counts; không suy rộng sang mạng VNPT. |
| **Dịch vụ chưa sẵn sàng / skip** | Phân loại BLOCKED/SKIP; chạy có điều kiện trên stack test cô lập. |
| **Mất tính tái lập** | Lưu tag, hash, seed 42, version sklearn, artifact; git diff nguồn đóng băng. |

## 3. Môi trường, dữ liệu và quy trình kiểm thử

### 3.1. Môi trường tham chiếu

CI dùng Python 3.11 trên Ubuntu và PostgreSQL 16-alpine. Máy người kiểm thử có thể dùng Windows/PowerShell và Docker Desktop; cần đối chiếu phiên bản với requirements.txt và freeze manifest (scikit-learn 1.9.1 khi tái tạo bundle).[^2]

Bảng 4. Chuẩn bị môi trường

| **Hạng mục** | **Điều kiện/thiết lập** |
| --- | --- |
| **Python** | Ưu tiên 3.11 như CI; tạo venv riêng, cài requirements.txt. |
| **Git** | Fetch tags; kiểm tra HEAD, tag và working tree. |
| **Docker Desktop** | Compose stack riêng; PostgreSQL, Grafana, Loki, API; tránh dùng DB/volume thật. |
| **Dữ liệu** | BGL chuẩn, feature parquet, episode CSV, bundle freeze do nhóm bàn giao. |
| **Bảo mật** | Không commit .env/password/DSN; ghi biến môi trường đã che bí mật; Grafana DB role chỉ đọc. |
| **File kết quả** | Tạo reports/test_evidence/ (hoặc thư mục ngoài repo được thống nhất); lưu artifact từng lần chạy. |

### 3.2. Lệnh chạy trên Windows PowerShell

> git fetch --tags
>
> git rev-parse "bgl-freeze-v1.0^{}"
>
> git status --short
>
> python --version
>
> python -m pip install -r requirements.txt
>
> New-Item -ItemType Directory -Force reports/test_evidence
>
> python -m pytest --collect-only -q
>
> python -m pytest -v --tb=short -ra --junitxml=reports/test_evidence/pytest.xml
>
> python -m ruff check src tests scripts

Nếu PowerShell xử lý ký tự {} của Git không đúng, bọc tên revision trong dấu nháy: git rev-parse "bgl-freeze-v1.0^{}". Không chạy pytest khi chưa cài đủ dependency hoặc chưa đến mốc mở Official Test cho T7.

### 3.3. Dữ liệu kiểm thử và quản lý bằng chứng

Bảng 5. Bộ dữ liệu và nguồn oracle

| **Dữ liệu** | **Mục đích và hợp đồng** |
| --- | --- |
| **Synthetic fixture nhỏ** | Tự động tạo theo test source; n_rows=120, seed=42 ở T6; không phải dữ liệu nhãn production. |
| **BGL parsed CSV** | 4.747.953 dòng hợp lệ theo báo cáo parser; 12 trường; 10 dòng quarantine từ tập thô. |
| **bgl_windows_A.parquet** | 61.841 cửa sổ 300 s; 20 feature Bộ A + metadata/labels. Dùng làm đầu vào T7. |
| **data/processed/bgl_episodes.csv** | 730 episode, gap 900 s; không dùng reports/bgl_episodes.csv 820 episode/gap 300 s. |
| **Frozen model bundle** | v_20261225T152524Z_1f4e093651a4, CURRENT và manifest có hash artifact; không đổi khi T8. |
| **Fixture PostgreSQL/Grafana** | Chỉ seed trên stack cô lập; P6 kiểm tra fixture 242 row và các bộ lọc, P7 kiểm tra dedup/drilldown. |

### 3.4. Phương pháp thực thi và bằng chứng

- Chạy từng hàm theo selector pytest: tests/\<file\>.py::\<test_name\>; với parametrization, dùng đúng node ID của --collect-only nếu cần một case cụ thể.

> python -m pytest -v tests/test_splitter.py::test_buffer_gap_must_be_at_least_60_minutes

- Lưu output stdout/stderr, exit code, số passed/failed/skipped/xfailed, JUnit XML và traceback; ghi commit, phiên bản dependency và tên môi trường.

- Khi test không chạy do skip/thiếu service, không sửa assertion để đạt. Khởi tạo môi trường đúng hoặc ghi BLOCKED; bảo toàn log lần lỗi và lần rerun.

## 4. Danh mục và ma trận truy vết yêu cầu

Danh mục tại freeze gồm 40 file và 448 hàm test\_\* (109 hàm có parametrize); các đối chiếu Git ngày 29/12/2026 cho thấy main, nhánh T8 và nhánh T9 không thay đổi src/, config/, scripts/ hoặc tests/ so với freeze. Không cộng các audit T7–T9 vào 448 hàm hoặc 921 pytest item.

Bảng 6. Phân nhóm danh mục kiểm thử tự động

| **Nhóm phụ lục** | **Phạm vi** | **File** | **Hàm test\_\*** |
| --- | --- | --- | --- |
| **A.1** | Parser, template, đặc trưng và chất lượng dữ liệu | 3 | 27 |
| **A.2** | Chia dữ liệu, synthetic faults và đánh giá | 6 | 48 |
| **A.3** | Detector, baseline và evidence mô hình | 6 | 100 |
| **A.4** | Bundle, pipeline và điều phối detector | 4 | 99 |
| **A.5** | Alert Engine, severity, dedup và playbook | 7 | 62 |
| **A.6** | PostgreSQL, Loki và hợp đồng truy vấn | 5 | 47 |
| **A.7** | API FastAPI | 6 | 53 |
| **A.8** | Grafana P6–P8 và nghiệm thu integration | 3 | 12 |
| **Tổng** | Core BGL | 40 | 448 |

### 4.1. Ma trận yêu cầu chức năng (RTM)

Bảng 7. Truy vết SRS v2.0 – nhóm FR

| **Mã yêu cầu** | **Phạm vi kiểm thử** | **Nhóm/phụ lục** |
| --- | --- | --- |
| **FR-01.01–01.03** | Parser, cách ly, nhãn, episode | A.1, A.2, A.4 |
| **FR-02.01–02.04** | Window, features, Drain3, OOV | A.1, A.3, A.4 |
| **FR-03.01–03.04** | Rule, Z-score, IF, bundle và evaluation | A.2, A.3, A.4 |
| **FR-04.01–04.05** | Alert, evidence, severity, dedup, PG | A.3–A.6, A.8 |
| **FR-05.01–05.05** | CLI, ingest/job, overlap, PG/Loki | A.4, A.6, A.7 |
| **FR-06.01–06.03** | List/detail, feedback, dashboard | A.6–A.8 |
| **FR-07.01–07.02** | Mở rộng ngoài phạm vi Core | Không áp dụng nghiệm thu hiện tại |

### 4.2. Truy vết chất lượng và test case ưu tiên

Bảng 8. NFR – phương pháp kiểm tra và bằng chứng

| **Mã SRS** | **Phương pháp** | **Bằng chứng/gate** |
| --- | --- | --- |
| **NFR-01.01** | Benchmark riêng: thời gian parser/fit/inference, RAM/throughput với cấu hình máy. | Biên bản đo; chưa có SLA được phê duyệt. |
| **NFR-02.01** | Leakage: chia thời gian, sạch Train, gap, episode, feature list, reset. | A.1–A.4, T7 fold audit. |
| **NFR-02.02** | Seed, bundle/version/hash, Mean ± Std. | A.2–A.4, T7–T8; manifest. |
| **NFR-03.01** | Validation, parameterized SQL, không lộ lỗi nhạy cảm, quyền chỉ đọc. | A.6–A.8; CI config và quyền DB. |
| **NFR-04.01** | Negative test, idempotency/replay, partial commit, health. | A.4–A.7; integration log. |
| **NFR-05.01** | Schema/module contracts, pytest, Ruff, CI, Docker. | A.1–A.8; CI artifacts. |

### 4.3. Quy ước mức độ ưu tiên

Bảng 9. Mức ưu tiên lập kế hoạch (đề xuất)

| **Mức** | **Quy tắc** | **Ví dụ** |
| --- | --- | --- |
| **P0 (blocking)** | Vi phạm bất biến hoặc luồng cốt lõi, ảnh hưởng nghiệm thu. | Leakage, config drift, sai metric, lỗi ghi DB, schema sai. |
| **P1 (high)** | Lỗi chức năng quan trọng, truy vấn/điều tra bị ảnh hưởng. | Loki links, playbook, dashboard/filter, feedback. |
| **P2 (normal)** | Mức hoàn thiện hoặc tình huống phụ; xem tác động và phạm vi. | Trình bày và báo cáo, lỗi không chặn core. |

Mức P0/P1/P2 là cách triage đề xuất của Test Plan, không khẳng định dự án đã đặt priority cho từng hàm test. Phụ lục ánh xạ yêu cầu cấp module giúp rà soát; không coi mọi test trong module xác minh mọi mã FR được liệt kê.

## 5. Test case trọng yếu – dữ liệu và chống leakage

Các ca dưới đây được triển khai trong phụ lục. Diễn giải tiếng Việt nhằm giúp hội đồng nắm rõ điều kiện, thao tác và kết quả mong đợi; mã test và oracle thực tế là nguồn kiểm chứng.

Bảng 10. Test case ưu tiên – splitter và synthetic faults

| **Mã TC** | **Tiền điều kiện/dữ liệu và bước thực hiện** | **Expected result** |
| --- | --- | --- |
| **SPLITTER-01** | Khởi tạo TimeSeriesDataSplitter với buffer_gap_mins=30; sau đó khởi tạo với 60. | 30 phút: ValueError; 60 phút: buffer_gap_seconds=3600. |
| **SPLITTER-02** | Fixture sample_df: 200 row cách 600 s, y=1 tại 2,4,180. Chia holdout 50%, clean_train_only=True. | Train không rỗng; tất cả y=0; clean_train_applied=True. |
| **SPLITTER-03** | sample_df; holdout 50%, clean_train_only=False; đối chiếu mốc Train/Test. | Train/Test không rỗng; max Train \< min Test; actual_gap ≥3600. |
| **SPLITTER-04** | 6 episode cách 7.200 s, mỗi episode 3 window. Chia holdout theo episode. | Tập ID episode Train và Test rời nhau; một episode có đủ 3 row ở đúng một phía. |
| **SYNTHETIC_FAULT_INJECTION-01** | Sinh 120 dòng bằng seed 42; kiểm tra schema. | 12 trường đúng thứ tự; 120 dòng; line_no duy nhất. |
| **SYNTHETIC_FAULT_INJECTION-03** | Xóa đoạn \[min(ts)+600, +900) của baseline fixture. | Giảm 10 dòng; không còn timestamp trong đoạn; ngoài đoạn không đổi. |
| **SYNTHETIC_FAULT_INJECTION-04** | Lặp chính xác line_no 10, 11, 12. | Tăng 3 dòng; 3 duplicate theo đủ schema. |
| **SYNTHETIC_FAULT_INJECTION-05** | Dịch line_no 30,31,32 thêm 600 s. | Đúng delta; ts_utc khớp epoch và Z; các dòng còn lại không đổi. |

### 5.1. Test case trọng yếu – detector và evaluation

Bảng 11. Oracle của detector và phép đo

| **ID/nhóm kiểm thử** | **Dữ liệu và thao tác** | **Kết quả mong đợi** |
| --- | --- | --- |
| **RULE_FATAL-01** | Tạo DataFrame count FATAL, chạy predict trên thứ tự row ban đầu. | Nhãn biên kèm score bằng float count; giữ thứ tự. |
| **ZSCORE_BASELINE-01** | Train chứa window rỗng và log-volume; fit robust baseline, predict nhỏ hơn/qua median. | Bỏ giá trị 0 khi fit; score âm được clamp về 0; score hữu hạn. |
| **Rule template** | Biên template mới/hiếm, mẫu ID -1/0/dương; dùng test_rule_template.py. | Count đúng; threshold theo cấu hình; OOV không cập nhật template. |
| **Isolation Forest** | Train sạch, cửa sổ rỗng, feature list đúng. Fit/predict/lưu/nạp trên fixture. | Không fit trên window rỗng; score/label tương thích; threshold theo quantile Train, reject schema không hợp lệ. |
| **EVALUATION-01** | Known-answer confusion matrix theo test_evaluation.py. | TP/FP/FN/TN và metric đúng; đối chiếu oracle trong A.2. |
| **BASELINE_VALIDATION-01** | Đọc dataset fixture, đối chiếu predictions mỗi scenario/fold. | Dự đoán đúng tập test, không nhân bản/thiếu dòng, phù hợp ground truth. |

### Oracle được sử dụng khi đánh giá

Rule_FATAL flag khi số FATAL ≥1. Z-score robust dùng log1p, median/MAD và điều kiện z \>3; MAD gần 0 có fallback. Isolation Forest học trên cửa sổ Train sạch không rỗng, điểm bất thường \> quantile 0,99 của Train. Tất cả phải dùng feature list từ config và không đưa y/gt\_\* vào ma trận đầu vào.

Tên test case và biểu thức check cụ thể nằm tại phụ lục; ví dụ nghiệp vụ diễn giải không thay thế threshold/fixture thực sự trong test.

### 5.2. Kiểm thử tích hợp và CI

CI gồm 4 job: lint-and-config, unit-tests, integration-postgres-smoke, docker-build-check. Kết quả hai run CI của PR T8 và T9 đều thành công (Mục 7). Các test tích hợp có điều kiện phải chạy trên môi trường cô lập với DSN/fixture hợp lệ.[^3]

Bảng 12. Test integration ngoài hoặc bổ sung pytest

| **ID** | **Cách kiểm tra** | **Expected result** |
| --- | --- | --- |
| **INT-01** | python scripts/ci_smoke_test.py trên PG đã apply database/init.sql. | API đọc/ghi DB theo smoke; không lỗi hợp đồng. |
| **INT-02** | N310_TEST_PG_DSN đặt DSN test; chạy test_alert_links_sql_parity.py. | Python và SQL trả bounds giống nhau; ít nhất 1 test, không skip/fail/error. |
| **INT-03** | P6_OVERVIEW_TEST=1 với fixture và biến P6 test trên stack cô lập. | P6 8 panel, filter, UTC, total và ACK khớp dữ liệu PG; 1 static + 8 live item. |
| **INT-04** | P7_COMPOSE_TEST=1; kiểm tra test_grafana_dedup.py. | Drilldown theo alert_id, Loki bounds, quyền p7_grafana đúng; 20 live item. |
| **INT-05** | P12_COMPOSE_TEST=1; P12_TEST_GRAFANA_URL; test_grafana_provisioning.py. | Provisioning dashboard/datasource đúng; 4 live item. |
| **CI-01** | Ruff, YAML/Grafana JSON, validate Compose, build Docker API image. | Bốn job CI xanh; không lỗi config, không secret .env tracked. |
| **CI-02** | Unified/P6/P7 overlay smoke, /health PG ready, /alerts 200; role Grafana. | Datasource OK, UID dashboard đúng; quyền SELECT=true, INSERT/UPDATE/DELETE=false. |

Không tự đặt DSN/password của máy thật. Thiết lập biến môi trường theo fixture/test source; khởi động đúng overlay và seed dữ liệu test trước khi bật cờ. Sau kiểm tra, chỉ dọn stack/volume thử nghiệm đã xác định.

## 6. Giao thức đánh giá độc lập T6–T9

### 6.1. T6 – Synthetic Fault Injection

T6 dùng fixture 120 dòng, seed 42, kiểm tra 3 lỗi có kiểm soát cùng schema 12 cột, severity chuẩn hóa, tính tái lập và các trường hợp đầu vào không hợp lệ. 13 hàm được liệt kê tại A.2; tại freeze suite PASS, 33 skip chỉ thuộc bốn nhóm tích hợp (không gồm T6).

> python -m pytest -v tests/test_synthetic_fault_injection.py --junitxml=reports/test_evidence/t6.xml

Bảng 12a. Kết quả kiểm thử độ bền T6

| **Mã TC nguồn** | **Tiêm lỗi / oracle** | **Kết quả ghi nhận** |
| --- | --- | --- |
| SYNTHETIC_FAULT_INJECTION-01, -02 | 120 dòng, 12 cột đúng thứ tự; line_no duy nhất; cùng seed cho dữ liệu giống nhau. | PASS ở suite freeze |
| SYNTHETIC_FAULT_INJECTION-03, -07 | Xóa 10 dòng trong \[min+600, min+900); giữ nguyên phần ngoài; số log theo window 300 s giảm đúng. | PASS ở suite freeze |
| SYNTHETIC_FAULT_INJECTION-04 | Lặp line_no 10, 11, 12; tăng 3 dòng, đúng 3 bản sao theo toàn schema. | PASS ở suite freeze |
| SYNTHETIC_FAULT_INJECTION-05 | Dịch line_no 30, 31, 32 +600 s; ts_utc khớp epoch; dòng khác không đổi. | PASS ở suite freeze |
| SYNTHETIC_FAULT_INJECTION-06, -08…-13 | Schema các biến thể; khoảng xóa lỗi; line_no không biết; shift 0; severity map/norm và CLI. | PASS ở suite freeze |

Giới hạn: 13 hàm chỉ kiểm tra bộ sinh/tiêm lỗi, dữ liệu đã có schema và phép gán cửa sổ 300 giây (đối chiếu số log khi mất đoạn). Chưa chạy dữ liệu lỗi thô qua Parser → Drain3 → detector/Alert Engine; T6 không chứng minh pipeline end-to-end không crash, OOV, hay khả năng chịu log storm.

Bão log: T6 chưa có kịch bản log storm. DEDUP-02 và DETECTOR_BRIDGE-06 là kiểm thử riêng về hợp nhất 4 cảnh báo/cửa sổ liên tiếp thành 1 sự cố và escalation CRITICAL; chỉ chứng minh hành vi dedup trong fixture, không chứng minh năng lực chịu tải/log storm thực tế. Xem Phụ lục A.4–A.5.

Nguồn đối chiếu: [test_synthetic_fault_injection.py](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_synthetic_fault_injection.py); [Freeze Manifest §3](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/bgl_freeze_manifest.md#3-bằng-chứng-kiểm-thử--kiểm-toán-tại-mốc-đóng-băng).; [DEDUP-02](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/tests/test_dedup.py#L69-L110); [DETECTOR_BRIDGE-06](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/tests/test_detector_bridge.py#L258-L313)

### 6.2. T7 – Kiểm tra điều kiện mở Official Test

Freeze tag trỏ đúng commit ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6; PR \#132 đã merge, PR \#127 (MVP) không dùng. T7 mới khởi tạo/fit detector riêng từng fold Train sạch; T8 suy luận bằng bundle đã fit; T9 chỉ kiểm tra prediction đã lưu. Không huấn luyện hoặc chỉnh ngưỡng trên Test tại T7–T9.[^4]

Bảng 13. Checklist trước mở Test

| **Mã** | **Điều kiện bắt buộc** | **Bằng chứng** |
| --- | --- | --- |
| **PRE-01** | Đúng tag, đúng commit, source/config không thay đổi. | git rev-parse; git diff; working tree. |
| **PRE-02** | 4 hash cấu hình khớp manifest; kiểm tra LF trên Windows. | Get-FileHash SHA256. |
| **PRE-03** | Đúng parquet 61.841 cửa sổ và episode 730/gap 900. | Path, kiểm kê rows/schema, hash input. |
| **PRE-04** | Seed=42, gap=60 phút, clean_train_only=true, reset_state=true, không shuffle. | config + test splitter. |
| **PRE-05** | Runner chính thức, 3 detector; chuẩn bị thư mục evidence. | Command, config, environment. |

#### 6.2.1. Kiểm định dữ liệu và tính toàn vẹn trước/sau T7

Bảng 13a. Kết quả PRE-01 đến PRE-05

| **Mã** | **Kết quả thực tế** | **Trạng thái** |
| --- | --- | --- |
| PRE-01 | Tag/SHA đúng; Git diff src/config/scripts/tests rỗng trên main, T8, T9 so với freeze. | PASS |
| PRE-02 | 4/4 config SHA-256 khớp K17 sau khôi phục LF; kiểm định sau chạy 6/6 đầu vào. | PASS |
| PRE-03 | 61.841 window, 26 cột, 20 feature A; 60.787 normal, 1.054 anomaly; 730 episode, 348.460 log bất thường; 0 timestamp trùng; Data Contract 15/15. | PASS |
| PRE-04 | Gap khai báo ≥3.600 s, Train sạch, 13/13 fold không overlap; lifecycle reset/fit kiểm tra tĩnh nguồn frozen. | PASS / PASS_STATIC |
| PRE-05 | Runner exit 0 sau sửa encoding stdout bằng -X utf8; 7 scenario đủ 3 detector. Môi trường Python 3.11.9, sklearn 1.9.1, pandas 2.2.3, numpy 2.4.6, pyarrow 27.0.0, PyYAML 6.0.3; pip check OK. | PASS |

Bảng 13b. Hai hash dữ liệu tại T7 (đối chiếu trước/sau)

| **Tệp** | **SHA-256** | **Kết quả** |
| --- | --- | --- |
| bgl_windows_A.parquet | 07a281ae0e9c0957cc79cb9c18e7dca735a3a554e99fc43bd4545f4af8d7af56 | PASS |
| bgl_episodes.csv | 102eb527582b38d824128b059cc529f874d5139e94e12bacb3c3918e42f399c9 | PASS |

Nguồn đối chiếu: [Báo cáo T7](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_independent_evaluation.md); [manifest kiểm định](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_zero_leakage_manifest.json); [PR \#133](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/133).

### 6.3. T7 – Kịch bản và quy trình thực thi

Bảng 14. Bảy scenario đóng băng

| **Scenario** | **Cách chia** | **Số fold cấu hình** |
| --- | --- | --- |
| **holdout_80_20** | Train 80%, Test 20% theo thời gian (có gap). | 1 |
| **holdout_75_25** | Train 75%, Test 25%. | 1 |
| **holdout_70_30** | Train 70%, Test 30%. | 1 |
| **holdout_60_40** | Train 60%, Test 40%. | 1 |
| **holdout_episodes_70_30** | Episode 70/30, tránh chia cắt episode. | 1 |
| **expanding_cv** | min_train_ratio=0.4; Train mở rộng. | 4 |
| **rolling_cv** | train_window_ratio=0.4; test_window_ratio=0.15. | 4 |

Thực tế T7: 7 kịch bản, 13 folds, 39 detector-fold, 21 nhóm Mean ± Std và 504.126 dòng prediction. Đây là tổng lượt dự đoán theo scenario/fold/detector, không phải số sự cố hay cửa sổ độc lập; các kịch bản có Test trùng nhau.

> git fetch --tags
>
> git switch -c feat/t7-bgl-frozen-evaluation bgl-freeze-v1.0
>
> Get-FileHash -Algorithm SHA256 -Path config/detection.yaml, config/experiment.yaml, config/severity_rules.yaml, config/drain3.ini
>
> python -X utf8 -u src/evaluation/runner.py --config config/experiment.yaml

### Khôi phục LF nếu 4 hash không khớp do line endings

Sao lưu mọi thay đổi trước khi ghi đè. Chỉ khi đã xác định vấn đề line ending từ checkout cũ, thực hiện các lệnh sau và kiểm tra lại hash; không mở Test nếu chưa khớp.

> Remove-Item config/detection.yaml, config/experiment.yaml, config/severity_rules.yaml, config/drain3.ini
>
> git restore --source=bgl-freeze-v1.0 --worktree -- config/detection.yaml config/experiment.yaml config/severity_rules.yaml config/drain3.ini

### 6.4. T7 – Oracle và artifact đánh giá

Bảng 15. Tiêu chí kiểm định CSV

| **Artifact** | **Cột chính / kiểm định** |
| --- | --- |
| **evaluation_folds_raw.csv** | scenario, fold, detector, train_size, test_size, gap_size, TP, FP, FN, TN, Precision, Recall, F1, Accuracy, MCC; count nguyên không âm, tổng confusion = test_size, không trùng khóa. |
| **evaluation_mean_std_summary.csv** | scenario, detector, folds; metric_mean, metric_std, cột Mean±Std. Runner dùng ddof=0, std=0 nếu 1 fold. Hàm summarize_folds T3 ghi n/a cho 1 fold và có Overall; nêu script khi báo cáo. |
| **baseline_predictions.csv** | scenario, fold, detector, ts_epoch, y_true, y_pred, score; nhãn 0/1, score hữu hạn, đúng window và thứ tự. Xuất đủ 3 detector. |
| **Kiểm toán leakage** | Train trước Test; không overlap, gap tối thiểu, clean Train, lấy ngưỡng từ Train, kiểm tra schema feature không chứa y/gt\_\*. |

### Oracle phép đo

Precision=TP/(TP+FP); Recall=TP/(TP+FN); F1=2PR/(P+R); Accuracy=(TP+TN)/N; MCC=(TP×TN−FP×FN)/√\[(TP+FP)(TP+FN)(TN+FP)(TN+FN)\]. Trường hợp mẫu số 0 xử lý theo implementation. Mean và Std population dùng đúng nhóm scenario/detector và ddof=0. Không dùng Accuracy đơn độc vì dữ liệu mất cân bằng.

### Kết quả thực tế – đối chiếu từng fold

Bảng 16. Confusion matrix mẫu – holdout_80_20, fold 0

| **Scenario/fold** | **Detector** | **Train/Test/Gap** | **TP/FP/FN/TN** | **Kết quả** |
| --- | --- | --- | --- | --- |
| **holdout_80_20/0** | Rule_FATAL | 48.574 / 12.357 / 11 | 155 / 64 / 0 / 12.138 | PASS |
| **holdout_80_20/0** | Baseline_ZScore | 48.574 / 12.357 / 11 | 30 / 50 / 125 / 12.152 | PASS |
| **holdout_80_20/0** | Isolation_Forest | 48.574 / 12.357 / 11 | 38 / 8 / 117 / 12.194 | PASS |

Nguồn chính thức: CSV và manifest T7 đã merge PR \#133 tại f32180f; không dùng kết quả CSV cũ trong tag hoặc MVP \#127.

#### 6.4.1. Kết quả kiểm toán Zero Data Leakage

Bảng 16a. 13 fold thực tế (số window; khoảng cách tính bằng giây)

| **Kịch bản** | **Fold** | **Train** | **Gap** | **Test** | **Train +** | **Test +** | **Gap khai báo / quan sát** | **Audit** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| holdout_80_20 | 0 | 48574 | 11 | 12357 | 0 | 155 | 3,600 / 3,600 | PASS |
| holdout_75_25 | 0 | 45545 | 11 | 15449 | 0 | 218 | 3,600 / 3,600 | PASS |
| holdout_70_30 | 0 | 42479 | 11 | 18541 | 0 | 244 | 3,600 / 3,600 | PASS |
| holdout_60_40 | 0 | 36368 | 11 | 24725 | 0 | 315 | 3,600 / 3,600 | PASS |
| holdout_episodes_70_30 | 0 | 38132 | 133 | 22814 | 0 | 292 | 40,200 / 40,500 | PASS |
| expanding_cv | 0 | 24288 | 11 | 9265 | 0 | 248 | 3,600 / 3,600 | PASS |
| expanding_cv | 1 | 33316 | 11 | 9265 | 0 | 113 | 3,600 / 3,600 | PASS |
| expanding_cv | 2 | 42479 | 11 | 9265 | 0 | 151 | 3,600 / 3,600 | PASS |
| expanding_cv | 3 | 51604 | 11 | 9265 | 0 | 93 | 3,600 / 3,600 | PASS |
| rolling_cv | 0 | 24288 | 11 | 9277 | 0 | 248 | 3,600 / 3,600 | PASS |
| rolling_cv | 1 | 24225 | 11 | 9277 | 0 | 113 | 3,600 / 3,600 | PASS |
| rolling_cv | 2 | 24210 | 11 | 9277 | 0 | 151 | 3,600 / 3,600 | PASS |
| rolling_cv | 3 | 24363 | 11 | 9265 | 0 | 93 | 3,600 / 3,600 | PASS |

Train +/Test + là số cửa sổ nhãn dương. Trong tất cả 13 folds: giao Train–Gap, Train–Test và Gap–Test bằng 0. Gap quan sát là Test min − Train sạch max. Episode gap khai báo 40.200 s, gap quan sát 40.500 s; các fold còn lại 3.600 s.

B03: kiểm tra tĩnh runner.py dòng 636–679 xác nhận constructor mới trong vòng lặp, fit(train_df) rồi predict(test_df). Không có trace runtime lịch sử về object identity, không đồng nhất PASS_STATIC với runtime trace. Không chạy lại Official Test để bổ sung manifest.

Nguồn đối chiếu: [Manifest T7](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_zero_leakage_manifest.json); [Runner frozen](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/src/evaluation/runner.py#L636-L679).

#### 6.4.2. Kiểm định độc lập kết quả và sai khác H7

Bảng 16b. Đối chiếu kết quả T7

| **Mã audit** | **Phép kiểm** | **Kết quả** |
| --- | --- | --- |
| T7-A01 | Số lượng scenario/fold/detector-fold: 7/13/39. | PASS |
| T7-A02 | 504.126 prediction; khóa (scenario, fold, detector, ts_epoch) duy nhất; nhãn nhị phân, score hữu hạn. | PASS |
| T7-A03 | Timestamps và ground truth khớp chính xác 39 nhóm; TP+FP+FN+TN = test_size. | PASS |
| T7-A04 | 39 × 5 = 195 chỉ số Precision, Recall, F1, Accuracy, MCC tái tính. | 195/195 PASS |
| T7-A05 | 21 × 5 × 2 = 210 giá trị Mean và Std dân số, ddof=0. | 210/210 PASS |
| T7-A06 | 4 hash config + 2 hash dữ liệu không thay đổi, Git diff nguồn rỗng. | 6/6 PASS |

Review PR \#133 (B01–B03): xuất lại Markdown UTF-8 và kiểm tra ký tự lỗi; giữ baseline_predictions.csv nguyên byte gốc ngoài Git; bổ sung manifest chứa hash, biên epoch, membership và kết quả đối soát. PR đã merge ngày 28/12/2026 theo trạng thái GitHub; không cần chạy lại Official Test.

F-01: H7 và T7 trùng 36/39 detector-fold về train_size, test_size và confusion counts. Ba dòng holdout_episodes_70_30/0 tăng test_size từ 22.813 lên 22.814 và nhãn dương từ 291 lên 292 do bằng chứng căn mốc episode 510 (raw start 1129546582) xuống 1129546500. Tại window này y_true=1; Rule_FATAL=1, ZScore=0, IF=0, tương ứng +1 TP của Rule và +1 FN của mỗi detector còn lại. Lọc từ raw start cho đúng 22.813; chưa có prediction H7 theo timestamp để chứng minh chính xác membership/root cause lịch sử.

Lưu ý minh bạch: H7 trước đóng băng đã quan sát tập Test khi chốt q = 0.99; lượt chạy T7–T8 trên bgl-freeze-v1.0 đóng vai trò kiểm chứng tái lập độc lập không chỉnh ngưỡng.

Nguồn đối chiếu: [PR \#133](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/133); [T7 report §10–13](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_independent_evaluation.md); [Raw CSV](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/evaluation_folds_raw.csv).

#### 6.4.3. Kết quả thực nghiệm đầy đủ Mean ± Std (T7–T8)

Bảng sử dụng evaluation_mean_std_summary.csv đã merge PR \#133, làm tròn 4 chữ số thập phân; n = số fold; Std dân số (ddof=0). Holdout một fold có Std = 0, không phải bằng chứng không biến động giữa lần chạy.

Bảng 16c. Mean ± Std — bốn holdout theo tỷ lệ

| **Kịch bản** | **Detector** | **n** | **Precision** | **Recall** | **F1** | **MCC** | **Accuracy** |
| --- | --- | --- | --- | --- | --- | --- | --- |
| holdout\_80\_20 | Rule\_FATAL | 1 | 0.7078<br>± 0.0000 | 1.0000<br>± 0.0000 | 0.8289<br>± 0.0000 | 0.8391<br>± 0.0000 | 0.9948<br>± 0.0000 |
|  | Baseline\_ZScore | 1 | 0.3750<br>± 0.0000 | 0.1935<br>± 0.0000 | 0.2553<br>± 0.0000 | 0.2629<br>± 0.0000 | 0.9858<br>± 0.0000 |
|  | Isolation\_Forest | 1 | 0.8261<br>± 0.0000 | 0.2452<br>± 0.0000 | 0.3781<br>± 0.0000 | 0.4468<br>± 0.0000 | 0.9899<br>± 0.0000 |
| holdout\_75\_25 | Rule\_FATAL | 1 | 0.7026<br>± 0.0000 | 0.9862<br>± 0.0000 | 0.8206<br>± 0.0000 | 0.8298<br>± 0.0000 | 0.9939<br>± 0.0000 |
|  | Baseline\_ZScore | 1 | 0.3583<br>± 0.0000 | 0.1972<br>± 0.0000 | 0.2544<br>± 0.0000 | 0.2582<br>± 0.0000 | 0.9837<br>± 0.0000 |
|  | Isolation\_Forest | 1 | 0.8545<br>± 0.0000 | 0.2156<br>± 0.0000 | 0.3443<br>± 0.0000 | 0.4259<br>± 0.0000 | 0.9884<br>± 0.0000 |
| holdout\_70\_30 | Rule\_FATAL | 1 | 0.5995<br>± 0.0000 | 0.9631<br>± 0.0000 | 0.7390<br>± 0.0000 | 0.7561<br>± 0.0000 | 0.9910<br>± 0.0000 |
|  | Baseline\_ZScore | 1 | 0.2196<br>± 0.0000 | 0.1926<br>± 0.0000 | 0.2052<br>± 0.0000 | 0.1958<br>± 0.0000 | 0.9804<br>± 0.0000 |
|  | Isolation\_Forest | 1 | 0.7931<br>± 0.0000 | 0.1885<br>± 0.0000 | 0.3046<br>± 0.0000 | 0.3834<br>± 0.0000 | 0.9887<br>± 0.0000 |
| holdout\_60\_40 | Rule\_FATAL | 1 | 0.5543<br>± 0.0000 | 0.9714<br>± 0.0000 | 0.7059<br>± 0.0000 | 0.7298<br>± 0.0000 | 0.9897<br>± 0.0000 |
|  | Baseline\_ZScore | 1 | 0.0577<br>± 0.0000 | 0.0190<br>± 0.0000 | 0.0286<br>± 0.0000 | 0.0261<br>± 0.0000 | 0.9835<br>± 0.0000 |
|  | Isolation\_Forest | 1 | 0.7705<br>± 0.0000 | 0.1492<br>± 0.0000 | 0.2500<br>± 0.0000 | 0.3360<br>± 0.0000 | 0.9886<br>± 0.0000 |

Nguồn đối chiếu: [CSV Mean ± Std sau merge](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/evaluation_mean_std_summary.csv).

#### 6.4.3. Kết quả thực nghiệm (tiếp theo)

Bảng 16d. Mean ± Std — holdout episode và cross-validation

| **Kịch bản** | **Detector** | **n** | **Precision** | **Recall** | **F1** | **MCC** | **Accuracy** |
| --- | --- | --- | --- | --- | --- | --- | --- |
| holdout\_episodes\_70\_30 | Rule\_FATAL | 1 | 0.5593<br>± 0.0000 | 0.9692<br>± 0.0000 | 0.7093<br>± 0.0000 | 0.7322<br>± 0.0000 | 0.9898<br>± 0.0000 |
|  | Baseline\_ZScore | 1 | 0.2033<br>± 0.0000 | 0.1678<br>± 0.0000 | 0.1839<br>± 0.0000 | 0.1751<br>± 0.0000 | 0.9809<br>± 0.0000 |
|  | Isolation\_Forest | 1 | 0.7843<br>± 0.0000 | 0.1370<br>± 0.0000 | 0.2332<br>± 0.0000 | 0.3249<br>± 0.0000 | 0.9885<br>± 0.0000 |
| expanding\_cv | Rule\_FATAL | 4 | 0.6061<br>± 0.0836 | 0.9821<br>± 0.0246 | 0.7463<br>± 0.0670 | 0.7655<br>± 0.0572 | 0.9894<br>± 0.0033 |
|  | Baseline\_ZScore | 4 | 0.1529<br>± 0.1101 | 0.0902<br>± 0.0979 | 0.0991<br>± 0.0969 | 0.1006<br>± 0.0944 | 0.9801<br>± 0.0077 |
|  | Isolation\_Forest | 4 | 0.5673<br>± 0.1746 | 0.1079<br>± 0.0733 | 0.1768<br>± 0.1132 | 0.2363<br>± 0.1235 | 0.9842<br>± 0.0071 |
| rolling\_cv | Rule\_FATAL | 4 | 0.6061<br>± 0.0836 | 0.9821<br>± 0.0246 | 0.7463<br>± 0.0670 | 0.7655<br>± 0.0572 | 0.9895<br>± 0.0033 |
|  | Baseline\_ZScore | 4 | 0.2133<br>± 0.1090 | 0.1724<br>± 0.1454 | 0.1768<br>± 0.1416 | 0.1737<br>± 0.1362 | 0.9791<br>± 0.0068 |
|  | Isolation\_Forest | 4 | 0.5465<br>± 0.1990 | 0.1274<br>± 0.1170 | 0.1963<br>± 0.1667 | 0.2459<br>± 0.1694 | 0.9845<br>± 0.0071 |

Bảng 16e. FPR (%) Mean ± Std theo kịch bản (tái tính từ raw CSV)

| **Kịch bản** | **Rule_FATAL** | **Baseline_ZScore** | **Isolation_Forest** |
| --- | --- | --- | --- |
| holdout_80_20 | 0.5245 ± 0.0000 | 0.4098 ± 0.0000 | 0.0656 ± 0.0000 |
| holdout_75_25 | 0.5975 ± 0.0000 | 0.5055 ± 0.0000 | 0.0525 ± 0.0000 |
| holdout_70_30 | 0.8581 ± 0.0000 | 0.9127 ± 0.0000 | 0.0656 ± 0.0000 |
| holdout_60_40 | 1.0078 ± 0.0000 | 0.4015 ± 0.0000 | 0.0574 ± 0.0000 |
| holdout_episodes_70_30 | 0.9901 ± 0.0000 | 0.8525 ± 0.0000 | 0.0488 ± 0.0000 |
| expanding_cv | 1.0406 ± 0.3192 | 0.4935 ± 0.6145 | 0.1046 ± 0.0582 |
| rolling_cv | 1.0394 ± 0.3185 | 0.6838 ± 0.5325 | 0.1126 ± 0.0633 |

FPR = FP/(FP+TN) × 100%; tổng hợp trung bình và độ lệch chuẩn theo fold. Không dùng Accuracy làm chỉ số chính. Ưu tiên Precision, Recall, F1, MCC và Episode Recall theo giao thức episode riêng; chưa có bằng chứng số Episode Recall trong bộ CSV này.

### 6.5. T8 – Kiểm chứng Frozen Model Bundle

Bundle chính thức: v_20261225T152524Z_1f4e093651a4. Nhận bundle và kiểm SHA-256 của 6 artifact theo §2.2 của manifest. Nếu tái tạo, dùng thư mục models/bgl_rebuild; không ghi đè models/bgl/CURRENT. Strict-config xác minh detection.yaml và metadata (thresholds, window_sec, dedup, versions), không thay thế việc kiểm đủ 4 hash.[^5]

Bảng 17. Đặc tả hash cấu hình tại freeze

| **Tệp** | **SHA-256 chuẩn trong manifest** |
| --- | --- |
| **config/detection.yaml** | 09737c1d351f35aa0c400c394f82a0d6722ce7df71977f87b88928b990fa7047 |
| **config/experiment.yaml** | 629030e5989df85d22185dd9a9b70e4c12ad7d0d2d220013a8cb716e070902af |
| **config/severity_rules.yaml** | b4f24c12088ba3ed945a82d5566111c90cadfd39153cfbf992f0670a795036b9 |
| **config/drain3.ini** | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 |

Tập Test khóa tại epoch 1132683600: 481.379/4.747.953 dòng BGL, Test min 1132683823, max 1136390405; Train raw max 1132679173, khoảng cách quan sát 4.650 s. 12.357 window, đúng holdout_80_20. Không sử dụng ngưỡng chia theo dòng làm mất window đầu.

> python -X utf8 scripts/run_pipeline.py run --csv data/processed/bgl_test_locked.csv --bundle-dir models/bgl --strict-config --no-overlap-check --out-alerts-json reports/evaluation/t8_bundle_alerts.json

T8 không bật --write-pg/--push-loki; không có --dry-run. overlap_checked=false: kiểm tra biên từ dữ liệu khóa, không tuyên bố overlap runtime. Chỉ đối chiếu dự đoán nhị phân 3 detector trên holdout 80/20; không diễn giải 530 alert dedup thành TP hoặc chạy lại 7 scenario.

#### 6.5.1. Bằng chứng kiểm chứng bundle chính thức

Bảng 17a. Sáu artifact bundle xác minh khi cài và sau suy luận

| **Tệp** | **SHA-256** | **Kết quả** |
| --- | --- | --- |
| bundle_manifest.json | 9eb06407e579c6ad663ca4f89d7daba69c58c64a679ca09f234307b6f0c6afc8 | PASS |
| drain3.ini | d46fed01bc3aea6a052b9bf5ff796aa7e6dab8d9033e70f7f0a90db4d41a0964 | PASS |
| drain3_state.bin | eb08dc4a03ef1ce4bf67f29bae9cac1f29db76832b99cdd2b504cffbf125a62b | PASS |
| isolation_forest.joblib | ad555804034232dc06d52d38d1199716fb2ce4b98fedb4c14135e912ee4211c0 | PASS |
| manifest.json | 0495e505051ee0a3f20adab3035f0fe10a0a70037462f4e071135cc397a346a5 | PASS |
| zscore_baseline.json | 31cfe6f039af1bf0a122c95d1ce4bf98d82de3d68fab96a4bc650da2dfbc75e3 | PASS |

Bảng 17b. Kết quả thực thi Frozen Pipeline

| **Hạng mục** | **Giá trị thực tế** | **Trạng thái** |
| --- | --- | --- |
| Config/bundle | 4/4 config; 6/6 artifact; đúng CURRENT v_20261225T152524Z_1f4e093651a4. | PASS |
| Đọc & parse | 481.379/481.379, quarantine 0; 12.357 windows. | PASS |
| Alert contract | 530/530 Alert Schema; 530/530 Evidence Schema. | PASS |
| Dedup | 827 raw → 530 dedup, giảm 297 (35,91%). | PASS |
| Run | Exit 0, 53,06 s tại máy Khang; PG = 0, Loki = 0. | PASS offline |

Nguồn đối chiếu: [T8 benchmark (head \#135)](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/2907d41f1928e3e683606a7583e8da6aa7109d25/reports/evaluation/t8_benchmark_comparison.md); [run summary](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/2907d41f1928e3e683606a7583e8da6aa7109d25/reports/evaluation/t8_bundle_run_summary.json); [independent audit](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/2907d41f1928e3e683606a7583e8da6aa7109d25/reports/evaluation/t8_independent_audit.json).

#### 6.5.2. Parity T7–T8 và nhận định

Bảng 17c. Alert theo detector và parity cửa sổ dương

| **Detector** | **T8 raw** | **T8 dedup** | **T7 dương** | **T7-only / T8-only** | **Kết luận** |
| --- | --- | --- | --- | --- | --- |
| Rule_FATAL | 219 | 142 | 219 | 0 / 0 | PASS |
| Rule_NewTemplate | 469 | 281 | — | — | Ngoài T7 |
| Rule_RareTemplate | 13 | 11 | — | — | Ngoài T7 |
| Baseline_ZScore | 80 | 52 | 80 | 0 / 0 | PASS |
| Isolation_Forest | 46 | 44 | 46 | 0 / 0 | PASS |
| Tổng | 827 | 530 | — | — |  |

Tập timestamp dự đoán bất thường trùng 3/3 detector, không có timestamp chỉ xuất hiện ở một lượt. Đây là parity nhãn nhị phân trên tiếp cận offline, không chứng minh anomaly score giống tuyệt đối hoặc end-to-end DB/Loki.

Theo F1 trung bình từng kịch bản, Rule_FATAL cao nhất 7/7; IF vượt Z-score 7/7. Đối chiếu từng fold: IF thắng 11/13, không thắng 2 fold rolling_cv (fold 1: IF 0,0504 \< Z-score 0,0952; fold 3: IF 0,2034 \< Z-score 0,3846). Vì vậy, không kết luận IF vượt Z-score ở mọi fold.

Holdout 80/20: IF Precision 0,8261, Recall 0,2452, F1 0,3781; 8 FP, 117 FN, FPR 0,0656%. Rule_FATAL Recall 1,0000, F1 0,8289. FPR trung bình theo kịch bản của IF 0,0488–0,1126%; Recall còn thấp. IF là tín hiệu bổ trợ, không thay thế luật.

76,56% cửa sổ BGL rỗng (theo số liệu thống nhất của nhóm). Tỷ lệ bất thường 1.054/61.841 ≈ 1,70%, Accuracy dễ cao khi đa số nhãn âm. Nhãn BGL gắn chặt FATAL/FAILURE; không suy rộng Rule_FATAL ra nguồn log VNPT. Chưa đủ bằng chứng để khẳng định IF phát hiện thêm bất thường không FATAL; cần kiểm chứng riêng ngoài T7–T9 đã freeze.

Trạng thái 29/12/2026: Technical PASS; PR \#135 mở, CI 4/4 PASS (run 52159847259); chờ nghiệm thu reviewer/merge.

Nguồn đối chiếu: [PR \#135](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/135); [CI T8](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52159847259).; [CSV raw theo fold (PR \#133)](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/evaluation_folds_raw.csv)

### 6.6. T9 – Phân tích False Positive và False Negative

T9 đọc artifact predictions gốc 504.126 dòng; FP (y_true=0, y_pred=1), FN (y_true=1, y_pred=0). Chọn 5 FP + 5 FN mỗi detector theo phân tầng severity, loại trùng timestamp trong nhóm detector/loại lỗi, FP theo vị trí phân bố volume và FN ưu tiên alert type khác nhau. Không xếp hạng bằng score; lấy mẫu có chủ đích, không đại diện thống kê.

Bảng 18. Trường thông tin và quy ước phân tích lỗi

| **Trường** | **Giá trị cần lưu** |
| --- | --- |
| **Case ID / loại lỗi** | RF/ZS/IF-FP/FN-01…05; mã được giữ nguyên từ t9_selected_cases.csv. |
| **Nguồn dự đoán** | scenario, fold, ts_epoch, UTC, source=bgl; dòng mapping ở baseline_predictions.csv. |
| **Nhãn và score** | y_true, y_pred, score, threshold nếu có bằng chứng từ fold/model; không bịa threshold từng fold. |
| **Ngữ cảnh feature** | f_n_logs, severity, node/component và feature nổi bật; tra đúng cửa sổ timestamp. |
| **Giả thuyết nguyên nhân** | Ví dụ FATAL thật nhưng label NORMAL; tăng volume hợp lệ; IF không phân biệt lớp. Chỉ ghi khi dữ liệu ủng hộ. |
| **Bằng chứng** | CSV, feature row, log trích dẫn, phiên bản detector; phân biệt giả thuyết và kết luận. |

#### 6.6.1. Kết quả lựa chọn và tái dựng bằng chứng

Bảng 18a. Thống kê lỗi tổng thể T7 và số mẫu lựa chọn

| **Detector** | **Lỗi** | **Lượt lỗi** | **Window duy nhất** | **Mẫu** |
| --- | --- | --- | --- | --- |
| Rule_FATAL | FP | 1539 | 379 | 5 |
| Rule_FATAL | FN | 54 | 12 | 5 |
| Baseline_ZScore | FP | 1014 | 250 | 5 |
| Baseline_ZScore | FN | 2131 | 598 | 5 |
| Isolation_Forest | FP | 132 | 47 | 5 |
| Isolation_Forest | FN | 2086 | 568 | 5 |

Bảng 18b. Audit T9

| **Mã** | **Kết quả kiểm tra** | **Trạng thái** |
| --- | --- | --- |
| T9-A01 | 30 case trên 25 window, mỗi detector 5 FP/5 FN; không trùng trong nhóm. | PASS |
| T9-A02 | Trích 15.794 dòng log từ 4.747.953; đúng 25 window và biên 300 s, line_no duy nhất. | PASS |
| T9-A03 | 25 × 20 = 500 feature Bộ A tái dựng, nhãn/count/type GT đúng; 30/30 case khớp. | PASS |
| T9-A04 | 13/13 Train sạch và timestamp hash khớp; Rule và ZScore mỗi loại 168.042 quyết định được kiểm chứng; sai số ZScore tối đa 8,88×10⁻¹⁶. | PASS |
| T9-A05 | 13/13 khoảng ngưỡng IF tương thích quyết định đã lưu; không fit/predict lại và không có exact threshold từng fold lịch sử. | PASS consistency |

Lượt lỗi có thể đếm lại cùng window ở nhiều scenario. Vì vậy không cộng thành số sự cố độc lập, không suy diễn phân bố nguyên nhân từ mẫu có chủ đích.

Nguồn đối chiếu: [T9 report](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_fp_fn_analysis.md); [selection manifest](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_selection_manifest.json); [decision evidence](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_decision_evidence.json); [log evidence](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_log_evidence.json).

#### 6.6.2. Phân tích 10 mẫu – Rule_FATAL

Bảng 18c. 5 FP và 5 FN; khóa truy vết scenario/fold/epoch

| **Case ID** | **Kịch bản / fold<br>Epoch** | **Bằng chứng cửa sổ** | **GT→pred<br>Score** | **Diễn giải quyết định** |
| --- | --- | --- | --- | --- |
| RF-FP-01 | expanding\_cv / 0<br>1127108700 | 256 log; FATAL 256; FAILURE 0<br>GT lines: 0 | 0→1<br>256.000000 | Có FATAL nhưng GT=0; luật kích hoạt. |
| RF-FP-02 | expanding\_cv / 0<br>1127185800 | 32 log; FATAL 32; FAILURE 0<br>GT lines: 0 | 0→1<br>32.000000 | Có FATAL nhưng GT=0; luật kích hoạt. |
| RF-FP-03 | expanding\_cv / 1<br>1128510300 | 1033 log; FATAL 1024; FAILURE 0<br>GT lines: 0 | 0→1<br>1024.000000 | Có FATAL nhưng GT=0; luật kích hoạt. |
| RF-FP-04 | holdout\_episodes\_70\_30 / 0<br>1129633200 | 1 log; FATAL 1; FAILURE 0<br>GT lines: 0 | 0→1<br>1.000000 | Có FATAL nhưng GT=0; luật kích hoạt. |
| RF-FP-05 | holdout\_episodes\_70\_30 / 0<br>1131128400 | 8 log; FATAL 8; FAILURE 0<br>GT lines: 0 | 0→1<br>8.000000 | Có FATAL nhưng GT=0; luật kích hoạt. |
| RF-FN-01 | expanding\_cv / 0<br>1125550500 | 2 log; FATAL 0; FAILURE 1<br>GT lines: 1 | 1→0<br>0.000000 | Không FATAL, có FAILURE; luật không kích hoạt. MASABNORM |
| RF-FN-02 | expanding\_cv / 0<br>1127485800 | 3 log; FATAL 0; FAILURE 2<br>GT lines: 2 | 1→0<br>0.000000 | Không FATAL, có FAILURE; luật không kích hoạt. MONNULL, MONPOW |
| RF-FN-03 | holdout\_episodes\_70\_30 / 0<br>1130868000 | 8 log; FATAL 0; FAILURE 1<br>GT lines: 1 | 1→0<br>0.000000 | Không FATAL, có FAILURE; luật không kích hoạt. MASNORM |
| RF-FN-04 | holdout\_episodes\_70\_30 / 0<br>1131402900 | 41 log; FATAL 0; FAILURE 13<br>GT lines: 1 | 1→0<br>0.000000 | Không FATAL, có FAILURE; luật không kích hoạt. MONPOW |
| RF-FN-05 | holdout\_episodes\_70\_30 / 0<br>1132329300 | 301 log; FATAL 0; FAILURE 265<br>GT lines: 1 | 1→0<br>0.000000 | Không FATAL, có FAILURE; luật không kích hoạt. MONILL |

Mỗi mã case đối chiếu được prediction, feature row, log đã parse và GT; không sửa mô hình hoặc tạo prediction mới.

Nguồn đối chiếu: [CSV mẫu T9](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_selected_cases.csv); [Báo cáo chi tiết](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_fp_fn_analysis.md).

#### 6.6.3. Phân tích 10 mẫu – Baseline_ZScore

Bảng 18d. 5 FP và 5 FN; khóa truy vết scenario/fold/epoch

| **Case ID** | **Kịch bản / fold<br>Epoch** | **Bằng chứng cửa sổ** | **GT→pred<br>Score** | **Diễn giải quyết định** |
| --- | --- | --- | --- | --- |
| ZS-FP-01 | expanding\_cv / 0<br>1127244000 | 2225 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>3.102303 | Volume vượt ngưỡng 3, GT=0. |
| ZS-FP-02 | holdout\_80\_20 / 0<br>1134160500 | 1733 log; FATAL 1733; FAILURE 0<br>GT lines: 0 | 0→1<br>3.478891 | Volume vượt ngưỡng 3, GT=0. |
| ZS-FP-03 | holdout\_episodes\_70\_30 / 0<br>1130766600 | 1379 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>3.338698 | Volume vượt ngưỡng 3, GT=0. |
| ZS-FP-04 | holdout\_episodes\_70\_30 / 0<br>1131065400 | 847 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>3.039731 | Volume vượt ngưỡng 3, GT=0. |
| ZS-FP-05 | holdout\_episodes\_70\_30 / 0<br>1131692400 | 5120 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>4.143747 | Volume vượt ngưỡng 3, GT=0. |
| ZS-FN-01 | holdout\_episodes\_70\_30 / 0<br>1131402900 | 41 log; FATAL 0; FAILURE 13<br>GT lines: 1 | 1→0<br>1.194688 | Volume không vượt ngưỡng 3; severity/type không được dùng trực tiếp. MONPOW |
| ZS-FN-02 | holdout\_80\_20 / 0<br>1133650200 | 238 log; FATAL 236; FAILURE 1<br>GT lines: 236 | 1→0<br>2.262217 | Volume không vượt ngưỡng 3; severity/type không được dùng trực tiếp. APPSEV, MASABNORM |
| ZS-FN-03 | expanding\_cv / 1<br>1128189600 | 175 log; FATAL 123; FAILURE 0<br>GT lines: 3 | 1→0<br>1.736119 | Volume không vượt ngưỡng 3; severity/type không được dùng trực tiếp. KERNMC, KERNRTSP |
| ZS-FN-04 | holdout\_episodes\_70\_30 / 0<br>1130052300 | 78 log; FATAL 25; FAILURE 0<br>GT lines: 1 | 1→0<br>1.582566 | Volume không vượt ngưỡng 3; severity/type không được dùng trực tiếp. KERNMC |
| ZS-FN-05 | holdout\_80\_20 / 0<br>1133726700 | 175 log; FATAL 175; FAILURE 0<br>GT lines: 175 | 1→0<br>2.074361 | Volume không vượt ngưỡng 3; severity/type không được dùng trực tiếp. KERNMNTF |

Mỗi mã case đối chiếu được prediction, feature row, log đã parse và GT; không sửa mô hình hoặc tạo prediction mới.

Nguồn đối chiếu: [CSV mẫu T9](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_selected_cases.csv); [Báo cáo chi tiết](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_fp_fn_analysis.md).

#### 6.6.4. Phân tích 10 mẫu – Isolation_Forest

Bảng 18e. 5 FP và 5 FN; khóa truy vết scenario/fold/epoch

| **Case ID** | **Kịch bản / fold<br>Epoch** | **Bằng chứng cửa sổ** | **GT→pred<br>Score** | **Diễn giải quyết định** |
| --- | --- | --- | --- | --- |
| IF-FP-01 | holdout\_episodes\_70\_30 / 0<br>1132076700 | 901 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>0.702563 | Score tương thích quyết định dương, GT=0. error or severe |
| IF-FP-02 | holdout\_80\_20 / 0<br>1133223900 | 87 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>0.702881 | Score tương thích quyết định dương, GT=0. error or severe |
| IF-FP-03 | holdout\_80\_20 / 0<br>1133877000 | 1033 log; FATAL 1016; FAILURE 0<br>GT lines: 0 | 0→1<br>0.708639 | Score tương thích quyết định dương, GT=0. fatal only |
| IF-FP-04 | holdout\_episodes\_70\_30 / 0<br>1133630100 | 7 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>0.660405 | Score tương thích quyết định dương, GT=0. other nonempty |
| IF-FP-05 | expanding\_cv / 3<br>1133631600 | 92 log; FATAL 0; FAILURE 0<br>GT lines: 0 | 0→1<br>0.659094 | Score tương thích quyết định dương, GT=0. warning without high severity |
| IF-FN-01 | holdout\_episodes\_70\_30 / 0<br>1131402900 | 41 log; FATAL 0; FAILURE 13<br>GT lines: 1 | 1→0<br>0.616511 | Score tương thích quyết định âm, GT=1. failure only |
| IF-FN-02 | holdout\_80\_20 / 0<br>1134022500 | 19 log; FATAL 17; FAILURE 1<br>GT lines: 17 | 1→0<br>0.642719 | Score tương thích quyết định âm, GT=1. fatal and failure |
| IF-FN-03 | expanding\_cv / 1<br>1128189600 | 175 log; FATAL 123; FAILURE 0<br>GT lines: 3 | 1→0<br>0.490193 | Score tương thích quyết định âm, GT=1. fatal only |
| IF-FN-04 | holdout\_episodes\_70\_30 / 0<br>1130052300 | 78 log; FATAL 25; FAILURE 0<br>GT lines: 1 | 1→0<br>0.463033 | Score tương thích quyết định âm, GT=1. fatal only |
| IF-FN-05 | holdout\_80\_20 / 0<br>1133726700 | 175 log; FATAL 175; FAILURE 0<br>GT lines: 175 | 1→0<br>0.511969 | Score tương thích quyết định âm, GT=1. fatal only |

Chỉ xác minh quyết định tương thích với khoảng ngưỡng từng fold. Không có model từng fold và exact threshold lịch sử; không xác định được feature/cây cụ thể là nguyên nhân nhân quả.

Nguồn đối chiếu: [CSV mẫu T9](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_selected_cases.csv); [Báo cáo chi tiết](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_fp_fn_analysis.md).

#### 6.6.5. Nhận định chuyên môn và tồn tại

Bảng 18f. Một FP và một FN điển hình mỗi detector

| **Detector** | **FP điển hình** | **FN điển hình** |
| --- | --- | --- |
| Rule_FATAL | RF-FP-03: 1.024 FATAL, GT=0; luật kích hoạt theo severity. | RF-FN-05: 265 FAILURE, không FATAL; 1 dòng GT bất thường, luật không kích hoạt. |
| Baseline_ZScore | ZS-FP-05: 5.120 log INFO; Z=4,143747 \>3 dù GT=0. | ZS-FN-02: 238 log, 236 dòng có nhãn bất thường; Z=2,262217 ≤3. |
| Isolation_Forest | IF-FP-02: 87 log, ERROR/SEVERE; score 0,702881, GT=0. | IF-FN-05: 175 FATAL, 175 GT; score 0,511969, dự đoán âm. Không suy nguyên nhân nhân quả từ score. |

Cửa sổ epoch 1131402900 (MONPOW, 41 log, 13 FAILURE, không FATAL, 1 dòng GT) cùng bị bỏ sót bởi cả ba detector: RF-FN-04, ZS-FN-01, IF-FN-01. Đây là ví dụ minh bạch về giới hạn của luật và các detector học từ log volume/feature; không phải lý do chỉnh ngưỡng sau freeze.

Đề xuất sau mốc đánh giá: nghiên cứu cải thiện tín hiệu FAILURE, ngưỡng phù hợp trên validation hoặc thêm đặc trưng, nhưng chỉ trong phiên bản thí nghiệm mới; không sửa kết quả T7–T9. PR \#136 đang mở, CI 4/4 PASS (run 52167132364).

Nguồn đối chiếu: [T9 PR \#136](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/136); [CI T9](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52167132364).

### Kiểm soát sau đánh giá

> git diff bgl-freeze-v1.0 -- src/ config/

Git diff source/config/scripts/tests so với tag rỗng. Sau mở Test, nếu phát hiện lỗi, lưu nguyên evidence, báo nhóm, chỉ thay đổi ở phiên bản đánh giá mới được phê duyệt; tuyệt đối không chỉnh threshold hoặc hyperparameter âm thầm.

## 7. Nghiệm thu, số liệu mốc đóng băng và báo cáo

Hồ sơ freeze K17 công bố EXIT_CODE 0, 921 item collected, 888 passed, 33 skipped, 3 warnings và thời gian 44,17 giây; kiểm toán PASS với BLOCKING_BUG=0, REGRESSION=0. Đây là kết quả ghi trong manifest, không phải lần chạy lại test khi biên soạn tài liệu này.[^6]

Bảng 19. Kết quả công bố tại mốc freeze

| **Chỉ số** | **Giá trị** | **Giải thích** |
| --- | --- | --- |
| **Tổng item collected** | 921 | Kết quả pytest sau mở rộng tham số. |
| **Passed** | 888 | Qua assertion trong lần chạy đã công bố. |
| **Skipped** | 33 | Integration cần môi trường chuyên biệt; không phải pass. |
| **Failures/errors** | 0 theo EXIT_CODE=0 và summary | Không suy ra kết quả của lần rerun chưa thực hiện. |
| **Warnings / thời gian** | 3 / 44,17 giây | Theo môi trường đã chạy; không phải SLA. |
| **Tỷ lệ pass/tổng collected** | 96,42% | 888/921; phần còn lại skipped. |
| **Tỷ lệ pass/item đã chạy** | 100% | 888/(921−33), chỉ áp dụng lượt chạy manifest. |

Bảng 20. Phân rã 33 skipped

| **Điều kiện** | **Số item** | **Cần chạy khi** |
| --- | --- | --- |
| **N310_TEST_PG_DSN** | 1 | PG cô lập và schema sẵn sàng. |
| **P7_COMPOSE_TEST** | 20 | Stack P7 + Loki/Grafana fixture. |
| **P12_COMPOSE_TEST** | 4 | Live provisioning P12. |
| **P6_OVERVIEW_TEST** | 8 | Stack P6 với fixture/biến môi trường. |
| **Tổng** | 33 | Theo K17; không gán PASS tự động. |

Không gộp 448 hàm khai báo với 921 item. Các test API được manifest ghi PASS toàn bộ; tình trạng chi tiết từng node ID vẫn phải lấy từ pytest/JUnit.

### 7.1. Kết quả kiểm thử tích hợp và CI sau T8–T9

Bảng 20a. Trạng thái CI theo commit của PR

| **Job** | **PR \#135** | **PR \#136** | **Phạm vi đã kiểm tra** |
| --- | --- | --- | --- |
| lint-and-config | PASS | PASS | Ruff, YAML/JSON Grafana, repo hygiene, Compose |
| unit-tests | PASS | PASS | Pytest suite trong CI; không suy số node cụ thể nếu thiếu log JUnit |
| integration-postgres-smoke | PASS | PASS | FastAPI + PostgreSQL smoke, Python/SQL alert_loki_bounds parity |
| docker-build-check | PASS | PASS | Docker build, unified stack và isolated API overlays; Grafana provisioning, Loki readiness/datasource |

Tại freeze: 888 PASS/921 collected, 33 skipped. Hai lượt CI của PR \#135 và \#136 đều 4/4 job PASS. Trong 33 ca skip của freeze, 5 ca đã được chạy riêng trong CI: 1 SQL parity (job integration-postgres-smoke) và 4 live P12 (job docker-build-check, P12_COMPOSE_TEST=1).

Bằng chứng log: cả hai job SQL parity có test_python_matches_sql_alert_loki_bounds PASSED \[100%\]. Suite test_grafana_provisioning.py trong CI báo 9 passed (5 static + 4 live P12); PR \#135: 0,16 s; PR \#136: 0,17 s. Không cộng lại 5 ca static đã thuộc suite freeze.

Còn 28 ca chưa có bằng chứng chạy riêng: 8 P6 (P6_OVERVIEW_TEST=1) và 20 P7 (P7_COMPOSE_TEST=1). Cần chạy trên stack/fixture cô lập, lưu pytest/JUnit và log; smoke health/dashboard không thay cho 28 ca này. Không đổi kết quả lịch sử 888 PASS/33 skipped tại freeze.

Nguồn đối chiếu: [run \#135: 52159847259](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52159847259); [run \#136: 52167132364](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52167132364). Log chi tiết: [\#135 SQL](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52159847259/job/161289992304); [\#135 P12](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52159847259/job/161289992287); [\#136 SQL](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52167132364/job/161313426236); [\#136 P12](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52167132364/job/161313425915); [workflow tại freeze](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/.github/workflows/ci.yml)

### 7.2. Tiêu chí Pass/Fail và cổng nghiệm thu

Bảng 21. Định nghĩa trạng thái

| **Trạng thái** | **Điều kiện ghi nhận** |
| --- | --- |
| **PASS** | Test đã thực thi; assertion/expected result đạt; không lỗi. |
| **FAIL** | Assertion fail hoặc exception không đúng dự kiến; log/traceback được lưu. |
| **SKIP / XFAIL** | pytest báo skip hoặc xfail đúng lý do; không quy đổi PASS. XPASS phải xem xét. |
| **BLOCKED** | Không thể chạy do thiếu hạ tầng, fixture, dataset/hash hoặc cấu hình chưa hợp lệ. |
| **NOT RUN** | Chưa có bằng chứng thực thi cho lần báo cáo đang lập. |

Bảng 22. Exit criteria – nghiệm thu theo SRS

| **Gate** | **Điều kiện** | **Artifact** |
| --- | --- | --- |
| **G-01** | Schema/feature/episode đúng; parser count và quarantine đối soát. | Unit report, dữ liệu audit. |
| **G-02** | Leakage và reset không vi phạm; không nhãn trong feature. | Splitter tests, fold audit. |
| **G-03** | 3 detector, 7 scenario; confusion/metrics/prediction hợp lệ. | T7 3 CSV. |
| **G-04** | Alert, severity, dedup, evidence và playbook đúng contract. | Unit tests và alert JSON. |
| **G-05** | Integration API/PG/Loki/Grafana trên môi trường cô lập. | Smoke + integration logs; nêu skip còn lại. |
| **G-06** | Tag/SHA/4 config hash/6 bundle artifact hợp lệ; diff rỗng. | Manifest + T8 evidence. |
| **G-07** | T9 FP/FN và giới hạn được ghi minh bạch. | T9 report, biên bản kết luận. |

Điều kiện đề xuất: không còn lỗi blocking/regression ở Core; với lỗi chưa đóng hoặc ca bị skip, Leader/GVHD/mentor xét ảnh hưởng và thống nhất phạm vi. Chưa thiết lập ngưỡng KPI F1/latency/throughput cho nghiệm thu sản xuất.

### 7.3. Trạng thái nghiệm thu thực tế tại ngày 29/12/2026

Bảng 22a. Đối chiếu exit criteria với kết quả có bằng chứng

| **Gate** | **Kết quả thực tế** | **Trạng thái** |
| --- | --- | --- |
| G-01 | Data Contract 15/15; 61.841 cửa sổ / 730 episode; T6 3 dạng lỗi và suite freeze đạt. | PASS kỹ thuật |
| G-02 | 13/13 fold sạch, gap đạt, không overlap; reset/fit kiểm tra tĩnh đúng nguồn. | PASS kỹ thuật; PASS_STATIC lifecycle |
| G-03 | 39 kết quả, 504.126 prediction, 195 metrics, 210 Mean/Std. PR \#133 đã merge. | PASS / đã merge |
| G-04 | 888 pytest item PASS theo freeze; 530/530 Alert & Evidence schema T8. | PASS trong phạm vi đã kiểm |
| G-05 | 2 CI runs đều 4/4 PASS; 33 skip tại freeze phải giữ nguyên trạng thái. | PASS smoke; chưa xác nhận mọi skip |
| G-06 | 4/4 config, 6/6 bundle; 3/3 parity binary. PR \#135 đang mở. | Technical PASS; chờ review |
| G-07 | 30 FP/FN, 500 feature, 30/30 case; 13/13 IF bounds. PR \#136 đang mở. | Technical PASS; chờ review |

Kết luận: T6–T9 có đầy đủ báo cáo và audit kỹ thuật theo phạm vi Core BGL; T7 đã được merge. T8 và T9 chưa được xác nhận merge tại ngày lập tài liệu. Không thay thế việc reviewer/Leader/GVHD ký biên bản, không xác nhận nghiệm thu production; không chạy lại bộ test trong lần cập nhật Word.

Sau giữa kỳ: tách Test Plan (kế hoạch) khỏi Báo cáo kiểm thử (kết quả) và Phụ lục (danh mục chi tiết); bổ sung Episode Recall theo giao thức episode được thống nhất, chưa có số kết quả ở bản này. 10 case IF giữ nguyên, chờ reviewer xác nhận. Đối chiếu: [SAD FR-06/P7](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/bgl-freeze-v1.0/docs/system_analysis_and_design.md)

## 8. Quản lý lỗi, trách nhiệm và bàn giao

Bảng 23. Phân công theo K16

| **Vai trò** | **Trách nhiệm** |
| --- | --- |
| **Anh Kiệt – Leader** | Duyệt K16, tag K17, review liêm chính, tổng hợp K18. |
| **Duy Khang – Tester** | Đánh giá độc lập T7–T8 trên freeze, lưu 3 CSV và artifact, phối hợp phân tích FP/FN. |
| **Huy – ML/Pipeline** | Phân tích tối đa 5 FP, 5 FN IF; không chỉnh Drain3/quantile. |
| **Phước – Rule/DB/UI** | Phân tích tối đa 5 FP, 5 FN Rule/Z-score; không chỉnh ngưỡng. |

### 8.1. Quy trình xử lý lỗi

Phát hiện → ghi ID bug, commit, TC, input, bước tái hiện, expected/actual, severity/priority và bằng chứng → phân công → xác minh lại trên phiên bản được phép → đóng hoặc ghi tồn đọng. Sau freeze, mọi thay đổi source/config phải được quyết định theo quy trình quản lý phiên bản, tuyệt đối không làm sai lệch Official Test.

Bảng 24. Biểu mẫu ghi kết quả thực thi

| **Run ID** | **TC/Node ID** | **Expected** | **Actual** | **Status / evidence** |
| --- | --- | --- | --- | --- |
| **\[Điền\]** | \[Điền\] | \[Điền\] | \[Điền\] | NOT RUN / \[link log\] |

### 8.2. Checklist bàn giao

- Bản kế hoạch và danh mục test; SRS v2.0 và mã nguồn tại tag freeze.

- Log pytest --collect-only, JUnit XML, CI, môi trường, hash/commit và danh sách skip/blocking.

- T6: nguồn test + kết quả freeze. T7: CSV raw/summary/prediction, report và Zero Data Leakage manifest. T8: benchmark, run summary, audit, alert JSON ngoài Git. T9: report, selection manifest, selected cases, log/decision evidence; log trích ngoài Git.

- Bàn giao bằng GitHub cho file nhỏ đã commit; artifact ngoài Git được gửi nguyên byte qua kênh nội bộ cho reviewer. Cần xác nhận người nhận và checksum, không giả định việc bàn giao hoàn tất nếu chưa có biên nhận.

### 8.3. Danh mục artifact và checksum

Bảng 24a. Artifact chính thức T7 và T8 (SHA-256 byte gốc đã công bố)

| **Artifact** | **SHA-256** | **Vị trí / trạng thái** |
| --- | --- | --- |
| evaluation_folds_raw.csv | b6dc9b009b20bbf32b1fa6efd6c909834ef28989ec87b6520417a824d7003355 | CRLF Windows; Git LF |
| evaluation_mean_std_summary.csv | 654a381fe2f704d9164e92a459f3ed6be560de1418ab0125083c5b65dbaf1b61 | CRLF Windows; Git LF |
| baseline_predictions.csv | 0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258 | Ngoài Git; 26.580.902 byte |
| bgl_test_locked.csv | a539074320e670b703bda379d3e79f2bb9e7e17d82c10d6d5be268518466296a | Ngoài Git; 108.436.396 byte |
| t8_bundle_run_summary.json | 43169a018d584b95c13ae07168808d2f820f272db41724b25a783daba8d7762c | PR \#135 |
| t8_independent_audit.json | 5962b9c3e357298e873c95864daf911bddc3536485850e5a61f71f97c5d636dc | PR \#135 |
| t8_bundle_alerts.json | a67a2edd072d11a23d4722f674269ecd1198f0b26d6513b2497f80324ebc3945 | Ngoài Git; 530 alerts |

Git LF của raw: 3074c045ecb869c7512262eabb9b3104f910fe6a0f90578554d42767cff890bb (5.972 byte); summary: dba03378c1ed9f718bc536be3078d4b89ae0a86ba9413f5e3eaed4d51ccc6ada (5.559 byte). So sánh checksum đúng loại byte; không mở rồi lưu artifact gốc bằng Excel.

### 8.3. Danh mục artifact và checksum (tiếp theo)

Bảng 24b. Artifact T9 và yêu cầu bàn giao

| **Artifact** | **SHA-256 máy đánh giá** | **Vị trí / trạng thái** |
| --- | --- | --- |
| t9_selected_cases.csv | a6c8549a720ddef48a60a29c616a9517af5c1b09ef1b2c2ba90d959f0ef32c9d | PR \#136 |
| t9_selection_manifest.json | ed7be2cc0ba1c2da7fca6bc7c89192e4e44552a24fb6d3a1b7f644e27f983be4 | PR \#136 |
| t9_log_evidence.json | f9bafdbb14ddc084e380ab651ba825dc80bd566694d85999da96a5d544581f76 | PR \#136 |
| t9_decision_evidence.json | 5665064519a9854dcc88c54841543afbbec854ec20042c1da9a935d80c50e590 | PR \#136 |
| t9_selected_window_logs.csv | 2489963d16ddd22097db78ee6784129b9ab7de57fe199a00f9ba945285295600 | Ngoài Git; 15.794 dòng |

Các hash JSON/CSV là byte gốc tại máy đánh giá; các file Git có thể chuẩn hóa CRLF → LF. Xem §7.1 T8 report và §9.1 T9 report để đối chiếu checksum staged blob. Không commit model bundle hoặc artifact dữ liệu nặng.

Bảng 24c. Theo dõi công việc và nghiệm thu

| **Công việc** | **Bằng chứng** | **Trạng thái ngày 29/12/2026** |
| --- | --- | --- |
| T6 | 13 hàm trong tests/test_synthetic_fault_injection.py; K17. | PASS ở mốc freeze |
| T7 / \#55 | PR \#133, f32180f; 3 CSV, report, manifest. | MERGED, PASS kỹ thuật |
| T8 / \#56 | PR \#135, 2907d41; CI \#52159847259; 3 file báo cáo. | Technical PASS; PR mở |
| T9 / \#58 | PR \#136, 6f9b133; CI \#52167132364; 5 file báo cáo. | Technical PASS; PR mở |
| Nghiệm thu cuối | Reviewer xác nhận artifact ngoài Git; Leader/GVHD ký biên bản. | Chờ xác nhận |

Nguồn đối chiếu: [T7 PR \#133](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/133); [T8 PR \#135](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/135); [T9 PR \#136](https://github.com/anhkiet7879/detect-anomaly-network-log/pull/136).

## Phụ lục A. Danh mục đầy đủ 448 hàm kiểm thử

Mỗi hàng là một hàm test được khai báo trong Python, giữ ID của bản v1.0; bổ sung bốn ID P6 còn thiếu. Tên hàm, số dòng và điều kiện kiểm chứng trích từ đúng mã nguồn tag. Bất biến 40 file và 448 ID duy nhất đã kiểm tra bằng phân tích AST. 109 hàm có decorator parametrize; bảng ghi fixture, tên tham số / một số bộ tham số và thao tác tiêu biểu, không mở rộng thành 921 node ID vì số item phải lấy từ pytest collect thực tế.

Mã nguồn chuẩn: [tests/ tại bgl-freeze-v1.0](https://github.com/anhkiet7879/detect-anomaly-network-log/tree/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests)

Quy ước Lx–Ly là số dòng nguồn. Điều kiện cột kỳ vọng là biểu thức assertion, pytest.raises hoặc kiểm tra helper được trích đúng ngữ nghĩa Python; toàn bộ source vẫn là oracle cuối cùng. Dấu … là phần dài được rút gọn; nếu có “+ n điều kiện khác”, xem toàn bộ hàm ở liên kết ngay trên bảng. Các mã FR/NFR ghi ở cấp file; mọi hàng ở trạng thái NOT RUN cho lần thực thi mới.

Bảng A.0. Chỉ mục phụ lục

| **Nhóm** | **Danh mục** | **Số hàm** |
| --- | --- | --- |
| [A.1](#a1-parser-template-đặc-trưng-và-chất-lượng-dữ-liệu) | Parser, template, đặc trưng và chất lượng dữ liệu | 27 |
| [A.2](#a2-chia-dữ-liệu-synthetic-faults-và-đánh-giá) | Chia dữ liệu, synthetic faults và đánh giá | 48 |
| [A.3](#a3-detector-baseline-và-evidence-mô-hình) | Detector, baseline và evidence mô hình | 100 |
| [A.4](#a4-bundle-pipeline-và-điều-phối-detector) | Bundle, pipeline và điều phối detector | 99 |
| [A.5](#a5-alert-engine-severity-dedup-và-playbook) | Alert Engine, severity, dedup và playbook | 62 |
| [A.6](#a6-postgresql-loki-và-hợp-đồng-truy-vấn) | PostgreSQL, Loki và hợp đồng truy vấn | 47 |
| [A.7](#a7-api-fastapi) | API FastAPI | 53 |
| [A.8](#a8-grafana-p6p8-và-nghiệm-thu-integration) | Grafana P6–P8 và nghiệm thu integration | 12 |
| **Tổng** | 40 file | 448 |


Để chạy một hàm: python -m pytest -v tests/\<tên file\>.py::\<tên hàm\>. Lấy tên item có \[param-id\] từ --collect-only khi cần xác minh một tham số cụ thể.

### A.1. Parser, template, đặc trưng và chất lượng dữ liệu

#### A.1.1 test_pre_k11_fixes.py

16 hàm. Sửa hồi quy parser/template/feature, schema và biên. Truy vết cấp file: FR-01.01–02.04; NFR-02.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_pre_k11_fixes.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **PRE\_K11\_FIXES-01**<br>test\_template\_features\_empty\_id\_not\_counted\_as\_rare<br>L53–65 | lines = pd.DataFrame({'win': \[w0, w0, w0, w0, w0\], 'template\_id': \[0, -1, 1, 2, 99\]}) (L55)<br>train\_counts = pd.Series({0: 2, 1: 3, 2: 50}) (L61)<br>out = template\_features(lines, pd.Index(\[w0\]), train\_counts, rare\_max=10) (L62) | int(out.loc\[w0, 'f\_n\_new\_tpl\_lines'\]) == 1 (L64)<br>int(out.loc\[w0, 'f\_n\_rare\_tpl\_lines'\]) == 1 (L65) |
| **PRE\_K11\_FIXES-02**<br>test\_template\_features\_empty\_id\_absent\_from\_train\_not\_rare<br>L68–79 | lines = pd.DataFrame({'win': \[w0, w0\], 'template\_id': \[0, 1\]}) (L70)<br>train\_counts = pd.Series({1: 50}) (L76)<br>out = template\_features(lines, pd.Index(\[w0\]), train\_counts, rare\_max=10) (L77) | int(out.loc\[w0, 'f\_n\_rare\_tpl\_lines'\]) == 0 (L79) |
| **PRE\_K11\_FIXES-03**<br>test\_alert\_factory\_loads\_versions\_outside\_repo\_cwd<br>L83–101 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.chdir(tmp\_path) (L84)<br>rec = factory.create\_alert(ts\_epoch=1117838400, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=2.0, threshold=1.0,… (L90)<br>ok, errs = validate\_evidence(rec.evidence) (L100) | {'rule\_version', 'zscore\_version', 'if\_version', 'drain3\_version'}.issubset(factory.detector\_versions.keys()) (L87)<br>rec.evidence\['detector\_detail'\].get('detector\_version') (L99)<br>ok (L101) |
| **PRE\_K11\_FIXES-04**<br>test\_alert\_factory\_nonexistent\_explicit\_config\_returns\_empty\_versions<br>L104–107 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.chdir(tmp\_path) (L105)<br>factory = AlertFactory(detection\_config\_path='no\_such\_dir/missing.yaml') (L106) | factory.detector\_versions == {} (L107) |
| **PRE\_K11\_FIXES-05**<br>test\_template\_extractor\_loads\_drain3\_ini\_outside\_repo\_cwd<br>L111–118 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.chdir(tmp\_path) (L112)<br>ext.fit(\['generating core.12', 'generating core.345'\]) (L117) | os.path.isfile(ext.config\_path) (L115)<br>len(ext.config.masking\_instructions) &gt; 0 (L116)<br>ext.n\_templates == 1 (L118) |
| **PRE\_K11\_FIXES-06**<br>test\_template\_extractor\_missing\_config\_raises<br>L121–124 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.chdir(tmp\_path) (L122)<br>LogTemplateExtractor('does\_not\_exist/drain3.ini') (L124) | pytest.raises(FileNotFoundError) (L123) |
| **PRE\_K11\_FIXES-07**<br>test\_parse\_bgl\_line\_normal\_and\_alert\_and\_malformed<br>L128–153 | rec\_normal = bgl\_parse\_v2.parse\_bgl\_line(NORMAL\_LINE, 0) (L129)<br>rec\_alert = bgl\_parse\_v2.parse\_bgl\_line(ALERT\_LINE, 1) (L141)<br>rec\_weird = bgl\_parse\_v2.parse\_bgl\_line(UNKNOWN\_SEV\_EMPTY\_MSG\_LINE, 2) (L148) | rec\_normal is not None (L130)<br>list(rec\_normal.keys()) == bgl\_parse\_v2.COLUMNS (L131)<br>rec\_normal\['line\_no'\] == 0 (L132)<br>rec\_normal\['source'\] == 'bgl' (L133)<br>rec\_normal\['ts\_epoch'\] == 1117838570 (L134)<br>rec\_normal\['ts\_utc'\] == '2005-06-03T22:42:50Z' (L135)<br>rec\_normal\['severity\_raw'\] == 'INFO' (L136)<br>rec\_normal\['severity\_norm'\] == 6 (L137)<br>+ 11 điều kiện khác trong thân hàm. |
| **PRE\_K11\_FIXES-08**<br>test\_iter\_parse\_bgl\_streaming\_max\_lines\_and\_quarantine<br>L156–185 | Đầu vào/fixture: tmp\_path.<br>log\_path.write\_text('\\n'.join(\[NORMAL\_LINE, MALFORMED\_LINE, ALERT\_LINE, NORMAL\_LINE\]) + '\\n', encoding='utf-8') (L158)<br>empty\_path.write\_text('', encoding='utf-8') (L179)<br>list(bgl\_parse\_v2.iter\_parse\_bgl(log\_path, start\_line=-1)) (L183) | \[r\['line\_no'\] for r in recs\_full\] == \[0, 2, 3\] (L165)<br>q\_full.read\_text(encoding='utf-8') == f'1\\t{MALFORMED\_LINE}\\n' (L166)<br>\[r\['line\_no'\] for r in recs\_two\] == \[0\] (L170)<br>q\_two.read\_text(encoding='utf-8') == f'1\\t{MALFORMED\_LINE}\\n' (L171)<br>\[r\['line\_no'\] for r in recs\_slice\] == \[2\] (L174)<br>+ 4 điều kiện khác trong thân hàm. |
| **PRE\_K11\_FIXES-09**<br>test\_iter\_parse\_bgl\_matches\_main\_cli\_csv\_and\_quarantine<br>L188–224 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>log\_path.write\_text('\\n'.join(\[NORMAL\_LINE, MALFORMED\_LINE, ALERT\_LINE, UNKNOWN\_SEV\_EMPTY\_MSG\_LINE\]) + '\\n', encoding='utf-8') (L190) | iter\_rows == cli\_rows (L223)<br>iter\_q.read\_text(encoding='utf-8') == cli\_q.read\_text(encoding='utf-8') (L224) |
| **PRE\_K11\_FIXES-10**<br>test\_iter\_parse\_bgl\_rejects\_same\_quarantine\_path\_preserving\_input<br>L242–254 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>log\_path.write\_text(original\_content, encoding='utf-8') (L245)<br>bgl\_parse\_v2.iter\_parse\_bgl(log\_path, quarantine\_path=log\_path) (L248)<br>monkeypatch.chdir(tmp\_path) (L250) | pytest.raises(ValueError, match='quarantine\_path') (L247)<br>pytest.raises(ValueError, match='quarantine\_path') (L251)<br>log\_path.read\_text(encoding='utf-8') == original\_content (L254) |
| **PRE\_K11\_FIXES-11**<br>test\_directory\_or\_empty\_config\_paths\_rejected\_safely<br>L257–267 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>LogTemplateExtractor(cfg) (L260)<br>monkeypatch.chdir(tmp\_path) (L262)<br>LogTemplateExtractor(cfg) (L265) | pytest.raises(FileNotFoundError) (L259)<br>pytest.raises(FileNotFoundError) (L264)<br>AlertFactory(detection\_config\_path='config').detector\_versions == {} (L267) |
| **PRE\_K11\_FIXES-12**<br>test\_count\_lines\_and\_cli\_streaming\_parity\_without\_trailing\_newline<br>L270–312 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>empty\_file.write\_bytes(b'') (L272)<br>log\_path.write\_text('\\n'.join(lines), encoding='utf-8') (L281)<br>monkeypatch.setattr(sys, 'argv', \['bgl\_parse\_v2.py', '--log', str(log\_path), '--out-dir', str(out\_dir), '--report-dir', str(rep\_dir)\]) (L286) | bgl\_parse\_v2.count\_lines(empty\_file) == 0 (L273)<br>bgl\_parse\_v2.count\_lines(log\_path) == len(lines) (L282)<br>iter\_rows == cli\_rows (L309)<br>iter\_q.read\_text(encoding='utf-8') == (out\_dir / 'bgl\_parsed\_quarantine.txt').read\_text(encoding='utf-8') (L310) |
| **PRE\_K11\_FIXES-13**<br>test\_invalid\_timestamp\_or\_date\_quarantined\_in\_streaming\_and\_cli<br>L315–358 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.setattr(bgl\_parse\_v2, 'iso\_utc', lambda ep: (\_ for \_ in ()).throw(OSError('overflow')) if ep &gt; 2000000000 else '2005-06-03T22:4… (L320)<br>monkeypatch.undo() (L322) | bgl\_parse\_v2.parse\_bgl\_line(INVALID\_MONTH\_TIME\_LINE, 0) is None (L316)<br>bgl\_parse\_v2.parse\_bgl\_line(INVALID\_DATE\_LINE, 1) is None (L317)<br>bgl\_parse\_v2.parse\_bgl\_line(OVERFLOW\_EPOCH\_LINE, 2) is None (L321)<br>\[r\['line\_no'\] for r in iter\_rows\] == \['0', '3'\] (L354)<br>iter\_rows == cli\_rows (L355)<br>+ 2 điều kiện khác trong thân hàm. |
| **PRE\_K11\_FIXES-14**<br>test\_iter\_parse\_bgl\_pins\_relative\_paths\_against\_cwd\_change<br>L361–387 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>dir\_a.mkdir() (L364)<br>dir\_b.mkdir() (L365)<br>src\_a.write\_text(content\_a, encoding='utf-8') (L371) | len(records) == 1 (L379)<br>records\[0\]\['ts\_epoch'\] == 1117838570 (L380)<br>src\_a.read\_text(encoding='utf-8') == content\_a (L381)<br>src\_b.read\_text(encoding='utf-8') == f'1\\t{MALFORMED\_LINE}\\n' (L382)<br>pytest.raises(ValueError, match='quarantine\_path') (L385)<br>src\_a.read\_text(encoding='utf-8') == content\_a (L387) |
| **PRE\_K11\_FIXES-15**<br>test\_relative\_directory\_matching\_repo\_config\_name\_not\_fallen\_back<br>L390–398 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>(fake\_cfg\_dir / 'drain3.ini').mkdir(parents=True) (L392)<br>(fake\_cfg\_dir / 'detection.yaml').mkdir(parents=True) (L393)<br>monkeypatch.chdir(tmp\_path) (L395) | pytest.raises(FileNotFoundError) (L396)<br>AlertFactory(detection\_config\_path='config/detection.yaml').detector\_versions == {} (L398) |
| **PRE\_K11\_FIXES-16**<br>test\_count\_lines\_and\_cli\_streaming\_parity\_with\_cr\_newlines<br>L401–438 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>log\_path.write\_bytes('\\r'.join(lines).encode('utf-8')) (L407)<br>monkeypatch.setattr(sys, 'argv', \['bgl\_parse\_v2.py', '--log', str(log\_path), '--out-dir', str(out\_dir), '--report-dir', str(rep\_dir)\]) (L412)<br>bgl\_parse\_v2.main() (L425) | bgl\_parse\_v2.count\_lines(log\_path) == 2 (L408)<br>iter\_rows == cli\_rows (L435)<br>iter\_q.read\_text(encoding='utf-8') == (out\_dir / 'bgl\_parsed\_quarantine.txt').read\_text(encoding='utf-8') (L436) |

#### A.1.2 test_template_extractor.py

5 hàm. Masking, fit/freeze, OOV, template ID. Truy vết cấp file: FR-02.03; NFR-02.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_template_extractor.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **TEMPLATE\_EXTRACTOR-01**<br>test\_same\_template\_after\_masking<br>L28–30 | Đầu vào/fixture: ext.<br>ids, new = ext.transform(\['generating core.1', 'generating core.2'\]) (L29) | ids\[0\] == ids\[1\] and new.sum() == 0 (L30) |
| **TEMPLATE\_EXTRACTOR-02**<br>test\_dictionary\_unchanged\_after\_transform<br>L33–36 | Đầu vào/fixture: ext.<br>before = ext.fingerprint() (L34)<br>ext.transform(TEST \* 100) (L35) | ext.fingerprint() == before (L36) |
| **TEMPLATE\_EXTRACTOR-03**<br>test\_unseen\_and\_empty<br>L39–42 | Đầu vào/fixture: ext.<br>ids, new = ext.transform(TEST) (L40) | ids\[1\] == NEW\_ID and new\[1\] == 1 (L41)<br>ids\[2\] == EMPTY\_ID and new\[2\] == 0 (L42) |
| **TEMPLATE\_EXTRACTOR-04**<br>test\_learn\_blocked\_after\_fit<br>L45–47 | Đầu vào/fixture: ext.<br>ext.learn('generating core.1') (L47) | pytest.raises(RuntimeError) (L46) |
| **TEMPLATE\_EXTRACTOR-05**<br>test\_reset\_gives\_fresh\_state<br>L50–55 | Đầu vào/fixture: ext.<br>n = ext.n\_templates (L51)<br>ext.fit(\['only one message'\]) (L52)<br>ext.fit(TRAIN) (L54) | ext.n\_templates == 1 (L53)<br>ext.n\_templates == n (L55) |

#### A.1.3 test_window_features.py

6 hàm. Cửa sổ, counts, labels và feature schema. Truy vết cấp file: FR-02.01–02.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_window_features.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **WINDOW\_FEATURES-01**<br>test\_counts\_and\_labels<br>L31–40 | Đầu vào/fixture: lines.<br>w = build\_set\_a(lines) (L32) | list(w.ts\_epoch) == \[T0, T0 + 300, T0 + 600\] (L33)<br>list(w.f\_n\_logs) == \[3, 0, 2\] (L34)<br>list(w.f\_n\_nodes) == \[2, 0, 1\] (L35)<br>list(w.f\_sev\_FATAL) == \[2, 0, 0\] (L36)<br>list(w.f\_sev\_other) == \[0, 0, 1\] (L37)<br>list(w.y) == \[1, 0, 0\] (L38)<br>list(w.gt\_alert\_types) == \['KERNDTLB', '', ''\] (L39)<br>+ 1 điều kiện khác trong thân hàm. |
| **WINDOW\_FEATURES-02**<br>test\_no\_fill\_empty<br>L43–44 | Đầu vào/fixture: lines.<br>list(build\_set\_a(lines, fill\_empty=False).ts\_epoch) (L44)<br>build\_set\_a(lines, fill\_empty=False) (L44) | list(build\_set\_a(lines, fill\_empty=False).ts\_epoch) == \[T0, T0 + 600\] (L44) |
| **WINDOW\_FEATURES-03**<br>test\_feature\_columns\_exclude\_labels<br>L47–49 | Đầu vào/fixture: lines.<br>feats = feature\_columns(build\_set\_a(lines), ('A',)) (L48) | feats and (not any((c.startswith('gt\_') or c in ('y', 'ts\_epoch', 'ts\_utc', 'source') for c in feats))) (L49) |
| **WINDOW\_FEATURES-04**<br>test\_save\_load\_roundtrip<br>L53–60 | Đầu vào/fixture: lines, tmp\_path, ext.<br>Tham số 'ext': 2 bộ; \['parquet', 'csv'\]<br>w = build\_set\_a(lines) (L54)<br>save\_windows(w, str(path)) (L56)<br>back = load\_windows(str(path)) (L57) | list(back.gt\_alert\_types) == \['KERNDTLB', '', ''\] (L58)<br>back.equals(w) (L60) |
| **WINDOW\_FEATURES-05**<br>test\_empty\_logs\_returns\_empty\_windows<br>L63–66 | empty\_df = pd.DataFrame(columns=\['ts\_epoch', 'node', 'component', 'severity\_raw', 'gt\_alert\_type', 'gt\_is\_alert'\]) (L64)<br>w\_empty = build\_set\_a(empty\_df) (L65) | len(w\_empty) == 0 (L66) |
| **WINDOW\_FEATURES-06**<br>test\_invalid\_timestamp\_raises<br>L69–79 | bad\_ts\_df = pd.DataFrame({'ts\_epoch': \['not\_an\_epoch'\], 'node': \['n1'\], 'component': \['KERNEL'\], 'severity\_raw': \['INFO'\], 'gt\_alert\_type':… (L70)<br>build\_set\_a(bad\_ts\_df) (L79) | pytest.raises((ValueError, TypeError)) (L78) |

### A.2. Chia dữ liệu, synthetic faults và đánh giá

#### A.2.1 test_splitter.py

7 hàm. Temporal holdout, episode split, gap, clean train, CV. Truy vết cấp file: FR-01.03; FR-03.04; NFR-02.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_splitter.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **SPLITTER-01**<br>test\_buffer\_gap\_must\_be\_at\_least\_60\_minutes<br>L23–31 | TimeSeriesDataSplitter(buffer\_gap\_mins=30) (L27)<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=60) (L29) | pytest.raises(ValueError) (L26)<br>splitter.buffer\_gap\_seconds == 3600 (L31) |
| **SPLITTER-02**<br>test\_clean\_train\_only\_removes\_anomalies<br>L34–53 | Đầu vào/fixture: sample\_df.<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=60, clean\_train\_only=True, timestamp\_col='win', anomaly\_col='y') (L37)<br>fold = next(splitter.split\_holdout\_by\_time(sample\_df, train\_ratio=0.5)) (L44) | not fold.train\_df.empty (L51)<br>(fold.train\_df\['y'\] == 0).all() (L52)<br>fold.clean\_train\_applied is True (L53) |
| **SPLITTER-03**<br>test\_train\_always\_before\_test<br>L56–80 | Đầu vào/fixture: sample\_df.<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=60, clean\_train\_only=False, timestamp\_col='win', anomaly\_col='y') (L59)<br>fold = next(splitter.split\_holdout\_by\_time(sample\_df, train\_ratio=0.5)) (L66)<br>actual\_gap = fold.test\_start\_ts - fold.train\_end\_ts (L78) | not fold.train\_df.empty (L73)<br>not fold.test\_df.empty (L74)<br>fold.train\_df\['win'\].max() &lt; fold.test\_df\['win'\].min() (L76)<br>actual\_gap &gt;= 3600 (L80) |
| **SPLITTER-04**<br>test\_episode\_is\_not\_split\_between\_train\_and\_test<br>L83–143 | episodes.append({'episode\_id': episode\_id, 'start\_ts': start\_ts, 'end\_ts': end\_ts}) (L95)<br>rows.append({'win': start\_ts + offset, 'y': 1, 'episode\_id': episode\_id}) (L102)<br>fold = next(splitter.split\_holdout\_by\_episodes(df, train\_ratio=0.5)) (L119) | train\_ids.isdisjoint(test\_ids) (L129)<br>in\_train == 3 and in\_test == 0 or (in\_train == 0 and in\_test == 3) (L140) |
| **SPLITTER-05**<br>test\_count\_complete\_episodes\_requires\_all\_timestamps<br>L232–255 | Đầu vào/fixture: sample\_data.<br>start = int(episode.iloc\[0\]\['start\_ts'\]) (L237)<br>incomplete\_df = df\[df\['ts\_epoch'\].isin(\[start, start + 300, start + 600\])\] (L240)<br>complete\_df = df\[df\['ts\_epoch'\].between(start, start + 1800)\] (L251) | count\_complete\_episodes(incomplete\_df, episode) == 0 (L248)<br>count\_complete\_episodes(complete\_df, episode) == 1 (L255) |
| **SPLITTER-06**<br>test\_expanding\_cv\_no\_data\_leakage\_and\_clean\_train<br>L258–294 | Đầu vào/fixture: sample\_data.<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=60, clean\_train\_only=True, episodes\_df=episodes\_df, timestamp\_col='ts\_epoch', anomaly\_col… (L262)<br>folds = list(splitter.split\_expanding\_cv(df, n\_splits=4, min\_train\_ratio=0.4)) (L270)<br>check\_no\_time\_leakage(fold) (L279) | len(folds) == 4 (L276)<br>(fold.train\_df\['y'\] == 0).all() (L282)<br>test\_episode\_count &gt;= 1 (L292) |
| **SPLITTER-07**<br>test\_rolling\_cv\_no\_data\_leakage\_and\_clean\_train<br>L297–333 | Đầu vào/fixture: sample\_data.<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=60, clean\_train\_only=True, episodes\_df=episodes\_df, timestamp\_col='ts\_epoch') (L301)<br>folds = list(splitter.split\_rolling\_cv(df, n\_splits=4, train\_window\_ratio=0.4, test\_window\_ratio=0.15)) (L308)<br>check\_no\_time\_leakage(fold) (L318) | len(folds) == 4 (L315)<br>(fold.train\_df\['y'\] == 0).all() (L321)<br>test\_episode\_count &gt;= 1 (L331) |

#### A.2.2 test_splitter_contract_fixes.py

9 hàm. Kiểu timestamp, căn biên, leakage và hợp đồng fold. Truy vết cấp file: NFR-02.01; FR-03.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_splitter_contract_fixes.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **SPLITTER\_CONTRACT\_FIXES-01**<br>test\_normalize\_timestamp\_series\_accepts\_python\_datetime\_objects<br>L12–26 | t0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc) (L13)<br>t1\_plus7 = datetime(2026, 1, 1, 7, 5, tzinfo=timezone(timedelta(hours=7))) (L14)<br>s\_aware = pd.Series(\[t0, t1\_plus7\], dtype=object) (L15) | epochs\_aware.tolist() == \[t0.timestamp(), t0.timestamp() + 300.0\] (L18)<br>epochs\_naive.tolist() == \[t0.timestamp(), t0.timestamp() + 300.0\] (L22)<br>epochs\_mixed.tolist() == \[t0.timestamp(), t0.timestamp() + 300.0\] (L26) |
| **SPLITTER\_CONTRACT\_FIXES-02**<br>test\_normalize\_timestamp\_series\_rejects\_invalid\_datetime\_inputs<br>L38–41 | Đầu vào/fixture: bad\_values.<br>Tham số 'bad\_values': 4 bộ; \[\[datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc), pd.NaT\], \[datetime(2026, 1, 1, 0, 0, tzinfo=time…<br>series = pd.Series(bad\_values, dtype=object) (L39)<br>normalize\_timestamp\_series(series) (L41) | pytest.raises(ValueError) (L40) |
| **SPLITTER\_CONTRACT\_FIXES-03**<br>test\_split\_holdout\_by\_episodes\_accepts\_datetime64\_episode\_bounds<br>L45–78 | Đầu vào/fixture: tz.<br>Tham số 'tz': 2 bộ; \[None, 'UTC'\]<br>df = pd.DataFrame({'win': \[base\_ts + i \* 300 for i in range(60)\], 'y': \[0\] \* 60}) (L47)<br>episodes\_df = pd.DataFrame({'episode\_id': \['ep1', 'ep2', 'ep3'\], 'start\_ts': pd.to\_datetime(ep\_starts, unit='s', utc=tz == 'UTC'), 'end\_ts'… (L56) | len(folds) == 1 (L74)<br>fold.test\_start\_ts - fold.train\_end\_ts &gt;= 3600 (L76)<br>fold.train\_end\_ts &gt;= ep\_ends\[0\] (L77)<br>fold.test\_start\_ts &lt;= ep\_starts\[1\] (L78) |
| **SPLITTER\_CONTRACT\_FIXES-04**<br>test\_apply\_clean\_train\_unions\_y\_and\_gt\_is\_alert\_when\_default\_y<br>L81–98 | train\_df = pd.DataFrame({'win': \[base\_ts, base\_ts + 300, base\_ts + 600, base\_ts + 900\], 'y': pd.Series(\[0, 1, 0, pd.NA\], dtype='Int64'), 'g… (L83)<br>splitter = TimeSeriesDataSplitter(clean\_train\_only=True, timestamp\_col='win', anomaly\_col='y', window\_duration\_sec=300.0) (L90) | cleaned\['win'\].tolist() == \[base\_ts\] (L98) |
| **SPLITTER\_CONTRACT\_FIXES-05**<br>test\_apply\_clean\_train\_respects\_custom\_anomaly\_col<br>L101–118 | train\_df = pd.DataFrame({'win': \[base\_ts, base\_ts + 300, base\_ts + 600\], 'custom\_label': \[0, 1, 0\], 'gt\_is\_alert': \[0, 0, 1\]}) (L103)<br>splitter = TimeSeriesDataSplitter(clean\_train\_only=True, timestamp\_col='win', anomaly\_col='custom\_label', window\_duration\_sec=300.0) (L110) | cleaned\['win'\].tolist() == \[base\_ts, base\_ts + 600\] (L118) |
| **SPLITTER\_CONTRACT\_FIXES-06**<br>test\_apply\_clean\_train\_handles\_nullable\_boolean\_with\_na<br>L121–137 | train\_df = pd.DataFrame({'win': \[base\_ts, base\_ts + 300, base\_ts + 600\], 'gt\_is\_alert': pd.Series(\[False, pd.NA, True\], dtype='boolean')}) (L123)<br>splitter = TimeSeriesDataSplitter(clean\_train\_only=True, timestamp\_col='win', anomaly\_col='y', window\_duration\_sec=300.0) (L129) | cleaned\['win'\].tolist() == \[base\_ts\] (L137) |
| **SPLITTER\_CONTRACT\_FIXES-07**<br>test\_buffer\_gap\_mins\_rejects\_invalid\_and\_below\_minimum<br>L160–162 | Đầu vào/fixture: bad\_gap.<br>Tham số 'bad\_gap': 15 bộ; \[59, 59.9, 0, -10, True, False, np.bool\_(True), None, '60', float('nan'), float('inf'), float('-inf…<br>TimeSeriesDataSplitter(buffer\_gap\_mins=bad\_gap) (L162) | pytest.raises(ValueError) (L161) |
| **SPLITTER\_CONTRACT\_FIXES-08**<br>test\_buffer\_gap\_mins\_accepts\_valid\_values<br>L174–176 | Đầu vào/fixture: valid\_gap, expected\_seconds.<br>Tham số 'valid\_gap, expected\_seconds': 4 bộ; \[(60, 3600.0), (60.5, 3630.0), (90, 5400.0), (np.int8(60), 3600.0)\]<br>splitter = TimeSeriesDataSplitter(buffer\_gap\_mins=valid\_gap) (L175) | splitter.buffer\_gap\_seconds == pytest.approx(expected\_seconds) (L176) |
| **SPLITTER\_CONTRACT\_FIXES-09**<br>test\_from\_yaml\_rejects\_buffer\_gap\_below\_60\_and\_null<br>L180–187 | Đầu vào/fixture: tmp\_path, raw\_value.<br>Tham số 'raw\_value': 3 bộ; \['30', 'null', 'true'\]<br>cfg\_path = tmp\_path / 'experiment.yaml' (L181)<br>cfg\_path.write\_text(f'leakage\_prevention:\\n buffer\_gap\_mins: {raw\_value}\\n', encoding='utf-8') (L182)<br>TimeSeriesDataSplitter.from\_yaml(str(cfg\_path)) (L187) | pytest.raises(ValueError) (L186) |

#### A.2.3 test_synthetic_fault_injection.py

13 hàm. Missing, duplicate, timestamp shift; dữ liệu giả lập tái lập. Truy vết cấp file: NFR-04.01; NFR-05.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_synthetic_fault_injection.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **SYNTHETIC\_FAULT\_INJECTION-01**<br>test\_generate\_synthetic\_logs\_has\_expected\_schema<br>L34–37 | Đầu vào/fixture: baseline.<br>list(baseline.columns) (L35)<br>len(baseline) (L36) | list(baseline.columns) == EXPECTED\_COLUMNS (L35)<br>len(baseline) == 120 (L36)<br>baseline\['line\_no'\].is\_unique (L37) |
| **SYNTHETIC\_FAULT\_INJECTION-02**<br>test\_generate\_synthetic\_logs\_is\_reproducible<br>L40–44 | first = generate\_synthetic\_logs(n\_rows=120, seed=42) (L41)<br>second = generate\_synthetic\_logs(n\_rows=120, seed=42) (L42) | pd.testing.assert\_frame\_equal(first, second) (L44) |
| **SYNTHETIC\_FAULT\_INJECTION-03**<br>test\_missing\_logs\_removes\_only\_selected\_time\_segment<br>L47–65 | Đầu vào/fixture: baseline.<br>start = int(baseline\['ts\_epoch'\].min()) + 600 (L48)<br>result = inject\_missing\_segment(baseline, start, end) (L51)<br>expected = baseline.loc\[~baseline\['ts\_epoch'\].between(start, end, inclusive='left')\].reset\_index(drop=True) (L59) | len(result) == len(baseline) - 10 (L53)<br>not result\['ts\_epoch'\].between(start, end, inclusive='left').any() (L54)<br>pd.testing.assert\_frame\_equal(result.reset\_index(drop=True), expected) (L63) |
| **SYNTHETIC\_FAULT\_INJECTION-04**<br>test\_duplicate\_logs\_add\_exact\_copies<br>L68–72 | Đầu vào/fixture: baseline.<br>result = inject\_duplicates(baseline, \[10, 11, 12\]) (L69) | len(result) == len(baseline) + 3 (L71)<br>result.duplicated(subset=EXPECTED\_COLUMNS).sum() == 3 (L72) |
| **SYNTHETIC\_FAULT\_INJECTION-05**<br>test\_timestamp\_shift\_changes\_only\_selected\_rows<br>L74–109 | Đầu vào/fixture: baseline.<br>result = inject\_timestamp\_shift(baseline, selected\_ids, 600) (L76)<br>original = baseline.set\_index('line\_no')\['ts\_epoch'\] (L78)<br>changed = result.set\_index('line\_no')\['ts\_epoch'\] (L79) | changed.loc\[line\_no\] - original.loc\[line\_no\] == 600 (L82)<br>shifted.loc\[line\_no, 'ts\_utc'\] == expected\_utc (L93)<br>shifted.loc\[line\_no, 'ts\_utc'\].endswith('Z') (L94)<br>pd.testing.assert\_series\_equal(changed.loc\[unchanged\_ids\], original.loc\[unchanged\_ids\]) (L101)<br>shifted.loc\[line\_no, 'ts\_utc'\] == original\_utc.loc\[line\_no\] (L109) |
| **SYNTHETIC\_FAULT\_INJECTION-06**<br>test\_all\_scenarios\_preserve\_required\_schema<br>L110–121 | Đầu vào/fixture: baseline.<br>scenarios = generate\_scenarios(baseline) (L111) | set(scenarios) == {'baseline', 'missing\_logs', 'duplicate\_logs', 'timestamp\_shift'} (L113)<br>list(data.columns) == EXPECTED\_COLUMNS (L121) |
| **SYNTHETIC\_FAULT\_INJECTION-07**<br>test\_missing\_logs\_changes\_five\_minute\_window\_counts<br>L124–140 | Đầu vào/fixture: baseline.<br>start = int(baseline\['ts\_epoch'\].min()) + 600 (L125)<br>missing = inject\_missing\_segment(baseline, start, end) (L128)<br>baseline\_windows = add\_window\_column(baseline) (L130) | baseline\_counts.sum() - missing\_counts.sum() == 10 (L136)<br>baseline\_counts.reindex(missing\_counts.index).sum() &gt;= missing\_counts.sum() (L137) |
| **SYNTHETIC\_FAULT\_INJECTION-08**<br>test\_invalid\_missing\_interval\_raises\_error<br>L143–145 | Đầu vào/fixture: baseline.<br>inject\_missing\_segment(baseline, 200, 100) (L145) | pytest.raises(ValueError) (L144) |
| **SYNTHETIC\_FAULT\_INJECTION-09**<br>test\_unknown\_duplicate\_line\_number\_raises\_error<br>L148–150 | Đầu vào/fixture: baseline.<br>inject\_duplicates(baseline, \[9999\]) (L150) | pytest.raises(ValueError) (L149) |
| **SYNTHETIC\_FAULT\_INJECTION-10**<br>test\_zero\_timestamp\_shift\_raises\_error<br>L153–155 | Đầu vào/fixture: baseline.<br>inject\_timestamp\_shift(baseline, \[30\], 0) (L155) | pytest.raises(ValueError) (L154) |
| **SYNTHETIC\_FAULT\_INJECTION-11**<br>test\_synthetic\_severity\_map\_matches\_parser<br>L158–169 | Dữ liệu và lời gọi trực tiếp trong thân hàm. | SEVERITY\_MAP == bgl\_parse\_v2.SEVERITY\_MAP (L162)<br>SEVERITY\_MAP is bgl\_parse\_v2.SEVERITY\_MAP (L163)<br>SEVERITY\_MAP\['FAILURE'\] == 1 (L164)<br>SEVERITY\_MAP\['SEVERE'\] == 2 (L165)<br>SEVERITY\_MAP\['FATAL'\] == 2 (L166)<br>SEVERITY\_MAP\['ERROR'\] == 3 (L167)<br>SEVERITY\_MAP\['WARNING'\] == 4 (L168)<br>SEVERITY\_MAP\['INFO'\] == 6 (L169) |
| **SYNTHETIC\_FAULT\_INJECTION-12**<br>test\_synthetic\_severity\_norm\_in\_baseline\_and\_scenarios<br>L185–188 | Đầu vào/fixture: baseline.<br>\_assert\_severity\_norm(baseline) (L186)<br>\_assert\_severity\_norm(data) (L188) | \_assert\_severity\_norm(baseline) (L186)<br>\_assert\_severity\_norm(data) (L188) |
| **SYNTHETIC\_FAULT\_INJECTION-13**<br>test\_standalone\_cli\_severity\_norm<br>L191–209 | Đầu vào/fixture: tmp\_path.<br>env.pop('PYTHONPATH', None) (L199)<br>result = subprocess.run(\[sys.executable, str(script\_path), '--output-dir', str(tmp\_path)\], cwd=tmp\_path, env=env, capture\_output=True, text… (L200)<br>\_assert\_severity\_norm(pd.read\_csv(tmp\_path / 'baseline.csv')) (L209) | result.returncode == 0 (L208) |

#### A.2.4 test_evaluation.py

10 hàm. Confusion counts, metrics, validate fold, Mean ± Std. Truy vết cấp file: FR-03.04; NFR-02.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_evaluation.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **EVALUATION-01**<br>test\_calculate\_metrics\_known\_answer<br>L20–48 | y\_true = \[1, 1, 1, 0, 0, 0, 0, 0, 0, 0\] (L35)<br>y\_pred = \[1, 1, 0, 1, 0, 0, 0, 0, 0, 0\] (L36)<br>result = calculate\_metrics(y\_true, y\_pred) (L38) | result\['TP'\] == 2 (L40)<br>result\['FP'\] == 1 (L41)<br>result\['FN'\] == 1 (L42)<br>result\['TN'\] == 6 (L43)<br>result\['Precision'\] == pytest.approx(0.6667, abs=0.0001) (L45)<br>result\['Recall'\] == pytest.approx(0.6667, abs=0.0001) (L46)<br>result\['F1'\] == pytest.approx(0.6667, abs=0.0001) (L47)<br>result\['MCC'\] == pytest.approx(0.5238, abs=0.0001) (L48) |
| **EVALUATION-02**<br>test\_calculate\_metrics\_no\_positive\_predictions<br>L55–75 | y\_true = \[0, 1, 0, 1\] (L62)<br>y\_pred = \[0, 0, 0, 0\] (L63)<br>result = calculate\_metrics(y\_true, y\_pred) (L65) | result\['TP'\] == 0 (L67)<br>result\['FP'\] == 0 (L68)<br>result\['FN'\] == 2 (L69)<br>result\['TN'\] == 2 (L70)<br>result\['Precision'\] == 0.0 (L72)<br>result\['Recall'\] == 0.0 (L73)<br>result\['F1'\] == 0.0 (L74)<br>result\['MCC'\] == 0.0 (L75) |
| **EVALUATION-03**<br>test\_evaluate\_predictions\_csv\_missing\_column<br>L82–96 | Đầu vào/fixture: tmp\_path.<br>df = pd.DataFrame({'y\_true': \[0, 1, 0, 1\]}) (L89)<br>df.to\_csv(csv\_path, index=False) (L93)<br>evaluate\_predictions\_csv(csv\_path) (L96) | pytest.raises(ValueError, match='CSV phai co cot') (L95) |
| **EVALUATION-04**<br>test\_summarize\_folds\_single\_fold\_std\_is\_na<br>L99–117 | Đầu vào/fixture: tmp\_path.<br>df = pd.DataFrame(\[{'scenario': 'holdout', 'fold': 0, 'detector': 'Rule\_FATAL', 'TP': 2, 'FP': 1, 'FN': 1, 'TN': 6}\]) (L102)<br>df.to\_csv(csv\_path, index=False) (L110)<br>result = summarize\_folds(csv\_path) (L112) | row\['folds'\] == 1 (L115)<br>pd.isna(row\['F1\_std'\]) (L116)<br>row\['F1 (Mean±Std)'\].endswith('± n/a') (L117) |
| **EVALUATION-05**<br>test\_summarize\_folds\_includes\_overall<br>L120–154 | Đầu vào/fixture: tmp\_path.<br>df = pd.DataFrame(\[{'scenario': 'holdout', 'fold': 0, 'detector': 'Rule\_FATAL', 'TP': 2, 'FP': 1, 'FN': 1, 'TN': 6}, {'scenario': 'cv', 'fo… (L123)<br>df.to\_csv(csv\_path, index=False) (L143)<br>result = summarize\_folds(csv\_path) (L145) | len(overall) == 1 (L149)<br>overall.iloc\[0\]\['folds'\] == 3 (L150)<br>overall.iloc\[0\]\['F1\_mean'\] == pytest.approx((2 / 3 + 0.5 + 0.75) / 3) (L151)<br>pd.notna(overall.iloc\[0\]\['F1\_std'\]) (L154) |
| **EVALUATION-06**<br>test\_summarize\_folds\_rejects\_empty\_fold<br>L159–184 | Đầu vào/fixture: tmp\_path.<br>df = pd.DataFrame(\[{'scenario': 'cv', 'fold': 2, 'detector': 'Rule\_FATAL', 'TP': 0, 'FP': 0, 'FN': 0, 'TN': 0}\]) (L162)<br>df.to\_csv(csv\_path, index=False) (L174)<br>summarize\_folds(csv\_path) (L177) | pytest.raises(ValueError) (L176)<br>'scenario=cv' in error\_message (L181)<br>'fold=2' in error\_message (L182)<br>'detector=Rule\_FATAL' in error\_message (L183)<br>'Fold rong' in error\_message (L184) |
| **EVALUATION-07**<br>test\_evaluate\_baseline\_predictions\_csv\_groups\_by\_scenario\_fold\_detector<br>L191–218 | Đầu vào/fixture: tmp\_path.<br>df = pd.DataFrame(\[{'scenario': 'holdout', 'fold': 0, 'detector': 'Rule\_FATAL', 'ts\_epoch': 1700000000, 'y\_true': 1, 'y\_pred': 1, 'score': … (L195)<br>df.to\_csv(input\_csv, index=False) (L202)<br>result = evaluate\_baseline\_predictions\_csv(input\_csv, output\_path=output\_csv) (L204) | len(result) == 2 (L206)<br>(first\['scenario'\], first\['fold'\], first\['detector'\], first\['n\_samples'\]) == ('holdout', 0, 'Rule\_FATAL', 3) (L208)<br>(first\['TP'\], first\['FP'\], first\['FN'\], first\['TN'\]) == (1, 1, 0, 1) (L209)<br>first\['Precision'\] == pytest.approx(0.5) (L210)<br>first\['Recall'\] == pytest.approx(1.0) (L211)<br>+ 3 điều kiện khác trong thân hàm. |
| **EVALUATION-08**<br>test\_evaluate\_baseline\_predictions\_csv\_rejects\_invalid\_inputs<br>L246–251 | Đầu vào/fixture: tmp\_path, rows, error\_pattern.<br>Tham số 'rows, error\_pattern': 5 bộ; \[(\[{'scenario': 'holdout', 'fold': 0, 'detector': 'Rule\_FATAL', 'ts\_epoch': 1700000000, 'y\_true': 1…<br>csv\_path = tmp\_path / 'invalid\_baseline.csv' (L247)<br>pd.DataFrame(rows).to\_csv(csv\_path, index=False) (L248) | pytest.raises(ValueError, match=error\_pattern) (L250) |
| **EVALUATION-09**<br>test\_save\_results\_dict\_writes\_csv\_and\_json\_by\_suffix<br>L254–267 | Đầu vào/fixture: tmp\_path.<br>save\_results(payload, csv\_path) (L258)<br>save\_results(payload, json\_path) (L265)<br>loaded\_json = json.loads(json\_path.read\_text(encoding='utf-8')) (L266) | len(loaded\_csv) == 1 (L260)<br>int(loaded\_csv.loc\[0, 'TP'\]) == 2 (L261)<br>loaded\_csv.loc\[0, 'F1'\] == pytest.approx(0.6667) (L262)<br>loaded\_json == payload (L267) |
| **EVALUATION-10**<br>test\_cli\_main\_baseline\_partial\_schema\_and\_single\_csv<br>L270–303 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>pd.DataFrame(\[{'scenario': 's1', 'fold': 0, 'detector': 'Rule\_FATAL', 'ts\_epoch': 1700000000, 'y\_true': 1, 'y\_pred': 1, 'score': 2.0}, {'sc… (L274)<br>monkeypatch.setattr(sys, 'argv', \['evaluation.py', '--input', str(baseline\_csv), '--output', str(baseline\_out)\]) (L279) | list(out\_df\['fold'\]) == \[0, 1\] (L282)<br>pytest.raises(ValueError, match='score') (L291)<br>len(single\_df) == 1 (L302)<br>single\_df.loc\[0, 'F1'\] == pytest.approx(1.0) (L303) |

#### A.2.5 test_baseline_validation.py

6 hàm. Predictions theo scenario/fold, kiểm tra dữ liệu và nhãn. Truy vết cấp file: FR-03.04; NFR-02.01–02.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_baseline_validation.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **BASELINE\_VALIDATION-01**<br>test\_baseline\_predictions\_match\_each\_scenario\_and\_fold<br>L40–75 | Đầu vào/fixture: evaluation.<br>raw, summary = evaluator.run\_all(df) (L42)<br>detector = detectors\[name\].fit(fold.train\_df) (L61)<br>expected\_pred, expected\_scores = detector.predict(fold.test\_df) (L62) | actual.columns.tolist() == PREDICTION\_COLUMNS (L45)<br>set(raw\['detector'\]) == {'Baseline\_ZScore', 'Rule\_FATAL', 'Isolation\_Forest'} (L46)<br>set(actual\['detector'\]) == BASELINE\_DETECTORS (L47)<br>len(actual) == baseline\_metrics\['test\_size'\].sum() (L49)<br>pd.testing.assert\_frame\_equal(pd.read\_csv(reports\_dir / 'evaluation\_folds\_raw.csv'), raw) (L50)<br>+ 9 điều kiện khác trong thân hàm. |
| **BASELINE\_VALIDATION-02**<br>test\_rerun\_replaces\_previous\_predictions<br>L78–89 | Đầu vào/fixture: evaluation.<br>evaluator.run\_all(df) (L81)<br>first = pd.read\_csv(prediction\_path) (L82)<br>raw, \_ = evaluator.run\_all(later) (L85) | len(second) == raw.loc\[raw\['detector'\].isin(BASELINE\_DETECTORS), 'test\_size'\].sum() (L88)<br>pd.testing.assert\_frame\_equal(second, first.assign(ts\_epoch=first\['ts\_epoch'\] + 1000000)) (L89) |
| **BASELINE\_VALIDATION-03**<br>test\_save\_predictions\_false\_skips\_export<br>L92–100 | Đầu vào/fixture: evaluation.<br>evaluator, df, reports\_dir = evaluation (L93)<br>evaluator.cfg\['output'\]\['save\_predictions'\] = False (L94)<br>evaluator.run\_all(df) (L96) | not (reports\_dir / 'baseline\_predictions.csv').exists() (L98)<br>(reports\_dir / 'evaluation\_folds\_raw.csv').is\_file() (L99)<br>(reports\_dir / 'evaluation\_mean\_std\_summary.csv').is\_file() (L100) |
| **BASELINE\_VALIDATION-04**<br>test\_prediction\_detector\_selection\_only\_filters\_export<br>L104–113 | Đầu vào/fixture: evaluation, selected.<br>Tham số 'selected': 3 bộ; \[\['Rule\_FATAL'\], \['Isolation\_Forest'\], \[\]\]<br>evaluator, df, reports\_dir = evaluation (L105)<br>raw, \_ = evaluator.run\_all(df) (L107)<br>actual = pd.read\_csv(reports\_dir / 'baseline\_predictions.csv') (L108) | actual.columns.tolist() == PREDICTION\_COLUMNS (L110)<br>set(actual\['detector'\]) == set(selected) (L111)<br>set(raw\['detector'\]) == BASELINE\_DETECTORS \| {'Isolation\_Forest'} (L112)<br>len(actual) == raw.loc\[raw\['detector'\].isin(selected), 'test\_size'\].sum() (L113) |
| **BASELINE\_VALIDATION-05**<br>test\_invalid\_prediction\_detector\_selection\_fails<br>L117–122 | Đầu vào/fixture: evaluation, selected.<br>Tham số 'selected': 2 bộ; \['Rule\_FATAL', \['Unknown'\]\]<br>evaluator, df, reports\_dir = evaluation (L118)<br>evaluator.cfg\['output'\]\['prediction\_detectors'\] = selected (L119)<br>evaluator.run\_all(df) (L121) | pytest.raises(ValueError, match='output\\\\.prediction\_detectors') (L120)<br>not (reports\_dir / 'baseline\_predictions.csv').exists() (L122) |
| **BASELINE\_VALIDATION-06**<br>test\_default\_detectors\_get\_fresh\_state\_and\_clean\_train\_per\_fold<br>L125–157 | Đầu vào/fixture: evaluation, monkeypatch.<br>detectors = create\_detectors() (L131)<br>train\_inputs.append(train) (L137)<br>folds = \[fold for name, config in evaluator.cfg\['scenarios'\].items() for fold in evaluator.splitter.split\_by\_scenario(df, name, config)\] (L146) | len(seen) == len(folds) (L151)<br>len({id(detector) for detector, \_ in seen}) == len(folds) (L152)<br>pd.testing.assert\_frame\_equal(train, fold.train\_df) (L155)<br>train\['y'\].eq(0).all() (L156)<br>fold.test\_df\['window\_start'\].min() - train\['window\_start'\].max() &gt;= 3600 (L157) |

#### A.2.6 test_h7_experiment_tune.py

3 hàm. Quy trình clean mask và validation H7. Truy vết cấp file: FR-03.03–03.04; NFR-02.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_h7_experiment_tune.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **H7\_EXPERIMENT\_TUNE-01**<br>test\_clean\_mask\_uses\_y\_and\_gt\_columns<br>L35–45 | df = pd.DataFrame({'y': \[0, 1, 0, 0, 0, np.nan\], 'gt\_alert\_lines': \[0, 0, 3, 0, 0, 0\], 'gt\_is\_alert': \[0, 0, 0, 1, 0, 0\]}) (L36) | h7.clean\_mask(df).tolist() == \[True, False, False, False, True, False\] (L43)<br>h7.clean\_mask(df\[\['y'\]\]).tolist() == \[True, False, True, True, True, False\] (L45) |
| **H7\_EXPERIMENT\_TUNE-02**<br>test\_tune\_subtrain\_excludes\_gt\_alert\_rows<br>L48–64 | Đầu vào/fixture: monkeypatch.<br>raw = \_windows(400) (L49)<br>seen.append(df.copy()) (L56)<br>monkeypatch.setattr(h7.IsolationForestModel, 'fit', spy) (L59) | seen (L61)<br>(df\['gt\_alert\_lines'\] == 0).all() and (df\['y'\] == 0).all() (L63)<br>rows and best\['tuned'\] (L64) |
| **H7\_EXPERIMENT\_TUNE-03**<br>test\_tune\_short\_fold\_returns\_defaults\_instead\_of\_crash<br>L67–73 | raw = \_windows(60) (L68)<br>raw.loc\[:40, \['f\_n\_logs', 'f\_sev\_FATAL', 'f\_sev\_INFO'\]\] = 0 (L69)<br>best, rows = h7.tune(raw, FEATS, gap\_sec=0.0, seed=0) (L71) | rows == \[\] and best\['tuned'\] is False (L72)<br>best\['n\_estimators'\] == 100 and best\['score\_quantile'\] == pytest.approx(0.99) (L73) |

### A.3. Detector, baseline và evidence mô hình

#### A.3.1 test_rule_fatal.py

14 hàm. Rule FATAL, threshold, dtype/biên, score. Truy vết cấp file: FR-03.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_rule_fatal.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **RULE\_FATAL-01**<br>test\_predict\_returns\_labels\_and\_float\_counts\_in\_row\_order<br>L13–27 | Đầu vào/fixture: dtype, monkeypatch.<br>Tham số 'dtype': 3 bộ; \['int8', 'int64', 'uint64'\]<br>counts = pd.Series(\[0, 1, 3\], index=\[8, 2, 5\], dtype=dtype) (L14)<br>monkeypatch.setattr(pd.Series, '\_\_iter\_\_', reject\_scalar\_iteration) (L20)<br>labels, scores = RuleFatalDetector().predict(windows) (L22) | pytest.fail('Standard integer counts should use the vectorized path') (L18)<br>np.testing.assert\_array\_equal(labels, \[0, 1, 1\]) (L24)<br>np.testing.assert\_array\_equal(scores, \[0.0, 1.0, 3.0\]) (L25)<br>np.issubdtype(labels.dtype, np.integer) (L26)<br>scores.dtype == np.dtype(float) (L27) |
| **RULE\_FATAL-02**<br>test\_predict\_accepts\_empty\_input\_with\_expected\_column<br>L30–35 | labels, scores = RuleFatalDetector().predict(pd.DataFrame(columns=\['f\_sev\_FATAL'\])) (L31) | labels.shape == scores.shape == (0,) (L33)<br>np.issubdtype(labels.dtype, np.integer) (L34)<br>scores.dtype == np.dtype(float) (L35) |
| **RULE\_FATAL-03**<br>test\_predict\_uses\_configured\_fatal\_column<br>L38–44 | windows = pd.DataFrame({'f\_sev\_FATAL': \[0, 9\], 'n\_fatal': \[2, 0\]}) (L39)<br>labels, scores = RuleFatalDetector(fatal\_col='n\_fatal').predict(windows) (L41) | np.testing.assert\_array\_equal(labels, \[1, 0\]) (L43)<br>np.testing.assert\_array\_equal(scores, \[2.0, 0.0\]) (L44) |
| **RULE\_FATAL-04**<br>test\_predict\_rejects\_missing\_column<br>L47–49 | RuleFatalDetector().predict(pd.DataFrame({'f\_sev\_SEVERE': \[2\]})) (L49) | pytest.raises(KeyError, match='f\_sev\_FATAL') (L48) |
| **RULE\_FATAL-05**<br>test\_predict\_rejects\_duplicate\_count\_columns<br>L52–56 | windows = pd.DataFrame(\[\[0, 1\]\], columns=\['f\_sev\_FATAL', 'f\_sev\_FATAL'\]) (L53)<br>RuleFatalDetector().predict(windows) (L56) | pytest.raises(ValueError, match='f\_sev\_FATAL') (L55) |
| **RULE\_FATAL-06**<br>test\_predict\_rejects\_invalid\_count<br>L63–67 | Đầu vào/fixture: invalid\_count.<br>Tham số 'invalid\_count': 9 bộ; \[np.nan, pd.NA, np.inf, -np.inf, -1, 0.5, 'invalid', 1 + 2j, pd.Timestamp('2020-01-01')\]<br>windows = pd.DataFrame({'f\_sev\_FATAL': \[invalid\_count\]}) (L64)<br>RuleFatalDetector().predict(windows) (L67) | pytest.raises(ValueError, match='f\_sev\_FATAL') (L66) |
| **RULE\_FATAL-07**<br>test\_predict\_validates\_original\_values\_in\_object\_column<br>L83–87 | Đầu vào/fixture: invalid\_count.<br>Tham số 'invalid\_count': 8 bộ; \[np.complex128(1 + 2j), complex(1, 0), Decimal('1.00000000000000001'), Decimal('NaN'), Decimal('Inf…<br>windows = pd.DataFrame({'f\_sev\_FATAL': pd.Series(\[0, invalid\_count\], dtype=object)}) (L84)<br>RuleFatalDetector().predict(windows) (L87) | pytest.raises(ValueError, match='finite non-negative integer counts') (L86) |
| **RULE\_FATAL-08**<br>test\_predict\_accepts\_exact\_integer\_values\_in\_object\_column<br>L90–98 | counts = pd.Series(\[0, Decimal('2.0'), 3, 4.0, np.int64(5), np.float32(6)\], dtype=object) (L91)<br>windows = pd.DataFrame({'f\_sev\_FATAL': counts}) (L92)<br>labels, scores = RuleFatalDetector().predict(windows) (L94) | np.testing.assert\_array\_equal(labels, \[0, 1, 1, 1, 1, 1\]) (L96)<br>np.testing.assert\_array\_equal(scores, \[0.0, 2.0, 3.0, 4.0, 5.0, 6.0\]) (L97)<br>scores.dtype == np.dtype(float) (L98) |
| **RULE\_FATAL-09**<br>test\_predict\_rejects\_counts\_not\_exactly\_representable\_as\_float<br>L102–106 | Đầu vào/fixture: count.<br>Tham số 'count': 2 bộ; \[2 \*\* 53 + 1, 10 \*\* 400\]<br>windows = pd.DataFrame({'f\_sev\_FATAL': pd.Series(\[count\], dtype=object)}) (L103)<br>RuleFatalDetector().predict(windows) (L106) | pytest.raises(ValueError, match='not exactly representable as float') (L105) |
| **RULE\_FATAL-10**<br>test\_predict\_accepts\_large\_count\_exactly\_representable\_as\_float<br>L109–116 | count = 2 \*\* 53 + 2 (L110)<br>windows = pd.DataFrame({'f\_sev\_FATAL': \[count\]}) (L111)<br>labels, scores = RuleFatalDetector().predict(windows) (L113) | labels.tolist() == \[1\] (L115)<br>int(scores\[0\]) == count (L116) |
| **RULE\_FATAL-11**<br>test\_predict\_checks\_large\_integer\_counts\_without\_rounding<br>L120–123 | Đầu vào/fixture: dtype.<br>Tham số 'dtype': 2 bộ; \['int64', 'uint64'\]<br>counts = pd.Series(\[2 \*\* 53, 2 \*\* 53 + 1\], dtype=dtype) (L121)<br>RuleFatalDetector().predict(pd.DataFrame({'f\_sev\_FATAL': counts})) (L123) | pytest.raises(ValueError, match='not exactly representable as float') (L122) |
| **RULE\_FATAL-12**<br>test\_predict\_rejects\_missing\_nullable\_integer\_count<br>L126–129 | counts = pd.Series(\[1, pd.NA\], dtype='Int64') (L127)<br>RuleFatalDetector().predict(pd.DataFrame({'f\_sev\_FATAL': counts})) (L129) | pytest.raises(ValueError, match='finite non-negative integer counts') (L128) |
| **RULE\_FATAL-13**<br>test\_fit\_is\_stateless\_and\_does\_not\_modify\_input<br>L132–149 | detector = RuleFatalDetector() (L133)<br>first\_labels, first\_scores = detector.predict(windows) (L140)<br>next\_labels, next\_scores = detector.predict(windows) (L142) | detector.fit(train) is detector (L139)<br>detector.fit(train.iloc\[0:0\]) is detector (L141)<br>np.testing.assert\_array\_equal(first\_labels, \[0, 1\]) (L144)<br>np.testing.assert\_array\_equal(next\_labels, first\_labels) (L145)<br>np.testing.assert\_array\_equal(next\_scores, first\_scores) (L146)<br>pd.testing.assert\_frame\_equal(train, original\_train) (L148)<br>+ 1 điều kiện khác trong thân hàm. |
| **RULE\_FATAL-14**<br>test\_window\_counts\_feed\_registered\_rule\_in\_scenario<br>L152–189 | Đầu vào/fixture: tmp\_path.<br>windows = build\_set\_a(logs, win\_sec=300, components=\[\]) (L164)<br>config\_file.write\_text(yaml.safe\_dump(config), encoding='utf-8') (L175)<br>results = runner.run\_scenario(windows, 'holdout\_rule\_fatal', {'strategy': 'holdout', 'train\_ratio': 0.5}, detectors={'Rule\_FATAL': detector… (L179) | test\_windows\['f\_sev\_FATAL'\].tolist() == \[2, 1, 0, 0\] (L166)<br>test\_windows.loc\[8700, 'f\_n\_logs'\] == 0 (L167)<br>len(results) == 1 (L186)<br>results.loc\[0, 'detector'\] == 'Rule\_FATAL' (L187)<br>results.loc\[0, 'test\_size'\] == 4 (L188)<br>results.loc\[0, \['TP', 'FP', 'FN', 'TN'\]\].tolist() == \[1, 1, 1, 1\] (L189) |

#### A.3.2 test_rule_template.py

19 hàm. Template mới/hiếm và biên ngưỡng. Truy vết cấp file: FR-03.01; FR-02.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_rule_template.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **RULE\_TEMPLATE-01**<br>test\_predict\_at\_boundaries<br>L28–39 | Đầu vào/fixture: detector\_class, feature, counts, expected.<br>Tham số ('detector\_class', 'feature', 'counts', 'expected'): 2 bộ; \[(RuleNewTemplateDetector, 'f\_n\_new\_tpl\_lines', \[0, 1, 2\], \[0, 1, 1\]), (RuleRareTemplateDetector, '…<br>windows = pd.DataFrame({feature: counts}, index=list(reversed(range(len(counts))))) (L29) | isinstance(detector, BaseDetector) (L31)<br>isinstance(predictions, np.ndarray) (L33)<br>np.issubdtype(predictions.dtype, np.integer) (L34)<br>isinstance(scores, np.ndarray) (L35)<br>scores.dtype == np.dtype('float64') (L36)<br>predictions.shape == scores.shape == (len(counts),) (L37)<br>np.testing.assert\_array\_equal(predictions, expected) (L38)<br>+ 1 điều kiện khác trong thân hàm. |
| **RULE\_TEMPLATE-02**<br>test\_both\_rules\_can\_trigger\_and\_create\_pb003\_alerts<br>L42–65 | windows = pd.DataFrame({'ts\_epoch': \[0, 300, 600, 900\], 'f\_n\_new\_tpl\_lines': \[0, 1, 0, 0\], 'f\_n\_rare\_tpl\_lines': \[9, 10, 50, 500\]}) (L43)<br>labels, scores = rule.predict(windows) (L53) | \[(a.ts\_epoch, a.alert\_type, a.playbook\_id, a.severity, a.score) for a in alerts\] == \[(300, 'NEW\_TEMPLATE', 'PB-003', 'LOW', 1.0), (300, 'RARE\_TEMPLATE\_BUR… (L60) |
| **RULE\_TEMPLATE-03**<br>test\_custom\_threshold<br>L68–72 | Đầu vào/fixture: detector.<br>rule = type(detector)(threshold=np.int64(3)) (L69)<br>predictions, scores = rule.predict(pd.DataFrame({rule.feature\_col: \[1, 2, 3, 4\]})) (L70) | np.testing.assert\_array\_equal(predictions, \[0, 0, 1, 1\]) (L71)<br>np.testing.assert\_array\_equal(scores, \[1.0, 2.0, 3.0, 4.0\]) (L72) |
| **RULE\_TEMPLATE-04**<br>test\_exact\_threshold\_comparison\_for\_large\_integer\_counts<br>L83–88 | Đầu vào/fixture: detector, threshold, counts.<br>Tham số ('threshold', 'counts'): 2 bộ; \[(2 \*\* 53 + 2, \[2 \*\* 53, 2 \*\* 53 + 2, 2 \*\* 53 + 4\]), (2 \*\* 63, \[2 \*\* 63 - 1024, 2 \*\* 63, 2 \*\* 63 + …<br>rule = type(detector)(threshold=threshold) (L84) | np.testing.assert\_array\_equal(predictions, \[0, 1, 1\]) (L87)<br>\[int(score) for score in scores\] == counts (L88) |
| **RULE\_TEMPLATE-05**<br>test\_rejects\_invalid\_threshold<br>L96–98 | Đầu vào/fixture: detector, threshold.<br>Tham số 'threshold': 16 bộ; \[0, -1, 1.5, 1.0, np.nan, np.inf, -np.inf, True, np.bool\_(True), '1', None, 1 + 0j, np.timedelta64(…<br>type(detector)(threshold=threshold) (L98) | pytest.raises(ValueError, match=detector.threshold\_key) (L97) |
| **RULE\_TEMPLATE-06**<br>test\_thresholds\_match\_detection\_yaml<br>L101–107 | new = RuleNewTemplateDetector.from\_yaml() (L102)<br>rare = RuleRareTemplateDetector.from\_yaml() (L103) | new.threshold == RuleNewTemplateDetector().threshold == 1 (L104)<br>rare.threshold == RuleRareTemplateDetector().threshold == 10 (L105)<br>yaml.safe\_load(config\_file)\['rule'\]\['rare\_template\_train\_max'\] == 10 (L107) |
| **RULE\_TEMPLATE-07**<br>test\_yaml\_override\_uses\_threshold\_validation<br>L110–119 | Đầu vào/fixture: detector, tmp\_path.<br>path.write\_text(f'rule:\\n {detector.threshold\_key}: 4\\n', encoding='utf-8') (L112)<br>predictions, \_ = rule.predict(pd.DataFrame({rule.feature\_col: \[3, 4\]})) (L114)<br>path.write\_text(f'rule:\\n {detector.threshold\_key}: true\\n', encoding='utf-8') (L117) | np.testing.assert\_array\_equal(predictions, \[0, 1\]) (L115)<br>pytest.raises(ValueError, match=detector.threshold\_key) (L118) |
| **RULE\_TEMPLATE-08**<br>test\_yaml\_requires\_rule\_mapping<br>L123–127 | Đầu vào/fixture: tmp\_path, content.<br>Tham số 'content': 5 bộ; \['', 'zscore: {}', 'rule: null', '- rule', 'rule: \[1\]'\]<br>path = tmp\_path / 'detection.yaml' (L124)<br>path.write\_text(content, encoding='utf-8') (L125)<br>RuleNewTemplateDetector.from\_yaml(path) (L127) | pytest.raises(ValueError, match="detection.yaml: expected a 'rule' mapping") (L126) |
| **RULE\_TEMPLATE-09**<br>test\_yaml\_requires\_the\_requested\_threshold<br>L130–134 | Đầu vào/fixture: detector, tmp\_path.<br>path = tmp\_path / 'detection.yaml' (L131)<br>path.write\_text('rule: {}', encoding='utf-8') (L132)<br>type(detector).from\_yaml(path) (L134) | pytest.raises(ValueError, match=f'missing rule\\\\.{detector.threshold\_key}') (L133) |
| **RULE\_TEMPLATE-10**<br>test\_yaml\_rejects\_malformed\_detection\_configs<br>L146–150 | Đầu vào/fixture: tmp\_path, content, message.<br>Tham số ('content', 'message'): 3 bộ; \[('rule: {}\\nrule: {new\_template\_min\_lines: 4}', "duplicate key 'rule'"), ('rule:\\n new\_template\_mi…<br>path = tmp\_path / 'detection.yaml' (L147)<br>path.write\_text(content, encoding='utf-8') (L148) | pytest.raises(yaml.YAMLError, match=message) (L149) |
| **RULE\_TEMPLATE-11**<br>test\_yaml\_accepts\_an\_explicit\_override\_of\_a\_merged\_threshold<br>L153–160 | Đầu vào/fixture: tmp\_path.<br>path = tmp\_path / 'detection.yaml' (L154)<br>path.write\_text('defaults: &amp;defaults {new\_template\_min\_lines: 1}\\nrule: {&lt;&lt;: \*defaults, new\_template\_min\_lines: 4}\\n', encoding='utf-8') (L155) | RuleNewTemplateDetector.from\_yaml(path).threshold == 4 (L160) |
| **RULE\_TEMPLATE-12**<br>test\_empty\_frame\_requires\_the\_feature\_column<br>L163–169 | Đầu vào/fixture: detector.<br>detector.predict(pd.DataFrame()) (L165)<br>predictions, scores = detector.predict(pd.DataFrame(columns=\[detector.feature\_col\])) (L166) | pytest.raises(KeyError, match=detector.feature\_col) (L164)<br>predictions.shape == scores.shape == (0,) (L167)<br>np.issubdtype(predictions.dtype, np.integer) (L168)<br>scores.dtype == np.dtype('float64') (L169) |
| **RULE\_TEMPLATE-13**<br>test\_rejects\_missing\_or\_duplicate\_feature<br>L172–176 | Đầu vào/fixture: detector.<br>detector.predict(pd.DataFrame({'f\_n\_logs': \[1\]})) (L174)<br>detector.predict(pd.DataFrame(\[\[1, 2\]\], columns=\[detector.feature\_col\] \* 2)) (L176) | pytest.raises(KeyError, match=detector.feature\_col) (L173)<br>pytest.raises(ValueError, match=detector.feature\_col) (L175) |
| **RULE\_TEMPLATE-14**<br>test\_rejects\_invalid\_feature\_values\_without\_coercion<br>L186–189 | Đầu vào/fixture: detector, count.<br>Tham số 'count': 19 bộ; \[-1, np.nan, pd.NA, np.inf, -np.inf, 1.5, True, np.bool\_(False), 1 + 0j, np.complex128(1 + 2j), '2'…<br>windows = pd.DataFrame({detector.feature\_col: pd.Series(\[0, count\], dtype=object)}) (L187)<br>detector.predict(windows) (L189) | pytest.raises(ValueError, match=detector.feature\_col) (L188) |
| **RULE\_TEMPLATE-15**<br>test\_rejects\_integer\_count\_that\_would\_round<br>L193–196 | Đầu vào/fixture: detector, dtype.<br>Tham số 'dtype': 4 bộ; \[object, 'int64', 'uint64', 'Int64'\]<br>windows = pd.DataFrame({detector.feature\_col: pd.Series(\[2 \*\* 53 + 1\], dtype=dtype)}) (L194)<br>detector.predict(windows) (L196) | pytest.raises(ValueError, match='not exactly representable') (L195) |
| **RULE\_TEMPLATE-16**<br>test\_rejects\_integer\_count\_that\_would\_overflow<br>L199–202 | Đầu vào/fixture: detector.<br>windows = pd.DataFrame({detector.feature\_col: pd.Series(\[10 \*\* 400\], dtype=object)}) (L200)<br>detector.predict(windows) (L202) | pytest.raises(ValueError, match='not exactly representable') (L201) |
| **RULE\_TEMPLATE-17**<br>test\_accepts\_exact\_counts\_in\_mixed\_numeric\_column<br>L205–210 | Đầu vào/fixture: detector.<br>counts = pd.Series(\[0.0, Decimal('2.0'), np.int64(7), np.float32(10), 2 \*\* 53 + 2\], dtype=object) (L206)<br>predictions, scores = detector.predict(pd.DataFrame({detector.feature\_col: counts})) (L207) | np.testing.assert\_array\_equal(scores, \[0.0, 2.0, 7.0, 10.0, float(2 \*\* 53 + 2)\]) (L208)<br>predictions\[0\] == 0 (L209)<br>predictions\[-1\] == 1 (L210) |
| **RULE\_TEMPLATE-18**<br>test\_fit\_and\_predictions\_ignore\_ground\_truth\_and\_are\_stateless<br>L213–237 | Đầu vào/fixture: detector.<br>windows = pd.DataFrame({detector.feature\_col: \[0, 10\], \*\*labels}) (L215)<br>predictions, scores = detector.predict(windows) (L221)<br>next\_predictions, next\_scores = detector.predict(test) (L231) | detector.fit(train) is detector (L220)<br>np.testing.assert\_array\_equal(predictions, \[0, 1\]) (L222)<br>np.testing.assert\_array\_equal(scores, \[0.0, 10.0\]) (L223)<br>detector.fit(pd.DataFrame()) is detector (L225)<br>np.testing.assert\_array\_equal(next\_predictions, predictions) (L232)<br>np.testing.assert\_array\_equal(next\_scores, scores) (L233)<br>+ 2 điều kiện khác trong thân hàm. |
| **RULE\_TEMPLATE-19**<br>test\_fold\_features\_use\_only\_train\_clusters\_and\_counts<br>L254–295 | Đầu vào/fixture: monkeypatch.<br>monkeypatch.setattr(extractor, 'transform', transform\_inference\_only) (L265)<br>train\_windows, test\_windows = build\_fold\_features(train, test, extractor, rare\_max=rare\_max) (L274) | extractor.inference\_only (L259)<br>extractor.fingerprint() == fingerprint (L262)<br>train\_windows\['f\_n\_new\_tpl\_lines'\].tolist() == \[0\] (L275)<br>test\_windows\['f\_n\_new\_tpl\_lines'\].tolist() == \[2\] (L276)<br>test\_windows\['f\_n\_rare\_tpl\_lines'\].tolist() == \[10\] (L277)<br>extractor.templates()\['train\_count'\].tolist() == \[10, 9\] (L278)<br>+ 7 điều kiện khác trong thân hàm. |

#### A.3.3 test_zscore_baseline.py

16 hàm. Robust median/MAD, log1p, fallback và validation. Truy vết cấp file: FR-03.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_zscore_baseline.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ZSCORE\_BASELINE-01**<br>test\_robust\_scores\_ignore\_zero\_training\_windows\_and\_clip\_below\_median<br>L13–26 | detector = ZScoreBaselineDetector() (L14)<br>train = pd.DataFrame({'f\_n\_logs': \[0, 0, 1, 3, 7\]}) (L15)<br>predictions, scores = detector.predict(test) (L22) | detector.fit(train) is detector (L18)<br>before == pytest.approx((math.log(4), math.log(2))) (L20)<br>np.testing.assert\_allclose(scores, np.array(\[0, 0, 0, 1, 5\]) / 1.4826) (L24)<br>np.testing.assert\_array\_equal(predictions, \[0, 0, 0, 0, 1\]) (L25)<br>(detector.median\_, detector.mad\_) == before (L26) |
| **ZSCORE\_BASELINE-02**<br>test\_threshold\_is\_strict\_and\_feature\_column\_is\_configurable<br>L29–37 | detector = ZScoreBaselineDetector(feature\_col='count', threshold=0.0) (L30)<br>detector.fit(pd.DataFrame({'count': \[3, 3\]})) (L31)<br>predictions, scores = detector.predict(pd.DataFrame({'count': \[3, 4\]})) (L33) | scores\[0\] == 0.0 (L35)<br>scores\[1\] &gt; 0.0 (L36)<br>np.testing.assert\_array\_equal(predictions, \[0, 1\]) (L37) |
| **ZSCORE\_BASELINE-03**<br>test\_rejects\_invalid\_feature\_values\_without\_changing\_state<br>L52–59 | Đầu vào/fixture: stage, invalid.<br>Tham số 'stage': 2 bộ; \['fit', 'predict'\]<br>Tham số 'invalid': 18 bộ; \[np.nan, np.inf, -np.inf, -1, Decimal('-1e-1000'), '-1e-1000', pd.NA, 'bad', True, 1 + 2j, pytest.p…<br>detector = ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L53) | pytest.raises(ValueError, match='f\_n\_logs') (L57)<br>(detector.median\_, detector.mad\_) == state (L59) |
| **ZSCORE\_BASELINE-04**<br>test\_rejects\_invalid\_decimal\_with\_trap\_disabled<br>L67–75 | Đầu vào/fixture: stage, invalid.<br>Tham số 'stage': 2 bộ; \['fit', 'predict'\]<br>Tham số 'invalid': 2 bộ; decimal\_snan; decimal\_exponent\_overflow<br>detector = ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L68)<br>frame = pd.DataFrame({'f\_n\_logs': \[invalid\]}) (L70) | pytest.raises(ValueError, match='f\_n\_logs') (L73)<br>(detector.median\_, detector.mad\_) == state (L75) |
| **ZSCORE\_BASELINE-05**<br>test\_rejects\_invalid\_feature\_dtypes<br>L82–84 | Đầu vào/fixture: values.<br>Tham số 'values': 5 bộ; \[pd.Series(\[True\]), pd.Series(\[1 + 2j\]), pd.Series(\[pd.Timestamp('2026-01-01')\]), pd.Series(\[pd.Tim…<br>ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': values})) (L84) | pytest.raises(ValueError, match='f\_n\_logs') (L83) |
| **ZSCORE\_BASELINE-06**<br>test\_rejects\_missing\_or\_duplicate\_columns<br>L88–95 | Đầu vào/fixture: stage.<br>Tham số 'stage': 2 bộ; \['fit', 'predict'\]<br>detector = ZScoreBaselineDetector(feature\_col='count').fit(pd.DataFrame({'count': \[1, 3, 7\]})) (L89)<br>getattr(detector, stage)(pd.DataFrame({'unrelated': \[1\]})) (L91)<br>getattr(detector, stage)(duplicate) (L95) | pytest.raises(KeyError, match='count') (L90)<br>pytest.raises(ValueError, match='duplicate') (L94) |
| **ZSCORE\_BASELINE-07**<br>test\_rejects\_invalid\_threshold<br>L99–101 | Đầu vào/fixture: threshold.<br>Tham số 'threshold': 9 bộ; \[-1, np.nan, np.inf, -np.inf, True, np.bool\_(False), None, '3', 1j\]<br>ZScoreBaselineDetector(threshold=threshold) (L101) | pytest.raises(ValueError, match='threshold') (L100) |
| **ZSCORE\_BASELINE-08**<br>test\_rejects\_invalid\_threshold\_assigned\_after\_fit<br>L104–108 | detector = ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L105)<br>detector.threshold = np.nan (L106)<br>detector.predict(pd.DataFrame({'f\_n\_logs': \[10\]})) (L108) | pytest.raises(ValueError, match='threshold') (L107) |
| **ZSCORE\_BASELINE-09**<br>test\_rejects\_finite\_decimal\_threshold\_that\_overflows\_float64<br>L111–126 | ZScoreBaselineDetector(threshold=threshold) (L117)<br>detector = ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L119)<br>detector.predict(pd.DataFrame({'f\_n\_logs': \[10\]})) (L125) | threshold.is\_finite() (L113)<br>float(threshold) == math.inf (L114)<br>pytest.raises(ValueError, match='threshold') (L116)<br>learned\_state != (0.0, 1.0) (L121)<br>pytest.raises(ValueError, match='threshold') (L124)<br>(detector.median\_, detector.mad\_) == learned\_state (L126) |
| **ZSCORE\_BASELINE-10**<br>test\_accepts\_decimal\_threshold\_with\_finite\_float64\_conversion<br>L133–139 | Đầu vào/fixture: threshold, expected\_labels.<br>Tham số ('threshold', 'expected\_labels'): 2 bộ; decimal\_3; float64\_max<br>detector = ZScoreBaselineDetector(threshold=threshold).fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L135)<br>labels, \_ = detector.predict(pd.DataFrame({'f\_n\_logs': \[3, 127\]})) (L137) | math.isfinite(float(threshold)) (L134)<br>np.testing.assert\_array\_equal(labels, expected\_labels) (L139) |
| **ZSCORE\_BASELINE-11**<br>test\_rejects\_invalid\_registered\_threshold<br>L142–150 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.setattr(runner, 'PROJECT\_ROOT', str(tmp\_path)) (L143)<br>config.write\_text('data: {}\\nleakage\_prevention:\\n buffer\_gap\_mins: 60\\n clean\_train\_only: true\\n', encoding='utf-8') (L145) | pytest.raises(ValueError, match='threshold') (L149) |
| **ZSCORE\_BASELINE-12**<br>test\_reset\_clears\_learned\_state\_and\_preserves\_configuration<br>L153–167 | detector.fit(pd.DataFrame({'count': \[1, 3, 7\]})) (L155)<br>expected\_labels, expected\_scores = fresh.predict(test) (L162)<br>labels, scores = detector.predict(test) (L163) | (detector.median\_, detector.mad\_) != (0.0, 1.0) (L156)<br>(detector.median\_, detector.mad\_) == (0.0, 1.0) (L158)<br>detector.feature\_col == 'count' and detector.threshold == 2.0 (L159)<br>np.testing.assert\_array\_equal(labels, expected\_labels) (L164)<br>np.testing.assert\_array\_equal(scores, expected\_scores) (L165)<br>+ 1 điều kiện khác trong thân hàm. |
| **ZSCORE\_BASELINE-13**<br>test\_restored\_state\_and\_valid\_numeric\_inputs\_preserve\_predictions<br>L170–184 | fitted = ZScoreBaselineDetector().fit(train) (L173)<br>labels, scores = fitted.predict(test) (L177)<br>restored\_labels, restored\_scores = restored.predict(test) (L178) | np.testing.assert\_array\_equal(restored\_labels, labels) (L179)<br>np.testing.assert\_array\_equal(restored\_scores, scores) (L180)<br>np.testing.assert\_allclose(scores, expected\_scores) (L182)<br>fitted.predict(test)\[0\]\[-1\] == 0 (L184) |
| **ZSCORE\_BASELINE-14**<br>test\_empty\_windows\_preserve\_existing\_behavior<br>L187–194 | detector = ZScoreBaselineDetector().fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L188)<br>empty = pd.DataFrame({'f\_n\_logs': pd.Series(\[\], dtype='Int64')}) (L189)<br>labels, scores = detector.predict(empty) (L192) | detector.fit(empty) is detector (L190)<br>(detector.median\_, detector.mad\_) == (0.0, 1.0) (L191)<br>labels.shape == scores.shape == (0,) (L193)<br>labels.dtype == np.dtype(int) and scores.dtype == np.dtype(float) (L194) |
| **ZSCORE\_BASELINE-15**<br>test\_degenerate\_training\_spread<br>L210–222 | Đầu vào/fixture: counts, expected\_center, expected\_spread, expected\_scale.<br>Tham số ('counts', 'expected\_center', 'expected\_spread', 'expected\_scale'): 4 bộ; std; constant; all-zero; tiny-std<br>detector.fit(pd.DataFrame({'f\_n\_logs': \[1, 3, 7\]})) (L212)<br>detector.fit(pd.DataFrame({'f\_n\_logs': counts})) (L213) | detector.median\_ == pytest.approx(expected\_center) (L217)<br>detector.mad\_ == pytest.approx(expected\_spread, rel=1e-06, abs=0) (L218)<br>np.testing.assert\_allclose(scores, \[0.0, (math.log1p(2000000) - expected\_center) / expected\_scale\]) (L219)<br>np.testing.assert\_array\_equal(predictions, \[0, int(scores\[1\] &gt; 3.0)\]) (L222) |
| **ZSCORE\_BASELINE-16**<br>test\_runner\_refits\_registered\_zscore\_on\_two\_clean\_rolling\_folds<br>L225–266 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.setattr(runner, 'PROJECT\_ROOT', str(tmp\_path)) (L226)<br>config.write\_text(yaml.safe\_dump({'data': {'timestamp\_column': 'ts\_epoch'}, 'leakage\_prevention': {'buffer\_gap\_mins': 60, 'clean\_train\_only… (L228) | list(results\[columns\].itertuples(index=False, name=None)) == \[('rolling\_cv', 0, name, 3, 6, 1, 2, 0, 0, 4, 1.0), ('rolling\_cv', 1, name, 3, 3, 1, 1, 0, 0,… (L262)<br>detector.median\_ == pytest.approx(math.log1p(100)) (L266) |

#### A.3.4 test_isolation_forest.py

24 hàm. Isolation Forest, quantile, score, artifact, thứ tự feature. Truy vết cấp file: FR-03.03–03.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_isolation_forest.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ISOLATION\_FOREST-01**<br>test\_window\_sec\_default\_and\_roundtrip<br>L42–48 | Đầu vào/fixture: tmp\_path.<br>model = IsolationForestModel(FEATS).fit(\_normal()) (L43)<br>model.save(tmp\_path) (L47) | model.window\_sec == 300 (L44)<br>model.get\_params()\['window\_sec'\] == 300 (L45)<br>model.manifest()\['window\_sec'\] == 300 (L46)<br>IsolationForestModel.load(tmp\_path).window\_sec == 300 (L48) |
| **ISOLATION\_FOREST-02**<br>test\_save\_rejects\_mutated\_window\_sec\_preserving\_artifacts<br>L51–59 | Đầu vào/fixture: tmp\_path.<br>model = IsolationForestModel(FEATS, n\_estimators=5).fit(\_normal()) (L52)<br>model.save(tmp\_path) (L53)<br>model.save(tmp\_path) (L57) | pytest.raises(ValueError, match='window\_sec') (L56)<br>{p.name: p.read\_bytes() for p in tmp\_path.iterdir()} == original (L58)<br>IsolationForestModel.load(tmp\_path).window\_sec == 300 (L59) |
| **ISOLATION\_FOREST-03**<br>test\_window\_sec\_from\_config\_and\_override<br>L62–67 | Đầu vào/fixture: tmp\_path.<br>config = tmp\_path / 'detection.yaml' (L63)<br>config.write\_text('alert\_engine:\\n window\_duration\_sec: 600\\n', encoding='utf-8') (L64) | IsolationForestModel.from\_config(FEATS, detection\_config=config).window\_sec == 600 (L65)<br>IsolationForestModel.from\_config(FEATS, detection\_config=config, window\_sec=900).window\_sec == 900 (L66)<br>IsolationForestModel.from\_config().window\_sec == 300 (L67) |
| **ISOLATION\_FOREST-04**<br>test\_rejects\_invalid\_window\_sec<br>L71–73 | Đầu vào/fixture: bad.<br>Tham số 'bad': 5 bộ; \[0, -300, True, 300.5, np.timedelta64(300, 's')\]<br>IsolationForestModel(FEATS, window\_sec=bad) (L73) | pytest.raises(ValueError, match='window\_sec') (L72) |
| **ISOLATION\_FOREST-05**<br>test\_rejects\_non\_mapping\_alert\_engine<br>L76–80 | Đầu vào/fixture: tmp\_path.<br>config = tmp\_path / 'detection.yaml' (L77)<br>config.write\_text('alert\_engine: \[\]\\n', encoding='utf-8') (L78)<br>IsolationForestModel.from\_config(FEATS, detection\_config=config) (L80) | pytest.raises(ValueError, match='alert\_engine') (L79) |
| **ISOLATION\_FOREST-06**<br>test\_load\_window\_sec\_manifest\_variants<br>L87–101 | Đầu vào/fixture: tmp\_path, top, param, expected.<br>Tham số 'top, param, expected': 4 bộ; \[(600, 300, None), (600, None, 600), (None, 600, 600), (None, None, 300)\]<br>IsolationForestModel(FEATS, n\_estimators=5).fit(\_normal()).save(tmp\_path) (L88)<br>manifest = json.loads(path.read\_text(encoding='utf-8')) (L90) | pytest.raises(ValueError, match='window\_sec') (L98)<br>IsolationForestModel.load(tmp\_path).window\_sec == expected (L101) |
| **ISOLATION\_FOREST-07**<br>test\_fit\_predict\_flags\_obvious\_outlier\_and\_few\_normals<br>L104–114 | m = IsolationForestModel(FEATS).fit(\_normal()) (L105)<br>test = pd.concat(\[\_normal(300, seed=1), pd.DataFrame(\[{'ts\_epoch': 1, 'f\_n\_logs': 90000, 'f\_sev\_FATAL': 5000, 'f\_sev\_INFO': 0, 'y': 1}\])\], … (L106)<br>y\_pred, scores = m.predict(test) (L110) | y\_pred\[-1\] == 1 (L111)<br>scores\[-1\] &gt;= m.threshold\_ (L113)<br>y\_pred\[:-1\].mean() &lt; 0.05 (L114) |
| **ISOLATION\_FOREST-08**<br>test\_empty\_windows\_ignored\_in\_fit\_and\_never\_flagged<br>L117–122 | train = pd.concat(\[\_normal(), \_empty(500)\], ignore\_index=True) (L118)<br>m = IsolationForestModel(FEATS).fit(train) (L119)<br>y\_pred, scores = m.predict(\_empty(20)) (L121) | m.n\_train\_ == 600 and m.n\_train\_skipped\_empty\_ == 500 (L120)<br>y\_pred.sum() == 0 and np.all(scores == 0.0) (L122) |
| **ISOLATION\_FOREST-09**<br>test\_skip\_empty\_false\_scores\_empty\_windows<br>L125–128 | m = IsolationForestModel(FEATS, skip\_empty=False).fit(\_normal()) (L126)<br>\_, scores = m.predict(\_empty(5)) (L127) | np.all(scores &gt; 0) (L128) |
| **ISOLATION\_FOREST-10**<br>test\_refit\_resets\_state<br>L131–146 | m = IsolationForestModel(FEATS) (L132)<br>m.fit(pd.concat(\[\_normal(seed=0), \_empty(30)\], ignore\_index=True)) (L133)<br>m.fit(second) (L140) | m.n\_train\_ == 600 and m.n\_train\_skipped\_empty\_ == 30 (L136)<br>m.n\_train\_ == 200 and m.n\_train\_skipped\_empty\_ == 0 (L142)<br>m.train\_stats\_\['f\_n\_logs'\]\[0\] == pytest.approx(np.log1p(second\['f\_n\_logs'\].to\_numpy(float)).mean()) (L143)<br>m.train\_stats\_\['f\_n\_logs'\]\[0\] != pytest.approx(mean1) (L144)<br>+ 2 điều kiện khác trong thân hàm. |
| **ISOLATION\_FOREST-11**<br>test\_deterministic\_with\_same\_seed<br>L149–153 | a = IsolationForestModel(FEATS, random\_state=7).fit(\_normal()) (L150)<br>b = IsolationForestModel(FEATS, random\_state=7).fit(\_normal()) (L151)<br>test = \_normal(100, seed=3) (L152) | np.testing.assert\_allclose(a.score(test), b.score(test)) (L153) |
| **ISOLATION\_FOREST-12**<br>test\_rejects\_label\_or\_bad\_feature\_lists<br>L159–161 | Đầu vào/fixture: bad.<br>Tham số 'bad': 7 bộ; \[\['y'\], \['gt\_is\_alert'\], \['ts\_epoch'\], \['ts\_hour'\], \['f\_n\_logs', 'ts\_utc\_offset'\], \['f\_n\_logs', 'f\_…<br>IsolationForestModel(bad) (L161) | pytest.raises(ValueError) (L160) |
| **ISOLATION\_FOREST-13**<br>test\_rejects\_nan\_and\_missing\_columns\_and\_tiny\_train<br>L164–173 | m.fit(df) (L169)<br>m.fit(\_normal().drop(columns=\['f\_sev\_INFO'\])) (L171)<br>m.fit(\_normal(10)) (L173) | pytest.raises(ValueError) (L168)<br>pytest.raises(KeyError) (L170)<br>pytest.raises(ValueError) (L172) |
| **ISOLATION\_FOREST-14**<br>test\_predict\_before\_fit\_raises\_and\_empty\_input\_ok<br>L176–182 | m.predict(\_normal(5)) (L179)<br>m.fit(\_normal()) (L180)<br>y\_pred, scores = m.predict(\_normal(0)) (L181) | pytest.raises(RuntimeError) (L178)<br>len(y\_pred) == 0 and len(scores) == 0 (L182) |
| **ISOLATION\_FOREST-15**<br>test\_train\_stats\_match\_log1p\_mean\_std<br>L185–190 | train = \_normal() (L186)<br>m = IsolationForestModel(FEATS).fit(train) (L187)<br>x = np.log1p(train\['f\_n\_logs'\].to\_numpy(float)) (L188) | mean == pytest.approx(x.mean()) and std == pytest.approx(x.std()) (L190) |
| **ISOLATION\_FOREST-16**<br>test\_save\_load\_roundtrip<br>L193–202 | Đầu vào/fixture: tmp\_path.<br>m = IsolationForestModel(FEATS, version='if\_test').fit(\_normal()) (L194)<br>paths = m.save(str(tmp\_path)) (L195)<br>m2 = IsolationForestModel.load(str(tmp\_path)) (L197) | os.path.exists(paths\['model'\]) and os.path.exists(paths\['manifest'\]) (L196)<br>np.testing.assert\_allclose(m.score(test), m2.score(test)) (L199)<br>m2.threshold\_ == m.threshold\_ and m2.features == FEATS (L200)<br>man\['if\_version'\] == 'if\_test' and man\['n\_train\_windows'\] == 600 (L202) |
| **ISOLATION\_FOREST-17**<br>test\_from\_config\_reads\_repo\_yaml<br>L205–208 | m = IsolationForestModel.from\_config() (L206) | m.features == load\_feature\_list() (L207)<br>len(m.features) == 20 and m.score\_quantile == pytest.approx(0.99) (L208) |
| **ISOLATION\_FOREST-18**<br>test\_invalid\_empty\_col\_raises\_not\_treated\_as\_empty<br>L213–223 | Đầu vào/fixture: bad\_value.<br>Tham số 'bad\_value': 4 bộ; \[np.nan, -np.inf, np.inf, 'abc'\]<br>m = IsolationForestModel(FEATS).fit(\_normal()) (L215)<br>m.predict(test) (L219)<br>IsolationForestModel(FEATS).fit(train) (L223) | pytest.raises(ValueError) (L218)<br>pytest.raises(ValueError) (L222) |
| **ISOLATION\_FOREST-19**<br>test\_nan\_in\_other\_feature\_on\_empty\_row\_raises<br>L226–235 | m = IsolationForestModel(FEATS).fit(\_normal()) (L227)<br>m.predict(test) (L231)<br>IsolationForestModel(FEATS).fit(train) (L235) | pytest.raises(ValueError) (L230)<br>pytest.raises(ValueError) (L234) |
| **ISOLATION\_FOREST-20**<br>test\_missing\_column\_raises\_even\_for\_empty\_or\_all\_empty\_input<br>L238–245 | m = IsolationForestModel(FEATS).fit(\_normal()) (L239)<br>m.predict(\_normal(0).drop(columns=\['f\_sev\_INFO'\])) (L241)<br>m.predict(\_empty(5).drop(columns=\['f\_sev\_FATAL'\])) (L243) | pytest.raises(KeyError) (L240)<br>pytest.raises(KeyError) (L242)<br>pytest.raises(KeyError) (L244) |
| **ISOLATION\_FOREST-21**<br>test\_save\_unfitted\_does\_not\_touch\_existing\_artifact<br>L248–258 | Đầu vào/fixture: tmp\_path.<br>m = IsolationForestModel(FEATS).fit(\_normal()) (L249)<br>paths = m.save(str(tmp\_path)) (L250)<br>IsolationForestModel(FEATS).save(str(tmp\_path)) (L253) | pytest.raises(RuntimeError) (L252)<br>before == after (L255)<br>sorted(os.listdir(tmp\_path)) == \['isolation\_forest.joblib', 'manifest.json'\] (L256)<br>np.testing.assert\_allclose(IsolationForestModel.load(str(tmp\_path)).score(\_normal(20, seed=4)), m.score(\_normal(20, seed=4))) (L257) |
| **ISOLATION\_FOREST-22**<br>test\_save\_unfitted\_into\_new\_dir\_creates\_nothing<br>L261–265 | Đầu vào/fixture: tmp\_path.<br>target = tmp\_path / 'models' / 'bgl' (L262)<br>IsolationForestModel(FEATS).save(str(target)) (L264) | pytest.raises(RuntimeError) (L263)<br>not target.exists() (L265) |
| **ISOLATION\_FOREST-23**<br>test\_identical\_windows\_not\_flagged\_strict\_tie\_policy<br>L269–275 | Đầu vào/fixture: q.<br>Tham số 'q': 3 bộ; \[0.5, 0.9, 0.99\]<br>const = pd.DataFrame({'ts\_epoch': 300 \* np.arange(200), 'f\_n\_logs': 100, 'f\_sev\_FATAL': 0, 'f\_sev\_INFO': 100, 'y': 0}) (L271)<br>m = IsolationForestModel(FEATS, score\_quantile=q).fit(const) (L272)<br>y\_pred, scores = m.predict(const.iloc\[:100\]) (L273) | np.all(scores == m.threshold\_) (L274)<br>y\_pred.sum() == 0 (L275) |
| **ISOLATION\_FOREST-24**<br>test\_score\_equal\_threshold\_is\_not\_flagged<br>L280–287 | m = IsolationForestModel(FEATS).fit(\_normal()) (L281)<br>test = \_normal(40, seed=6) (L282)<br>y\_pred, \_ = m.predict(test) (L285) | y\_pred\[0\] == 0 (L286)<br>np.array\_equal(y\_pred, (scores &gt; m.threshold\_).astype(int)) (L287) |

#### A.3.5 test_isolation_forest_detector.py

13 hàm. Wrapper detector, cửa sổ rỗng, fit/predict. Truy vết cấp file: FR-03.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_isolation_forest_detector.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ISOLATION\_FOREST\_DETECTOR-01**<br>test\_predict\_ignores\_empty\_windows\_when\_enabled<br>L37–60 | det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L38)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[0, 100, 0, 98, 5000\], 'f\_n\_nodes': \[0, 15, 0, 15, 200\], 'f\_sev\_INFO': \[0, 90, 0, 91, 4500\], 'f\_sev\_FAT… (L39)<br>y\_pred, scores = det.predict(test\_df) (L49) | y\_pred.tolist()\[0\] == 0 (L51)<br>y\_pred.tolist()\[1\] == 0 (L52)<br>y\_pred.tolist()\[2\] == 0 (L53)<br>y\_pred.tolist()\[3\] == 0 (L54)<br>scores\[0\] == 0.0 (L55)<br>scores\[2\] == 0.0 (L56)<br>scores\[1\] &gt; 0.0 (L57)<br>scores\[3\] &gt; 0.0 (L58)<br>y\_pred\[4\] == 1 (L59)<br>scores\[4\] &gt;= det.threshold\_ (L60) |
| **ISOLATION\_FOREST\_DETECTOR-02**<br>test\_predict\_all\_empty\_test\_windows\_returns\_zeros<br>L63–78 | det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L64)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[0, 0, 0\], 'f\_n\_nodes': \[0, 0, 0\], 'f\_sev\_INFO': \[0, 0, 0\], 'f\_sev\_FATAL': \[0, 0, 0\]}, index=\[101, 105,… (L65)<br>y\_pred, scores = det.predict(test\_df) (L75) | y\_pred.tolist() == \[0, 0, 0\] (L77)<br>scores.tolist() == \[0.0, 0.0, 0.0\] (L78) |
| **ISOLATION\_FOREST\_DETECTOR-03**<br>test\_predict\_all\_empty\_test\_windows\_validates\_missing\_features<br>L81–92 | det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L82)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[0, 0\], 'f\_n\_nodes': \[0, 0\], 'f\_sev\_INFO': \[0, 0\]}) (L83)<br>det.predict(test\_df) (L92) | pytest.raises(KeyError) (L91) |
| **ISOLATION\_FOREST\_DETECTOR-04**<br>test\_predict\_scores\_empty\_windows\_when\_ignore\_empty\_disabled<br>L95–109 | det = \_fit\_dense\_detector(ignore\_empty\_windows=False) (L96)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[0, 0\], 'f\_n\_nodes': \[0, 0\], 'f\_sev\_INFO': \[0, 0\], 'f\_sev\_FATAL': \[0, 0\]}) (L97)<br>y\_pred, scores = det.predict(test\_df) (L106) | np.all(scores &gt; 0.0) (L108)<br>y\_pred.tolist() == \[1, 1\] (L109) |
| **ISOLATION\_FOREST\_DETECTOR-05**<br>test\_predict\_empty\_dataframe\_returns\_empty\_arrays<br>L112–121 | det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L113)<br>empty\_df = pd.DataFrame(columns=FEATURES) (L114)<br>y\_pred, scores = det.predict(empty\_df) (L116) | y\_pred.shape == (0,) (L118)<br>scores.shape == (0,) (L119)<br>np.issubdtype(y\_pred.dtype, np.integer) (L120)<br>np.issubdtype(scores.dtype, np.floating) (L121) |
| **ISOLATION\_FOREST\_DETECTOR-06**<br>test\_predict\_negative\_log\_count\_treated\_as\_empty\_window<br>L124–141 | det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L125)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[-5, 0, 100\], 'f\_n\_nodes': \[0, 0, 15\], 'f\_sev\_INFO': \[0, 0, 90\], 'f\_sev\_FATAL': \[0, 0, 0\]}) (L126)<br>y\_pred, scores = det.predict(test\_df) (L135) | y\_pred\[0\] == 0 (L137)<br>y\_pred\[1\] == 0 (L138)<br>scores\[0\] == 0.0 (L139)<br>scores\[1\] == 0.0 (L140)<br>scores\[2\] &gt; 0.0 (L141) |
| **ISOLATION\_FOREST\_DETECTOR-07**<br>test\_predict\_rejects\_non\_finite\_log\_count\_even\_when\_ignored<br>L145–157 | Đầu vào/fixture: bad\_value.<br>Tham số 'bad\_value': 3 bộ; \[np.nan, np.inf, -np.inf\]<br>det = \_fit\_dense\_detector(ignore\_empty\_windows=True) (L146)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[bad\_value, 0.0\], 'f\_n\_nodes': \[15.0, 0.0\], 'f\_sev\_INFO': \[90.0, 0.0\], 'f\_sev\_FATAL': \[0.0, 0.0\]}) (L147)<br>det.predict(test\_df) (L157) | pytest.raises(ValueError, match='NaN\|Inf') (L156) |
| **ISOLATION\_FOREST\_DETECTOR-08**<br>test\_predict\_rejects\_non\_finite\_f\_n\_logs\_outside\_model\_features<br>L160–179 | det = IsolationForestDetector(features=\['f\_n\_nodes', 'f\_sev\_INFO'\], contamination=0.01, random\_state=42, n\_estimators=50, score\_quantile=0.… (L161)<br>test\_df = pd.DataFrame({'f\_n\_logs': \[np.nan, 0.0\], 'f\_n\_nodes': \[15.0, 0.0\], 'f\_sev\_INFO': \[90.0, 0.0\]}) (L170)<br>det.predict(test\_df) (L179) | pytest.raises(ValueError, match='f\_n\_logs') (L178) |
| **ISOLATION\_FOREST\_DETECTOR-09**<br>test\_fit\_rejects\_non\_finite\_values\_even\_with\_empty\_windows<br>L183–202 | Đầu vào/fixture: bad\_value.<br>Tham số 'bad\_value': 3 bộ; \[np.nan, np.inf, -np.inf\]<br>det = IsolationForestDetector(features=FEATURES, contamination=0.01, random\_state=42, n\_estimators=50, score\_quantile=0.99, ignore\_empty\_wi… (L184) | pytest.raises(ValueError, match='NaN\|Inf') (L201) |
| **ISOLATION\_FOREST\_DETECTOR-10**<br>test\_fit\_validates\_missing\_features\_before\_all\_empty\_short\_circuit<br>L205–219 | det = IsolationForestDetector(features=FEATURES, ignore\_empty\_windows=True) (L206)<br>train\_df = pd.DataFrame({'f\_n\_logs': \[0, 0\], 'f\_n\_nodes': \[0, 0\], 'f\_sev\_INFO': \[0, 0\]}) (L210)<br>det.fit(train\_df) (L219) | pytest.raises(KeyError) (L218) |
| **ISOLATION\_FOREST\_DETECTOR-11**<br>test\_predict\_all\_empty\_train\_validates\_missing\_features<br>L222–257 | det = IsolationForestDetector(features=FEATURES, ignore\_empty\_windows=True).fit(pd.DataFrame({'f\_n\_logs': \[0, 0, 0\], 'f\_n\_nodes': \[0, 0, 0\]… (L223)<br>det.predict(bad\_test) (L246)<br>det.predict(nan\_test) (L257) | det.\_all\_empty\_train is True (L236)<br>pytest.raises(KeyError) (L245)<br>pytest.raises(ValueError, match='NaN\|Inf') (L256) |
| **ISOLATION\_FOREST\_DETECTOR-12**<br>test\_predict\_uses\_strict\_gt\_at\_threshold\_for\_constant\_train<br>L261–290 | Đầu vào/fixture: ignore\_empty\_windows.<br>Tham số 'ignore\_empty\_windows': 2 bộ; \[True, False\]<br>train\_df = pd.DataFrame({'f\_n\_logs': \[100\] \* 60, 'f\_n\_nodes': \[15\] \* 60, 'f\_sev\_INFO': \[90\] \* 60, 'f\_sev\_FATAL': \[0\] \* 60}) (L262) | np.allclose(scores, det.threshold\_) (L289)<br>y\_pred.tolist() == \[0, 0\] (L290) |
| **ISOLATION\_FOREST\_DETECTOR-13**<br>test\_predict\_exact\_threshold\_tie\_is\_not\_flagged<br>L294–313 | Đầu vào/fixture: ignore\_empty\_windows.<br>Tham số 'ignore\_empty\_windows': 2 bộ; \[True, False\]<br>\_, scores = det.predict(window\_df) (L304)<br>y\_tie, scores\_tie = det.predict(window\_df) (L307)<br>y\_above, \_ = det.predict(window\_df) (L312) | scores\_tie\[0\] == det.threshold\_ (L308)<br>y\_tie\[0\] == 0 (L309)<br>y\_above\[0\] == 1 (L313) |

#### A.3.6 test_if_evidence.py

14 hàm. Top features, constant break và thống kê train. Truy vết cấp file: FR-04.02; FR-03.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_if_evidence.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **IF\_EVIDENCE-01**<br>test\_train\_stats\_match\_k8\_definition<br>L59–65 | tr = \_train() (L61)<br>m = IsolationForestModel(FEATS).fit(tr) (L62)<br>k8 = compute\_train\_feature\_stats(tr\[tr\['f\_n\_logs'\] &gt; 0\], FEATS, use\_log1p=True) (L63) | m.train\_stats\_\[c\] == pytest.approx(k8\[c\], abs=1e-09) (L65) |
| **IF\_EVIDENCE-02**<br>test\_explain\_row\_ranks\_largest\_deviation\_first<br>L68–82 | m = \_fit() (L69)<br>row = \_test\_df().iloc\[2\].to\_dict() (L70)<br>d = m.explain\_row(row) (L71) | set(names\[:2\]) == {'f\_sev\_INFO', 'f\_n\_logs'} (L73)<br>zs == sorted(zs, reverse=True) (L75)<br>len(d\['top\_features'\]) &lt;= 3 (L76)<br>d\['method'\] == 'isolation\_forest' (L77)<br>d\['detector\_version'\] == m.version (L78)<br>d\['score\_quantile'\] == m.score\_quantile (L79)<br>set(f) &gt;= {'name', 'value', 'train\_mean', 'train\_std', 'z'} (L81)<br>+ 1 điều kiện khác trong thân hàm. |
| **IF\_EVIDENCE-03**<br>test\_explain\_row\_constant\_feature\_goes\_to\_constant\_break<br>L85–92 | m = \_fit() (L87)<br>d = m.explain\_row(\_test\_df().iloc\[3\].to\_dict()) (L88)<br>cb = d\['constant\_break\_features'\] (L89) | \[f\['name'\] for f in cb\] == \['f\_sev\_FATAL'\] (L90)<br>cb\[0\]\['is\_constant\_break'\] is True and cb\[0\]\['z'\] == 0 (L91)<br>'f\_sev\_FATAL' not in \[f\['name'\] for f in d\['top\_features'\]\] (L92) |
| **IF\_EVIDENCE-04**<br>test\_explain\_row\_ignores\_label\_columns<br>L95–99 | m = \_fit() (L96)<br>d = m.explain\_row(\_test\_df().iloc\[2\].to\_dict()) (L97)<br>all\_names = \[f\['name'\] for f in d\['top\_features'\] + d\['constant\_break\_features'\]\] (L98) | all((n in FEATS for n in all\_names)) (L99) |
| **IF\_EVIDENCE-05**<br>test\_explain\_only\_flagged\_rows<br>L102–110 | m = \_fit() (L103)<br>df = \_test\_df() (L104)<br>y\_pred, \_ = m.predict(df) (L105) | len(out) == len(df) (L107)<br>(out\[pos\] is None) == (y\_pred\[pos\] == 0) (L109)<br>y\_pred\[1\] == 0 and out\[1\] is None (L110) |
| **IF\_EVIDENCE-06**<br>test\_explain\_length\_mismatch\_raises<br>L113–116 | m = \_fit() (L114)<br>m.explain(\_test\_df(), \[1, 0\]) (L116) | pytest.raises(ValueError) (L115) |
| **IF\_EVIDENCE-07**<br>test\_explain\_requires\_fit<br>L119–122 | m = IsolationForestModel(FEATS) (L120)<br>m.explain\_row({'f\_n\_logs': 1}) (L122) | pytest.raises(RuntimeError) (L121) |
| **IF\_EVIDENCE-08**<br>test\_to\_alerts\_evidence\_is\_valid<br>L125–144 | m = \_fit() (L126)<br>y\_pred, \_ = m.predict(df) (L129)<br>ok, errs = validate\_evidence(rec\['evidence'\]) (L136) | len(alerts) == int(y\_pred.sum()) &gt;= 1 (L130)<br>rec\['detector'\] == 'Isolation\_Forest' (L133)<br>rec\['alert\_type'\] == 'IF\_MULTIVARIATE' (L134)<br>rec\['threshold'\] == pytest.approx(m.threshold\_) (L135)<br>ok (L137)<br>det\['method'\] == 'isolation\_forest' (L139)<br>det\['detector\_version'\] == m.version (L140)<br>+ 3 điều kiện khác trong thân hàm. |
| **IF\_EVIDENCE-09**<br>test\_explain\_same\_after\_save\_load<br>L147–152 | Đầu vào/fixture: tmp\_path.<br>m = \_fit() (L148)<br>m.save(str(tmp\_path)) (L149)<br>m2 = IsolationForestModel.load(str(tmp\_path)) (L150) | m2.explain\_row(row) == m.explain\_row(row) (L152) |
| **IF\_EVIDENCE-10**<br>test\_explain\_unfitted\_raises\_even\_with\_all\_zero\_pred<br>L156–159 | m = IsolationForestModel(FEATS) (L157)<br>m.explain(\_test\_df(), \[0, 0, 0, 0\]) (L159) | pytest.raises(RuntimeError) (L158) |
| **IF\_EVIDENCE-11**<br>test\_explain\_missing\_feature\_column\_raises\_even\_with\_all\_zero\_pred<br>L162–166 | m = \_fit() (L163)<br>df = \_test\_df().drop(columns=\['f\_sev\_INFO'\]) (L164)<br>m.explain(df, \[0, 0, 0, 0\]) (L166) | pytest.raises(KeyError) (L165) |
| **IF\_EVIDENCE-12**<br>test\_explain\_rejects\_2d\_pred<br>L169–172 | m = \_fit() (L170)<br>m.explain(\_test\_df(), \[\[0, 0\], \[0, 1\]\]) (L172) | pytest.raises(ValueError) (L171) |
| **IF\_EVIDENCE-13**<br>test\_explain\_non\_default\_index\_maps\_by\_position<br>L175–182 | m = \_fit() (L176)<br>df = \_test\_df() (L177)<br>y\_pred, \_ = m.predict(df) (L179) | out == ref (L182) |
| **IF\_EVIDENCE-14**<br>test\_explain\_row\_rejects\_top\_k\_below\_one<br>L186–189 | Đầu vào/fixture: bad\_top\_k.<br>Tham số 'bad\_top\_k': 2 bộ; \[0, -1\]<br>m = \_fit() (L187)<br>m.explain\_row(\_test\_df().iloc\[2\].to\_dict(), top\_k=bad\_top\_k) (L189) | pytest.raises(ValueError) (L188) |

### A.4. Bundle, pipeline và điều phối detector

#### A.4.1 test_model_bundle.py

24 hàm. Lưu/nạp bundle, metadata, trạng thái Drain3, validation. Truy vết cấp file: FR-03.04; FR-05.01; NFR-02.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_model_bundle.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **MODEL\_BUNDLE-01**<br>test\_bundle\_and\_if\_window\_sec\_roundtrip<br>L51–62 | Đầu vào/fixture: tmp\_path, window\_sec.<br>Tham số 'window\_sec': 2 bộ; \[300, 600\]<br>saved = bundle.save(target) (L57)<br>manifest = json.loads(Path(saved\['bundle\_manifest'\]).read\_text(encoding='utf-8')) (L58)<br>if\_manifest = json.loads(Path(saved\['manifest'\]).read\_text(encoding='utf-8')) (L59) | manifest\['window\_sec'\] == if\_manifest\['window\_sec'\] == if\_manifest\['params'\]\['window\_sec'\] == window\_sec (L60)<br>loaded.window\_sec == loaded.if\_model.window\_sec == window\_sec (L62) |
| **MODEL\_BUNDLE-02**<br>test\_bundle\_load\_rejects\_window\_sec\_mismatch<br>L65–73 | Đầu vào/fixture: tmp\_path.<br>path = Path(bundle.save(target)\['bundle\_manifest'\]) (L68)<br>manifest = json.loads(path.read\_text(encoding='utf-8')) (L69)<br>path.write\_text(json.dumps(manifest), encoding='utf-8') (L71) | pytest.raises(ValueError, match='window\_sec') (L72) |
| **MODEL\_BUNDLE-03**<br>test\_legacy\_if\_inherits\_custom\_bundle\_window\_sec<br>L76–85 | Đầu vào/fixture: tmp\_path.<br>path = Path(bundle.save(target)\['manifest'\]) (L79)<br>manifest = json.loads(path.read\_text(encoding='utf-8')) (L80)<br>loaded = BGLModelBundle.load(target) (L84) | loaded.window\_sec == loaded.if\_model.window\_sec == 600 (L85) |
| **MODEL\_BUNDLE-04**<br>test\_bundle\_init\_rejects\_window\_sec\_mismatch<br>L88–99 | bundle = BGLModelBundle.fit\_from\_clean\_train(\_make\_clean\_train\_lines(), min\_train\_rows=10) (L89)<br>BGLModelBundle(extractor=bundle.extractor, zscore\_detector=bundle.zscore\_detector, if\_model=bundle.if\_model, components=bundle.components, … (L91) | pytest.raises(ValueError, match='window\_sec') (L90) |
| **MODEL\_BUNDLE-05**<br>test\_bundle\_save\_rejects\_mutated\_if\_window\_sec\_before\_writing<br>L102–108 | Đầu vào/fixture: tmp\_path.<br>bundle = BGLModelBundle.fit\_from\_clean\_train(\_make\_clean\_train\_lines(), min\_train\_rows=10) (L103)<br>bundle.if\_model.window\_sec = 600 (L104)<br>bundle.save(target) (L107) | pytest.raises(ValueError, match='window\_sec') (L106)<br>not target.exists() (L108) |
| **MODEL\_BUNDLE-06**<br>test\_bundle\_save\_rejects\_float\_win\_sec\_preserving\_published\_version<br>L111–123 | Đầu vào/fixture: tmp\_path.<br>saved = bundle.save(target) (L114)<br>bundle.save(target) (L119)<br>loaded = BGLModelBundle.load(target) (L122) | pytest.raises(ValueError, match='win\_sec') (L118)<br>Path(saved\['current'\]).read\_bytes() == current (L120)<br>set((target / 'versions').iterdir()) == versions (L121)<br>loaded.window\_sec == loaded.if\_model.window\_sec == 300 (L123) |
| **MODEL\_BUNDLE-07**<br>test\_bundle\_save\_normalizes\_numpy\_window\_durations<br>L126–133 | Đầu vào/fixture: tmp\_path.<br>bundle = BGLModelBundle.fit\_from\_clean\_train(\_make\_clean\_train\_lines(), min\_train\_rows=10) (L127)<br>bundle.save(target) (L131)<br>loaded = BGLModelBundle.load(target) (L132) | loaded.window\_sec == loaded.if\_model.window\_sec == 300 (L133) |
| **MODEL\_BUNDLE-08**<br>test\_extract\_windows\_infers\_missing\_gt\_per\_row<br>L161–165 | Đầu vào/fixture: label\_bundle, flags.<br>Tham số 'flags': 7 bộ; \[pd.array(\[pd.NA, False\], dtype='boolean'), np.array(\[np.nan, 0.0\]), pd.array(\[pd.NA, 0.0\], dtype='…<br>windows = label\_bundle.extract\_windows(\_labeled\_pair(flags), fill\_empty=False) (L162) | list(windows\[\['y', 'gt\_alert\_lines', 'gt\_alert\_types'\]\].itertuples(index=False, name=None)) == \[(1, 1, 'KERNDTLB')\] (L163) |
| **MODEL\_BUNDLE-09**<br>test\_extract\_windows\_preserves\_explicit\_gt\_flags<br>L168–174 | Đầu vào/fixture: label\_bundle.<br>lines = \_labeled\_pair(\[False, False\]) (L169)<br>window = label\_bundle.extract\_windows(lines, fill\_empty=False).iloc\[0\] (L170)<br>lines\['gt\_is\_alert'\] = pd.array(\[True, pd.NA\], dtype='boolean') (L173) | (window.y, window.gt\_alert\_lines, window.gt\_alert\_types) == (0, 0, '') (L171)<br>label\_bundle.extract\_windows(lines, fill\_empty=False).loc\[0, 'gt\_alert\_lines'\] == 1 (L174) |
| **MODEL\_BUNDLE-10**<br>test\_extract\_windows\_rejects\_non\_binary\_gt<br>L187–189 | Đầu vào/fixture: label\_bundle, bad.<br>Tham số 'bad': 17 bộ; \[-1, -1.0, '-1', Decimal('-1'), 0.8, 1.5, '0.8', Decimal('0.8'), '1e-400', 2, 2.0, '2', Decimal('2'…<br>label\_bundle.extract\_windows(\_labeled\_pair(\[1, bad\]), fill\_empty=False) (L189) | pytest.raises(ValueError, match='gt\_is\_alert') (L188) |
| **MODEL\_BUNDLE-11**<br>test\_extract\_windows\_rejects\_invalid\_extension\_gt<br>L193–195 | Đầu vào/fixture: label\_bundle, dtype.<br>Tham số 'dtype': 4 bộ; \['Int64', 'UInt64', 'Float64', 'category'\]<br>label\_bundle.extract\_windows(\_labeled\_pair(pd.array(\[pd.NA, 2\], dtype=dtype)), fill\_empty=False) (L195) | pytest.raises(ValueError, match='gt\_is\_alert') (L194) |
| **MODEL\_BUNDLE-12**<br>test\_extract\_windows\_rejects\_disallowed\_gt\_dtype<br>L201–207 | Đầu vào/fixture: label\_bundle, dtype, categorical, empty.<br>Tham số 'dtype': 3 bộ; \['datetime64\[ns\]', 'timedelta64\[ns\]', 'complex128'\]<br>Tham số 'categorical': 2 bộ; \[False, True\]<br>Tham số 'empty': 2 bộ; \[False, True\]<br>flags = np.array(\[0, 1\], dtype=dtype) (L202) | pytest.raises(ValueError, match='gt\_is\_alert') (L206) |
| **MODEL\_BUNDLE-13**<br>test\_fit\_from\_clean\_train\_rejects\_dirty\_or\_empty\_data<br>L210–233 | BGLModelBundle.fit\_from\_clean\_train(empty\_df) (L213)<br>BGLModelBundle.fit\_from\_clean\_train(\_make\_clean\_train\_lines(n\_windows=5).drop(columns=\['message'\])) (L216)<br>BGLModelBundle.fit\_from\_clean\_train(dirty\_gt, min\_train\_rows=5) (L221) | pytest.raises(ValueError, match='rỗng') (L212)<br>pytest.raises(KeyError, match='message') (L215)<br>pytest.raises(ValueError, match='gt\_is\_alert') (L220)<br>pytest.raises(ValueError, match='gt\_is\_alert') (L226)<br>pytest.raises(ValueError, match='y') (L232) |
| **MODEL\_BUNDLE-14**<br>test\_bundle\_save\_load\_roundtrip\_and\_oov\_immutability<br>L236–290 | Đầu vào/fixture: tmp\_path.<br>saved = bundle.save(bundle\_dir) (L242)<br>loaded = BGLModelBundle.load(bundle\_dir) (L246)<br>y1, s1 = bundle.if\_model.predict(win\_a) (L287) | os.path.isfile(saved\[key\]) (L244)<br>loaded.extractor.inference\_only is True (L247)<br>loaded.extractor.fingerprint() == fp\_before (L248)<br>loaded.components == bundle.components (L249)<br>loaded.train\_counts == bundle.train\_counts (L250)<br>loaded.zscore\_detector.median\_ == pytest.approx(bundle.zscore\_detector.median\_) (L251)<br>+ 12 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-15**<br>test\_bundle\_empty\_windows\_missing\_columns\_and\_cwd\_resolution<br>L293–334 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>monkeypatch.chdir(tmp\_path) (L295)<br>bundle.extract\_windows(empty\_lines.drop(columns=\['message'\])) (L328)<br>saved\_broken = bundle.save(bundle\_dir) (L331) | empty\_win.empty (L307)<br>empty\_win\['ts\_epoch'\].dtype == np.dtype('int64') (L308)<br>{'ts\_epoch', 'f\_n\_logs', 'f\_n\_new\_tpl\_lines', 'f\_n\_rare\_tpl\_lines'}.issubset(empty\_win.columns) (L309)<br>dt\_win.empty (L323)<br>dt\_win\['ts\_epoch'\].dtype == np.dtype('int64') (L324)<br>pd.testing.assert\_frame\_equal(empty\_dt, empty\_dt\_snap) (L325)<br>+ 2 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-16**<br>test\_zscore\_rejects\_label\_columns\_and\_save\_is\_cwd\_safe<br>L337–437 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>saved\_info = bundle.save(saved\_dir) (L365)<br>z\_data = json.loads(orig\_z\_text) (L380)<br>tampered = json.loads(orig\_if\_text) (L391) | pytest.raises(ValueError, match=bad\_col) (L349)<br>os.path.isabs(bundle.extractor.config\_path) (L358)<br>os.path.isfile(saved\_info\['bundle\_manifest'\]) (L366)<br>os.path.isfile(saved\_info\['drain3\_config'\]) (L367)<br>os.path.isfile(saved\_info\['current'\]) (L368)<br>pytest.raises(FileNotFoundError) (L373)<br>not partial\_dir.exists() (L375)<br>+ 9 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-17**<br>test\_epoch\_bounds\_and\_oom\_guard\_on\_train\_and\_inference<br>L440–531 | bundle.extract\_windows(\_single\_line\_df(ts\_vals), fill\_empty=True) (L483)<br>BGLModelBundle.fit\_from\_clean\_train(bad\_train, min\_train\_rows=10) (L496)<br>BGLModelBundle.fit\_from\_clean\_train(mixed\_train, min\_train\_rows=10) (L503) | pytest.raises(ValueError, match='ts\_epoch\|cửa sổ') (L482)<br>pytest.raises(ValueError, match='ts\_epoch\|cửa sổ') (L495)<br>pytest.raises(ValueError, match='ts\_epoch') (L502)<br>pytest.raises(ValueError, match='ts\_epoch') (L513)<br>len(frac\_win) == 1 (L518)<br>int(frac\_win.loc\[0, 'ts\_epoch'\]) == BASE\_EPOCH (L519)<br>len(iso\_win) == 1 (L530)<br>+ 1 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-18**<br>test\_save\_is\_atomic\_on\_mid\_write\_failure\_preserving\_existing\_bundle<br>L534–714 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>saved\_v1 = bundle\_v1.save(target\_dir) (L538)<br>y\_v1, s\_v1 = bundle\_v1.if\_model.predict(win\_v1) (L557)<br>reloaded\_v1 = BGLModelBundle.load(target\_dir) (L576) | os.path.abspath(saved\_v1\['current'\]) == os.path.abspath(target\_dir / 'CURRENT') (L539)<br>(versions\_dir / v1\_id).is\_dir() (L542)<br>fp\_v2 != fp\_v1 (L563)<br>pytest.raises(IOError, match='disk full') (L570)<br>(target\_dir / 'CURRENT').read\_text(encoding='utf-8').strip() == v1\_id (L574)<br>os.listdir(versions\_dir) == \[v1\_id\] (L575)<br>+ 32 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-19**<br>test\_fail\_fast\_before\_drain3\_for\_window\_span\_and\_forbidden\_if\_features<br>L717–739 | Đầu vào/fixture: monkeypatch.<br>monkeypatch.setattr(LogTemplateExtractor, 'fit\_transform', \_must\_not\_run) (L726)<br>monkeypatch.setattr(bundle.extractor, 'transform', \_must\_not\_run) (L727)<br>bundle.extract\_windows(oom\_df, fill\_empty=True) (L733) | pytest.raises(ValueError, match='cửa sổ') (L732)<br>pytest.raises(ValueError, match='cửa sổ') (L734)<br>pytest.raises(ValueError, match='nhãn/định danh') (L738) |
| **MODEL\_BUNDLE-20**<br>test\_save\_collision\_config\_drift\_and\_toctou\_safety<br>L742–806 | Đầu vào/fixture: tmp\_path, monkeypatch.<br>local\_drain\_ini.write\_bytes(open(base\_drain\_ini, 'rb').read()) (L746)<br>bundle.save(target\_dir) (L754)<br>os.makedirs(dst, exist\_ok=True) (L763) | pytest.raises(FileExistsError, match='version already exists') (L772)<br>os.path.isfile(existing\_marker\['path'\]) (L776)<br>open(existing\_marker\['path'\], 'r', encoding='utf-8').read() == 'owned by other writer' (L777)<br>not \[n for n in os.listdir(versions\_dir) if n.startswith('.tmp\_')\] (L778)<br>pytest.raises(ValueError, match='Drain3') (L804)<br>+ 1 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-21**<br>test\_same\_instance\_concurrent\_save\_and\_strict\_leakage\_and\_manifest\_guards<br>L809–915 | Đầu vào/fixture: tmp\_path.<br>saved\_info = bundle.save(tmp\_path / 'strict\_bundle') (L887)<br>z\_obj = json.loads(orig\_z) (L890)<br>m\_obj = json.loads(orig\_m) (L899) | errors == \[\] (L834)<br>BGLModelBundle.load(dir\_a).extractor.fingerprint() == fp (L835)<br>BGLModelBundle.load(dir\_b).extractor.fingerprint() == fp (L836)<br>pytest.raises(ValueError, match=bad\_col) (L851)<br>BGLModelBundle.fit\_from\_clean\_train(normal\_train, min\_train\_rows=10).extractor.inference\_only is True (L856)<br>+ 9 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-22**<br>test\_load\_rejects\_boolean\_if\_manifest\_threshold<br>L918–946 | Đầu vào/fixture: tmp\_path.<br>saved = bundle.save(bundle\_dir) (L922)<br>man = json.load(f) (L928)<br>man = json.load(f) (L939) | pytest.raises(ValueError, match='threshold') (L933)<br>pytest.raises(ValueError, match='threshold') (L935)<br>type(loaded\_if.threshold\_) is float and loaded\_if.threshold\_ == 1.0 (L945)<br>type(loaded\_bundle.if\_model.threshold\_) is float and loaded\_bundle.if\_model.threshold\_ == 1.0 (L946) |
| **MODEL\_BUNDLE-23**<br>test\_clean\_train\_exact\_labels\_if\_yaml\_bool\_source\_and\_manifest\_fields<br>L949–1050 | Đầu vào/fixture: tmp\_path.<br>saved = bundle.save(bundle\_dir) (L1006)<br>man = json.loads(open(man\_path, 'r', encoding='utf-8').read()) (L1008)<br>loaded = BGLModelBundle.load(bundle\_dir) (L1015) | pytest.raises(ValueError, match=col) (L957)<br>pytest.raises(ValueError, match='y') (L965)<br>pytest.raises(ValueError, match=key) (L981)<br>pytest.raises(ValueError, match=key) (L983)<br>pytest.raises(ValueError, match='min\_train\_rows') (L985)<br>pytest.raises(ValueError, match='source') (L990)<br>pytest.raises(ValueError, match='source') (L992)<br>+ 13 điều kiện khác trong thân hàm. |
| **MODEL\_BUNDLE-24**<br>test\_categorical\_bool\_clean\_train\_timedelta\_and\_invalid\_if\_yaml<br>L1053–1123 | Đầu vào/fixture: tmp\_path.<br>BGLModelBundle.fit\_from\_clean\_train(dirty\_cat\_true, min\_train\_rows=10) (L1066)<br>BGLModelBundle.fit\_from\_clean\_train(dirty\_cat\_na, min\_train\_rows=10) (L1073)<br>IsolationForestModel(\['f\_n\_logs'\], \*\*kwargs) (L1085) | pytest.raises(ValueError, match='gt\_is\_alert') (L1065)<br>pytest.raises(ValueError, match='gt\_is\_alert') (L1072)<br>pytest.raises(ValueError, match=match) (L1084)<br>pytest.raises(ValueError, match='min\_train\_rows') (L1086)<br>pytest.raises(ValueError, match='win\_sec') (L1088)<br>pytest.raises(ValueError, match='isolation\_forest') (L1106)<br>+ 5 điều kiện khác trong thân hàm. |

#### A.4.2 test_bundle_rule_thresholds.py

26 hàm. Frozen rule thresholds, override, drift và tương thích. Truy vết cấp file: FR-03.01; FR-03.04; FR-05.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_bundle_rule_thresholds.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **BUNDLE\_RULE\_THRESHOLDS-01**<br>test\_round\_trip\_frozen\_rules\_and\_explicit\_override<br>L45–69 | Đầu vào/fixture: saved, fitted, caplog, monkeypatch, tmp\_path, lines.<br>bundle = BGLModelBundle.load(directory) (L49)<br>path.write\_bytes(raw) (L53)<br>monkeypatch.setattr('src.pipeline.detector\_bridge.DEFAULT\_DETECTION\_CONFIG', str(path)) (L54) | data\['rule\_thresholds'\] == original.rule\_thresholds == bundle.rule\_thresholds == RULE (L50)<br>data\['detection\_config\_sha256'\] == original.detection\_config\_sha256 == bundle.detection\_config\_sha256 == digest (L51)<br>thresholds(DetectorAlertPipeline(bundle)) == (2, 3, 4) (L55)<br>not caplog.records (L56)<br>thresholds(frozen) == (2, 3, 4) (L59)<br>+ 7 điều kiện khác trong thân hàm. |
| **BUNDLE\_RULE\_THRESHOLDS-02**<br>test\_legacy\_bundle\_reads\_yaml\_and\_can\_be\_resaved<br>L72–85 | Đầu vào/fixture: saved, tmp\_path, monkeypatch, lines.<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L75)<br>bundle = BGLModelBundle.load(directory) (L76)<br>config.write\_text(yaml.safe\_dump({'rule': CHANGED}), encoding='utf-8') (L79) | bundle.rule\_thresholds is bundle.detection\_config\_sha256 is None (L77)<br>thresholds(bridge) == (1, 2, 3) (L82)<br>bridge.detect(bundle.extract\_windows(lines)).counts\_by\_detector\['Rule\_FATAL'\] == 0 (L83)<br>BGLModelBundle.load(directory).rule\_thresholds is None (L85) |
| **BUNDLE\_RULE\_THRESHOLDS-03**<br>test\_minimal\_config\_defaults\_and\_exact\_integer\_thresholds<br>L88–96 | Đầu vào/fixture: tmp\_path, lines.<br>path.write\_text('alert\_engine: {window\_duration\_sec: 300}', encoding='utf-8') (L90)<br>bundle = BGLModelBundle.fit\_from\_clean\_train(lines, detection\_config=path, min\_train\_rows=10) (L91) | bundle.rule\_thresholds == dict(fatal\_min\_count=1, new\_template\_min\_lines=1, rare\_template\_burst\_min=10, rare\_template\_train\_max=10) (L92)<br>exact.rule\_thresholds\['fatal\_min\_count'\] == 2 \*\* 54 (L96) |
| **BUNDLE\_RULE\_THRESHOLDS-04**<br>test\_reject\_bad\_threshold\_at\_fit<br>L103–107 | Đầu vào/fixture: key, value, tmp\_path, lines.<br>Tham số 'key,value': 4 bộ; \[('fatal\_min\_count', True), ('new\_template\_min\_lines', 0), ('rare\_template\_burst\_min', 2 \*\* 53 + 1)…<br>path = tmp\_path / 'bad.yaml' (L104)<br>path.write\_text(yaml.safe\_dump({'rule': {key: value}}), encoding='utf-8') (L105) | pytest.raises(ValueError, match=key) (L106) |
| **BUNDLE\_RULE\_THRESHOLDS-05**<br>test\_reject\_invalid\_manifest\_metadata<br>L110–123 | Đầu vào/fixture: saved.<br>manifest.write\_text(json.dumps({\*\*data, key: value}), encoding='utf-8') (L118)<br>BGLModelBundle.load(directory) (L120)<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L122) | pytest.raises(ValueError, match=key) (L119)<br>BGLModelBundle.load(directory).detection\_config\_sha256 == 'ab' \* 32 (L123) |
| **BUNDLE\_RULE\_THRESHOLDS-06**<br>test\_constructor\_rejects\_numpy\_duration<br>L126–133 | Đầu vào/fixture: fitted.<br>bundle, \_ = fitted (L127)<br>BGLModelBundle(extractor=bundle.extractor, zscore\_detector=bundle.zscore\_detector, if\_model=bundle.if\_model, components=bundle.components, … (L129) | pytest.raises(ValueError, match='fatal\_min\_count') (L128) |
| **BUNDLE\_RULE\_THRESHOLDS-07**<br>test\_dedup\_window\_round\_trip<br>L138–149 | Đầu vào/fixture: engine, expected, tmp\_path, lines.<br>Tham số 'engine,expected': 3 bộ; \[({}, 15), ({'dedup\_window\_minutes': 20}, 20), ({'dedup\_window\_minutes': 0}, 0)\]<br>manifest = Path(bundle.save(directory)\['bundle\_manifest'\]) (L143)<br>data = json.loads(manifest.read\_text(encoding='utf-8')) (L144) | data\['dedup\_window\_minutes'\] == bundle.dedup\_window\_minutes == expected (L145)<br>loaded.dedup\_window\_minutes == expected (L147)<br>bridge.deduplicator.window\_mins == expected (L149) |
| **BUNDLE\_RULE\_THRESHOLDS-08**<br>test\_invalid\_dedup\_window\_at\_fit<br>L153–157 | Đầu vào/fixture: value, tmp\_path, lines.<br>Tham số 'value': 4 bộ; \[True, -1, 1.5, '15'\]<br>path = tmp\_path / 'detection.yaml' (L154)<br>path.write\_text(yaml.safe\_dump({'alert\_engine': {'dedup\_window\_minutes': value}}), encoding='utf-8') (L155) | pytest.raises(ValueError, match='alert\_engine.dedup\_window\_minutes') (L156) |
| **BUNDLE\_RULE\_THRESHOLDS-09**<br>test\_invalid\_dedup\_window\_in\_manifest<br>L161–166 | Đầu vào/fixture: value, saved.<br>Tham số 'value': 5 bộ; \[None, False, 1.5, -1, '15'\]<br>directory, manifest, data = saved (L162)<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L164)<br>BGLModelBundle.load(directory) (L166) | pytest.raises(ValueError, match='dedup\_window\_minutes') (L165) |
| **BUNDLE\_RULE\_THRESHOLDS-10**<br>test\_default\_dedup\_drift\_preserves\_fatal\_incident<br>L169–187 | Đầu vào/fixture: tmp\_path, lines, monkeypatch, caplog.<br>monkeypatch.setattr('src.pipeline.detector\_bridge.DEFAULT\_DETECTION\_CONFIG', str(path)) (L171)<br>path.write\_text(yaml.safe\_dump(config), encoding='utf-8') (L173)<br>path.write\_text(yaml.safe\_dump(config), encoding='utf-8') (L176) | frozen.deduplicator.window\_mins == 15 (L179)<br>any((r.levelname == 'WARNING' and 'SHA-256' in r.message and ('rule\_thresholds' in r.message) for r in caplog.records)) (L180)<br>result.counts\_by\_detector\['Rule\_FATAL'\] == 2 (L183)<br>len(\[a for a in result.deduped\_alerts if a.detector == 'Rule\_FATAL'\]) == 1 (L184)<br>+ 2 điều kiện khác trong thân hàm. |
| **BUNDLE\_RULE\_THRESHOLDS-11**<br>test\_intermediate\_bundle\_validates\_yaml\_dedup<br>L190–206 | Đầu vào/fixture: saved, tmp\_path, monkeypatch.<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L193)<br>bundle = BGLModelBundle.load(directory) (L194)<br>resaved = Path(bundle.save(directory)\['bundle\_manifest'\]) (L205) | bundle.dedup\_window\_minutes is None (L195)<br>thresholds(bridge) == (2, 3, 4) (L200)<br>bridge.deduplicator.window\_mins == 7 (L201)<br>pytest.raises(ValueError, match='dedup\_window\_minutes') (L203)<br>'dedup\_window\_minutes' not in json.loads(resaved.read\_text(encoding='utf-8')) (L206) |
| **BUNDLE\_RULE\_THRESHOLDS-12**<br>test\_strict\_rejects\_config\_drift<br>L211–226 | Đầu vào/fixture: explicit, change, fitted, monkeypatch, tmp\_path.<br>Tham số 'explicit': 2 bộ; \[False, True\]<br>Tham số 'change': 3 bộ; \['rule', 'dedup', 'crlf'\]<br>monkeypatch.setattr('src.pipeline.detector\_bridge.DEFAULT\_DETECTION\_CONFIG', str(path)) (L216)<br>path.write\_bytes(raw) (L223) | pytest.raises(ConfigDriftError, match='SHA-256') (L224)<br>isinstance(caught.value, ValueError) (L226) |
| **BUNDLE\_RULE\_THRESHOLDS-13**<br>test\_strict\_rejects\_missing\_freeze\_metadata<br>L230–241 | Đầu vào/fixture: key, saved, fitted, tmp\_path.<br>Tham số 'key': 3 bộ; \['rule\_thresholds', 'dedup\_window\_minutes', 'detection\_config\_sha256'\]<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L235)<br>bundle = BGLModelBundle.load(directory) (L236)<br>path.write\_bytes(fitted\[1\]) (L239) | getattr(bundle, key) is None (L237)<br>pytest.raises(ConfigDriftError, match=key) (L240) |
| **BUNDLE\_RULE\_THRESHOLDS-14**<br>test\_detector\_rejects\_non\_bool\_strict\_config<br>L245–247 | Đầu vào/fixture: invalid, fitted.<br>Tham số 'invalid': 2 bộ; \[1, 'true'\]<br>DetectorAlertPipeline(fitted\[0\], strict\_config=invalid) (L247) | pytest.raises(ValueError, match='strict\_config must be a bool') (L246) |
| **BUNDLE\_RULE\_THRESHOLDS-15**<br>test\_single\_detection\_config\_read<br>L252–264 | Đầu vào/fixture: explicit, strict, fitted, tmp\_path, monkeypatch, lines.<br>Tham số 'explicit': 2 bộ; \[False, True\]<br>Tham số 'strict': 2 bộ; \[False, True\]<br>path.write\_bytes(raw) (L257)<br>monkeypatch.setattr('src.pipeline.detector\_bridge.DEFAULT\_DETECTION\_CONFIG', str(path)) (L258) | thresholds(bridge) == (2, 3, 4) (L262)<br>bridge.detect(windows).counts\_by\_detector\['Rule\_FATAL'\] == 0 (L263)<br>\[Path(c.args\[0\]) for c in spy.call\_args\_list if str(c.args\[0\]).endswith('detection.yaml')\] == \[path\] (L264) |
| **BUNDLE\_RULE\_THRESHOLDS-16**<br>test\_override\_rejects\_invalid\_sections<br>L269–273 | Đầu vào/fixture: section, value, fitted, tmp\_path.<br>Tham số 'section,value': 3 bộ; \[('alert\_engine', \[\]), ('versions', False), ('alert\_engine', {'dedup\_window\_minutes': '15'})\]<br>path = tmp\_path / 'detection.yaml' (L270)<br>path.write\_text(yaml.safe\_dump({'rule': RULE, section: value}), encoding='utf-8') (L271) | pytest.raises(ValueError, match=section) (L272) |
| **BUNDLE\_RULE\_THRESHOLDS-17**<br>test\_override\_versions\_prefer\_bundle\_and\_fill\_missing\_keys<br>L276–282 | Đầu vào/fixture: fitted, tmp\_path.<br>bundle, \_ = fitted (L277)<br>path.write\_text(yaml.safe\_dump({'rule': RULE, 'versions': versions}), encoding='utf-8') (L280)<br>bridge = DetectorAlertPipeline(bundle, detection\_config\_path=path) (L281) | bridge.factory.detector\_versions == {\*\*versions, \*\*bundle.versions} (L282) |
| **BUNDLE\_RULE\_THRESHOLDS-18**<br>test\_strict\_rejects\_incomplete\_fitted\_rule<br>L290–308 | Đầu vào/fixture: config, reason, tmp\_path, lines, monkeypatch.<br>Tham số 'config,reason': 3 bộ; \[({'alert\_engine': {'dedup\_window\_minutes': 7}}, "thiếu mục cấu hình 'rule'"), ({'rule': {'rare\_tem…<br>path.write\_bytes(yaml.safe\_dump(config).encode()) (L294) | bundle.detection\_config\_sha256 == hashlib.sha256(path.read\_bytes()).hexdigest() (L296)<br>pytest.raises(ConfigDriftError, match=reason) (L299)<br>isinstance(caught.value, ValueError) (L301)<br>pytest.raises(ConfigDriftError, match=reason) (L302)<br>+ 2 điều kiện khác trong thân hàm. |
| **BUNDLE\_RULE\_THRESHOLDS-19**<br>test\_strict\_rejects\_tampered\_manifest\_with\_matching\_hash<br>L315–326 | Đầu vào/fixture: key, value, reason, saved, fitted, tmp\_path.<br>Tham số 'key,value,reason': 2 bộ; \[('rule\_thresholds', dict(RULE, fatal\_min\_count=3), 'rule thresholds'), ('dedup\_window\_minutes', 0,…<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L320)<br>bundle = BGLModelBundle.load(directory) (L321) | bundle.detection\_config\_sha256 == hashlib.sha256(path.read\_bytes()).hexdigest() (L324)<br>pytest.raises(ConfigDriftError, match=reason) (L325) |
| **BUNDLE\_RULE\_THRESHOLDS-20**<br>test\_strict\_rejects\_invalid\_values\_with\_matching\_hash<br>L336–346 | Đầu vào/fixture: section, value, reason, saved, tmp\_path.<br>Tham số 'section,value,reason': 5 bộ; \[('rule', \[\], 'rule'), ('rule', dict(RULE, fatal\_min\_count=True), 'fatal\_min\_count'), ('rule', dict…<br>path.write\_bytes(yaml.safe\_dump({'rule': RULE, section: value}).encode()) (L341) | pytest.raises(ConfigDriftError, match=reason) (L345) |
| **BUNDLE\_RULE\_THRESHOLDS-21**<br>test\_strict\_parses\_once\_and\_applies\_optional\_defaults<br>L349–361 | Đầu vào/fixture: tmp\_path, lines.<br>path.write\_bytes(raw) (L354)<br>bundle = BGLModelBundle.fit\_from\_clean\_train(lines, detection\_config=path, min\_train\_rows=10) (L355)<br>bridge = DetectorAlertPipeline(bundle, detection\_config\_path=path, strict\_config=True) (L357) | parser.load.assert\_called\_once() (L358)<br>parser.load.call\_args.args == (raw,) (L359)<br>thresholds(bridge) == (1, 3, 4) (L360)<br>bridge.deduplicator.window\_mins == 15 (L361) |
| **BUNDLE\_RULE\_THRESHOLDS-22**<br>test\_strict\_explicit\_versions\_parse\_once<br>L372–380 | Đầu vào/fixture: fitted\_with\_versions.<br>bundle, path = fitted\_with\_versions (L375)<br>bridge = DetectorAlertPipeline(bundle, detection\_config\_path=path, strict\_config=True) (L377) | parser.load.assert\_called\_once() (L378)<br>parser.load.call\_args.args == (path.read\_bytes(),) (L379)<br>bridge.factory.detector\_versions == {'rule\_version': '2', 'if\_version': 'custom\_if'} (L380) |
| **BUNDLE\_RULE\_THRESHOLDS-23**<br>test\_strict\_manifest\_versions\_drift<br>L387–409 | Đầu vào/fixture: explicit, key, fitted\_with\_versions, fitted, tmp\_path.<br>Tham số 'explicit,key': 6 bộ; \[(True, 'rule\_version'), (True, 'if\_version'), (True, 'extra'), (True, None), (False, 'if\_version')…<br>manifest = Path(original.save(directory)\['bundle\_manifest'\]) (L398) | original.versions == {'if\_version': 'if\_bgl\_v1.0'} (L396)<br>bundle.detection\_config\_sha256 == hashlib.sha256(path.read\_bytes()).hexdigest() (L406)<br>pytest.raises(ConfigDriftError, match='versions differ from bundle metadata') (L407)<br>isinstance(caught.value, ValueError) (L409) |
| **BUNDLE\_RULE\_THRESHOLDS-24**<br>test\_strict\_manifest\_window\_drift<br>L413–441 | Đầu vào/fixture: duration, tampered, fitted, lines, tmp\_path.<br>Tham số 'duration,tampered': 2 bộ; \[(300, 600), (600, 300)\]<br>saved\_paths = original.save(directory) (L425)<br>matching = BGLModelBundle.load(directory) (L426)<br>data = json.loads(manifest.read\_text(encoding='utf-8')) (L432) | matching.win\_sec == duration (L427)<br>bundle.win\_sec == bundle.if\_model.window\_sec == tampered (L438)<br>bundle.detection\_config\_sha256 == hashlib.sha256(path.read\_bytes()).hexdigest() (L439)<br>pytest.raises(ConfigDriftError, match='window\_duration\_sec differs from bundle metadata') (L440) |
| **BUNDLE\_RULE\_THRESHOLDS-25**<br>test\_strict\_invalid\_metadata\_with\_matching\_hash<br>L451–461 | Đầu vào/fixture: config, reason, saved, tmp\_path.<br>Tham số 'config,reason': 5 bộ; \[(\[\], 'detection config mapping'), ({'rule': RULE, 'versions': \[\]}, 'versions mapping'), ({'rule': …<br>path.write\_bytes(yaml.safe\_dump(config).encode()) (L456)<br>manifest.write\_text(json.dumps(data), encoding='utf-8') (L458) | pytest.raises(ConfigDriftError, match=reason) (L460) |
| **BUNDLE\_RULE\_THRESHOLDS-26**<br>test\_strict\_missing\_window\_sec<br>L464–477 | Đầu vào/fixture: fitted, tmp\_path.<br>path.write\_bytes(raw) (L471)<br>stub = SimpleNamespace(rule\_thresholds=bundle.rule\_thresholds, dedup\_window\_minutes=bundle.dedup\_window\_minutes, detection\_config\_sha256=bu… (L472)<br>\_resolve\_detection\_config(stub, detection\_config\_path=path, strict\_config=True) (L477) | pytest.raises(ConfigDriftError, match='window\_sec') (L476) |

#### A.4.3 test_bgl_pipeline.py

38 hàm. Fit clean split, preflight, ingest/replay, ghi PG/Loki và rollback. Truy vết cấp file: FR-01–05; NFR-04.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_bgl_pipeline.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **BGL\_PIPELINE-01**<br>test\_fit\_clean\_split\_and\_reload<br>L51–74 | Đầu vào/fixture: train\_log, tmp\_path, fmt.<br>Tham số 'fmt': 2 bộ; \['log', 'csv'\]<br>frame.assign(unused='not needed').to\_csv(path, index=False) (L56)<br>config.write\_text('alert\_engine:\\n window\_duration\_sec: 600\\n', encoding='utf-8') (L58)<br>loaded = model.load(target) (L67) | train\['gt\_is\_alert'\].eq(0).all() (L64)<br>train\['node'\].eq('NULL').all() and 'unused' not in train (L65)<br>train\['line\_no'\].tolist() == \[i for i in range(81) if i not in (10, 11)\] (L66)<br>loaded.win\_sec == 600 (L68)<br>loaded.train\_range\_epoch == (summary.train\_start\_epoch, summary.train\_end\_epoch) (L69)<br>+ 5 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-02**<br>test\_csv\_cannot\_round\_invalid\_values\_into\_clean\_train<br>L81–88 | Đầu vào/fixture: train\_log, tmp\_path, column, invalid.<br>Tham số 'column, invalid': 2 bộ; \[('gt\_is\_alert', '1e-400'), ('ts\_epoch', '1131566700.00000001')\]<br>frame = pd.DataFrame(iter\_parse\_bgl(train\_log)) (L82)<br>frame.to\_csv(path, index=False) (L86)<br>pipeline.fit\_bgl\_bundle(path, tmp\_path / 'bundle') (L88) | pytest.raises(ValueError, match=column) (L87) |
| **BGL\_PIPELINE-03**<br>test\_episode\_split\_and\_invalid\_fit<br>L91–102 | Đầu vào/fixture: train\_log, tmp\_path.<br>pipeline.fit\_bgl\_bundle(train\_log, target, \*\*kwargs) (L96)<br>episodes.write\_text(f'start\_ts,end\_ts\\n{BASE + 3000},{BASE + 18000}\\n{BASE + 24000},{BASE + 24300}\\n') (L99)<br>summary = pipeline.fit\_bgl\_bundle(train\_log, target, episodes\_path=episodes) (L100) | pytest.raises(ValueError) (L95)<br>not target.exists() (L97)<br>summary.train\_end\_epoch == BASE + 18000 (L101)<br>summary.test\_start\_epoch == BASE + 24000 (L102) |
| **BGL\_PIPELINE-04**<br>test\_raw\_pipeline\_order\_oov\_and\_summary<br>L183–222 | Đầu vào/fixture: bundle, tmp\_path.<br>log.write\_text('skip\\n' + line(310, 'new unrecoverable machine check interrupt', True) + 'malformed\\n' + line(20) + line(20, 'unknown fault… (L185)<br>pg = Postgres() (L188) | pg.events == \['check', 'windows', 'alerts', 'commit', 'push', 'push', 'push', 'flush'\] (L196)<br>pg.bounds == dict(source='bgl', min\_epoch=BASE, max\_epoch=BASE + 300) (L197)<br>\[len(batch) for batch in loki.batches\] == \[5, 5, 3\] (L198)<br>set(sent) == REQUIRED\_COLUMNS and sent.source.eq('bgl').all() (L200)<br>+ 19 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-05**<br>test\_overlap\_stops\_side\_effects\_or\_allows\_atomic\_autocommit<br>L225–245 | Đầu vào/fixture: bundle, train\_log.<br>pg = Postgres() (L226)<br>pipeline.run\_bgl\_pipeline(\*\*args) (L234)<br>result = pipeline.run\_bgl\_pipeline(\*\*args, on\_overlap='allow', include\_ground\_truth=True) (L239) | pytest.raises(pipeline.TimeOverlapError) (L233)<br>(error.source, error.overlap\_count) == ('bgl', 1) (L236)<br>error.overlap\_min\_epoch == error.overlap\_max\_epoch == BASE + 3000 (L237)<br>pg.events == \['check'\] (L238)<br>result.overlap\_detected and result.overlap\_checked (L240)<br>+ 5 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-06**<br>test\_loki\_sorts\_numeric\_line\_numbers\_without\_epoch\_limits<br>L248–254 | Đầu vào/fixture: bundle, train\_log.<br>df = pd.DataFrame(iter\_parse\_bgl(train\_log, max\_lines=3)) (L249)<br>df\['ts\_epoch'\] = str(BASE) (L251)<br>pipeline.run\_bgl\_pipeline(lines\_df=df, bundle=bundle, push\_to\_loki=True, loki\_client=loki, check\_overlap=False) (L253) | loki.batches\[0\].line\_no.tolist() == \[2, 10, 50000000000\] (L254) |
| **BGL\_PIPELINE-07**<br>test\_loki\_exact\_line\_numbers<br>L264–278 | Đầu vào/fixture: bundle, train\_log, tmp\_path, numbers, expected.<br>Tham số 'numbers, expected': 5 bộ; \[(pd.Series(\[2, 1\], dtype='int64\[pyarrow\]'), \[1, 2\]), (pd.Series(\[2 \*\* 64 - 1, 0\], dtype='uint64\[py…<br>df.to\_csv(path, index=False) (L270) | batch.line\_no.dtype == 'uint64' (L275)<br>batch.line\_no.tolist() == expected (L276)<br>\[json.loads(record)\['line\_no'\] for \_, record in stream\['values'\]\] == expected (L278) |
| **BGL\_PIPELINE-08**<br>test\_loki\_rejects\_invalid\_line\_numbers\_before\_push<br>L282–291 | Đầu vào/fixture: bundle, train\_log, tmp\_path, invalid.<br>Tham số 'invalid': 8 bộ; \[-1, 1.5, True, pd.NA, 2 \*\* 64, 'bad', '1e-400', '1.00000000000000000001'\]<br>df = pd.DataFrame(iter\_parse\_bgl(train\_log, max\_lines=1)) (L283)<br>df.to\_csv(path, index=False) (L286) | pytest.raises(ValueError, match='line\_no') (L289)<br>not loki.events (L291) |
| **BGL\_PIPELINE-09**<br>test\_unsigned\_csv\_line\_number\_cannot\_wrap\_negative<br>L294–302 | Đầu vào/fixture: bundle, train\_log, tmp\_path.<br>df = pd.DataFrame(iter\_parse\_bgl(train\_log, max\_lines=2)) (L295)<br>df.to\_csv(path, index=False) (L299)<br>pipeline.run\_bgl\_pipeline(csv\_path=path, bundle=bundle, push\_to\_loki=True, loki\_client=loki, check\_overlap=False) (L301) | loki.batches\[0\].line\_no.tolist() == \[2, 2 \*\* 63\] (L302) |
| **BGL\_PIPELINE-10**<br>test\_csv\_chunk\_boundary\_preserves\_distinct\_loki\_line\_numbers<br>L305–314 | Đầu vào/fixture: bundle, tmp\_path.<br>csv.write('line\_no,ts\_epoch,node,component,severity\_raw,message\\n') (L309)<br>csv.writelines((f'{i}{row}' for i in range(50000))) (L310)<br>csv.write(f'{2 \*\* 63 + 1}{row}{2 \*\* 63}{row}') (L311) | loki.batches\[-1\].line\_no.tolist() == \[2 \*\* 63, 2 \*\* 63 + 1\] (L314) |
| **BGL\_PIPELINE-11**<br>test\_insert\_failure\_rolls\_back\_and\_closes\_owned\_connection<br>L317–323 | Đầu vào/fixture: bundle, train\_log, monkeypatch.<br>pg = Postgres() (L318)<br>monkeypatch.setitem(sys.modules, 'psycopg', SimpleNamespace(connect=lambda \*\*kwargs: pg)) (L320)<br>pipeline.run\_bgl\_pipeline(log\_path=train\_log, start\_line=10, max\_lines=1, bundle=bundle, write\_pg=True) (L322) | pytest.raises(RuntimeError, match='insert failed') (L321)<br>pg.events == \['check', 'windows', 'alerts', 'rollback', 'close'\] (L323) |
| **BGL\_PIPELINE-12**<br>test\_no\_parsed\_lines\_bypass\_all\_stages<br>L327–339 | Đầu vào/fixture: tmp\_path, content.<br>Tham số 'content': 2 bộ; \['', 'bad\\nalso bad'\]<br>log.write\_text(content) (L329)<br>pg = Postgres() (L330)<br>result = pipeline.run\_bgl\_pipeline(log\_path=log, bundle=SimpleNamespace(source='bgl'), write\_pg=True, pg\_conn=pg, push\_to\_loki=True, loki\_c… (L332) | result.n\_lines\_read == result.n\_lines\_quarantined == len(content.splitlines()) (L336)<br>result.n\_lines\_parsed == result.n\_windows == result.n\_raw\_alerts == result.n\_deduped\_alerts == 0 (L337)<br>not result.overlap\_checked and (not result.loki\_flushed) (L338)<br>not pg.events and json.loads(out.read\_text()) == \[\] (L339) |
| **BGL\_PIPELINE-13**<br>test\_validation\_precedes\_bundle\_loading<br>L342–349 | pipeline.run\_bgl\_pipeline(\*\*args) (L349) | pytest.raises(ValueError) (L348) |
| **BGL\_PIPELINE-14**<br>test\_cli\_fit\_and\_run\_csv<br>L352–366 | Đầu vào/fixture: train\_log, tmp\_path, capsys.<br>options = \['--bundle-dir', str(tmp\_path / 'models')\] (L355)<br>pd.DataFrame(iter\_parse\_bgl(train\_log)).to\_csv(csv, index=False) (L359)<br>summary = json.loads(capsys.readouterr().out) (L363) | main(\['fit-bundle', '--log', str(train\_log), \*options\]) == 0 (L356)<br>json.loads(capsys.readouterr().out)\['n\_train\_clean\_lines'\] == 80 (L357)<br>main(\['run', '--csv', str(csv), '--start-line', '10', '--max-lines', '1', '--out-alerts-json', str(out), \*options\]) == 0 (L361)<br>+ 3 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-15**<br>test\_unlabelled\_csv\_rejected\_before\_splitter<br>L369–379 | Đầu vào/fixture: train\_log, tmp\_path.<br>frame = pd.DataFrame(iter\_parse\_bgl(train\_log)) (L371)<br>frame.drop(columns=\['gt\_is\_alert', 'gt\_alert\_type'\]).to\_csv(csv, index=False) (L372)<br>pipeline.fit\_bgl\_bundle(csv, target) (L376) | pytest.raises(ValueError, match='gt\_is\_alert.\*gt\_alert\_type') (L375)<br>splitter.assert\_not\_called() (L377)<br>fit.assert\_not\_called() (L378)<br>not target.exists() (L379) |
| **BGL\_PIPELINE-16**<br>test\_fit\_and\_run\_source\_length<br>L382–392 | Đầu vào/fixture: train\_log, tmp\_path, bundle.<br>target = tmp\_path / 'model' (L383)<br>pipeline.fit\_bgl\_bundle(train\_log, target, source=source) (L386)<br>pipeline.run\_bgl\_pipeline(log\_path=train\_log, bundle=bundle, source=source) (L388) | pytest.raises(ValueError, match='source') (L385)<br>pytest.raises(ValueError, match='source') (L387)<br>not target.exists() (L389)<br>pipeline.fit\_bgl\_bundle(train\_log, target, source=source).source == source (L391)<br>pipeline.run\_bgl\_pipeline(log\_path=train\_log, bundle=bundle, source=source).source == source (L392) |
| **BGL\_PIPELINE-17**<br>test\_loki\_only\_checks\_overlap\_before\_compute\_and\_closes\_pg<br>L395–404 | Đầu vào/fixture: bundle, train\_log.<br>pg = Postgres() (L396)<br>pg.overlap = (1, BASE, BASE) (L397)<br>pipeline.run\_bgl\_pipeline(log\_path=train\_log, bundle=bundle, push\_to\_loki=True, loki\_client=Loki(pg.events)) (L401) | pytest.raises(pipeline.TimeOverlapError) (L400)<br>connect.assert\_called\_once\_with() (L402)<br>extract.assert\_not\_called() (L403)<br>pg.events == \['check', 'close'\] (L404) |
| **BGL\_PIPELINE-18**<br>test\_offline\_modes\_and\_loki\_validation\_do\_not\_open\_pg<br>L407–420 | Đầu vào/fixture: bundle, train\_log, caplog.<br>pipeline.run\_bgl\_pipeline(lines\_df=df, bundle=bundle, check\_overlap=1) (L411)<br>pipeline.run\_bgl\_pipeline(lines\_df=df.assign(line\_no=-1), bundle=bundle, push\_to\_loki=True, write\_pg=True) (L413) | pytest.raises(ValueError, match='check\_overlap') (L410)<br>pytest.raises(ValueError, match='line\_no') (L412)<br>not pipeline.run\_bgl\_pipeline(lines\_df=df, bundle=bundle).overlap\_checked (L414)<br>connect.assert\_not\_called() (L418)<br>not summary.overlap\_checked and loki.events == \['push', 'flush'\] (L419)<br>+ 1 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-19**<br>test\_compute\_failure\_precedes\_write\_transaction\_and\_loki<br>L424–432 | Đầu vào/fixture: stage, bundle, train\_log.<br>Tham số 'stage': 3 bộ; \['extract\_windows', 'detect', 'windows\_df\_to\_db\_rows'\]<br>pg = Postgres() (L425)<br>pg.autocommit = True (L426) | pytest.raises(ValueError, match=stage) (L429)<br>pg.events == \['check'\] (L432) |
| **BGL\_PIPELINE-20**<br>test\_failure\_after\_commit\_reports\_completed\_writes<br>L436–454 | Đầu vào/fixture: stage, pushed, flushed, bundle, train\_log, tmp\_path.<br>Tham số 'stage,pushed,flushed': 3 bộ; \[('push', 1, False), ('flush', 2, False), ('export', 2, True)\]<br>pg = Postgres() (L437)<br>loki = Loki(pg.events) (L438) | pytest.raises(RuntimeError) (L446)<br>'commit' in pg.events and 'rollback' not in pg.events (L450)<br>isinstance(caught.value.\_\_cause\_\_, OSError) (L451)<br>detail in str(caught.value) (L454) |
| **BGL\_PIPELINE-21**<br>test\_replay\_checks\_stored\_windows\_and\_incidents\_before\_writing<br>L458–493 | Đầu vào/fixture: conflict, bundle, tmp\_path.<br>Tham số 'conflict': 4 bộ; \[None, 'counts', 'split', 'shift'\]<br>path.write\_text(line(20, fatal=True) + line(310, fatal=True)) (L460)<br>pipeline.run\_bgl\_pipeline(log\_path=path, bundle=bundle, pg\_conn=original, write\_pg=True, include\_ground\_truth=True) (L462) | (meta\['first\_ts\_epoch'\], meta\['last\_ts\_epoch'\]) == (BASE, BASE + 300) (L465)<br>pytest.raises(pipeline.PartialReplayError) (L477)<br>BASE in error.mismatched\_epochs (L481)<br>stored\_id in error.split\_alert\_ids (L483)<br>stored\_id in error.shifted\_alert\_ids (L485)<br>pg.events == \['check'\] and (not pg.windows) and (not pg.alerts) (L486)<br>+ 5 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-22**<br>test\_cli\_help\_explains\_safe\_replay\_and\_boundaries<br>L496–504 | Đầu vào/fixture: capsys.<br>main(\['run', '--help'\]) (L500)<br>help\_text = ' '.join(capsys.readouterr().out.split()) (L502) | pytest.raises(SystemExit) (L499)<br>exit\_info.value.code == 0 (L501)<br>term in help\_text (L504) |
| **BGL\_PIPELINE-23**<br>test\_build\_streams\_with\_index\_column\_collision<br>L533–534 | Đầu vào/fixture: indexed\_loki\_lines.<br>\_assert\_indexed\_loki\_streams(build\_streams(indexed\_loki\_lines)) (L534) | \_assert\_indexed\_loki\_streams(build\_streams(indexed\_loki\_lines)) (L534) |
| **BGL\_PIPELINE-24**<br>test\_pipeline\_with\_index\_column\_collision<br>L537–554 | Đầu vào/fixture: indexed\_loki\_lines, bundle.<br>pg = Postgres() (L540)<br>result = pipeline.run\_bgl\_pipeline(lines\_df=indexed\_loki\_lines, bundle=bundle, write\_pg=True, pg\_conn=pg, push\_to\_loki=True, loki\_client=cl… (L543)<br>\_assert\_indexed\_loki\_streams(push.kwargs\['json'\]\['streams'\]) (L554) | pg.events == \['check', 'windows', 'alerts', 'commit'\] (L548)<br>result.n\_pg\_windows\_upserted == len(pg.windows) == 2 (L549)<br>(result.n\_loki\_pushed, result.n\_loki\_batches, result.loki\_flushed) == (4, 1, True) (L550)<br>push.args == ('http://loki/loki/api/v1/push',) (L552)<br>flush.args == ('http://loki/flush',) (L553) |
| **BGL\_PIPELINE-25**<br>test\_disabled\_overlap\_warns\_for\_pg\_but\_not\_offline<br>L558–573 | Đầu vào/fixture: write\_pg, bundle, train\_log, caplog.<br>Tham số 'write\_pg': 2 bộ; \[True, False\]<br>pg = Postgres() (L559)<br>summary = pipeline.run\_bgl\_pipeline(log\_path=train\_log, start\_line=10, max\_lines=1, bundle=bundle, pg\_conn=pg if write\_pg else None, write\_… (L561) | check.assert\_not\_called() (L565)<br>summary.overlap\_checked is False (L566)<br>len(warnings) == 1 and 'write\_pg=True, push\_to\_loki=False' in warnings\[0\] (L569)<br>pg.events == \['windows', 'alerts', 'commit'\] (L570)<br>summary.n\_pg\_windows\_upserted == len(pg.windows) == 1 (L571)<br>not warnings (L573) |
| **BGL\_PIPELINE-26**<br>test\_post\_commit\_loki\_failure\_exposes\_summary<br>L577–602 | Đầu vào/fixture: stage, pushed, bundle, train\_log.<br>Tham số 'stage,pushed': 2 bộ; \[('push', 1), ('flush', 2)\]<br>pg = Postgres() (L578)<br>loki = Loki(pg.events) (L579)<br>pipeline.run\_bgl\_pipeline(log\_path=train\_log, start\_line=10, max\_lines=2, bundle=bundle, write\_pg=True, pg\_conn=pg, push\_to\_loki=True, loki… (L583) | pytest.raises(pipeline.PipelineExecutionError) (L582)<br>isinstance(error, RuntimeError) (L588)<br>error.\_\_cause\_\_ is failure (L589)<br>'commit' in pg.events and 'rollback' not in pg.events (L590)<br>isinstance(summary, pipeline.PipelineRunSummary) (L592)<br>summary.n\_pg\_windows\_upserted == len(pg.windows) == 2 (L593)<br>+ 6 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-27**<br>test\_cli\_help\_explains\_postgresql\_only\_overlap\_guard<br>L605–613 | Đầu vào/fixture: capsys.<br>main(\['run', '--help'\]) (L609)<br>help\_text = ' '.join(capsys.readouterr().out.split()) (L611) | pytest.raises(SystemExit) (L608)<br>exit\_info.value.code == 0 (L610)<br>'overlap guard only checks PostgreSQL public.log\_windows' in help\_text (L612)<br>'cannot detect logs already present in Loki' in help\_text (L613) |
| **BGL\_PIPELINE-28**<br>test\_loki\_skip\_pushed\_resumes\_sorted\_quarantined\_batch<br>L616–651 | Đầu vào/fixture: bundle, tmp\_path.<br>log.write\_text(line(0) + line(310, fatal=True) + 'bad\\n' + line(20) + line(10) + 'malformed\\n' + line(20) + line(300) + line(1), encoding='… (L618)<br>pipeline.run\_bgl\_pipeline(\*\*batch, write\_pg=True, pg\_conn=pg, loki\_client=loki, quarantine\_path=tmp\_path / 'first.bad') (L634) | pytest.raises(pipeline.PipelineExecutionError, match='second push rejected') (L633)<br>pg.events == \['check', 'windows', 'alerts', 'commit', 'push'\] (L638)<br>(first.n\_lines\_parsed, first.n\_lines\_quarantined, first.n\_loki\_pushed) == (5, 2, 2) (L639)<br>not first.loki\_flushed (L640)<br>+ 3 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-29**<br>test\_loki\_skip\_pushed\_retries\_flush\_only<br>L654–663 | Đầu vào/fixture: bundle, train\_log.<br>loki = Loki(\[\]) (L655)<br>summary = pipeline.run\_bgl\_pipeline(log\_path=train\_log, max\_lines=3, bundle=bundle, push\_to\_loki=True, check\_overlap=False, loki\_client=lok… (L656) | loki.events == \['flush'\] (L660)<br>summary.n\_lines\_parsed == 3 (L661)<br>summary.n\_loki\_pushed == summary.n\_loki\_batches == 0 (L662)<br>summary.loki\_flushed is True (L663) |
| **BGL\_PIPELINE-30**<br>test\_loki\_skip\_pushed\_rejects\_invalid\_counts\_before\_load<br>L667–671 | Đầu vào/fixture: invalid.<br>Tham số 'invalid': 4 bộ; \[-1, True, 1.0, '1'\]<br>pipeline.run\_bgl\_pipeline(log\_path='unused.log', push\_to\_loki=True, loki\_skip\_pushed=invalid) (L670) | pytest.raises(ValueError, match='loki\_skip\_pushed') (L669)<br>load.assert\_not\_called() (L671) |
| **BGL\_PIPELINE-31**<br>test\_loki\_skip\_pushed\_requires\_loki\_only\_before\_load<br>L678–682 | Đầu vào/fixture: options, reason.<br>Tham số 'options,reason': 2 bộ; \[({}, 'requires push\_to\_loki=True'), ({'push\_to\_loki': True, 'write\_pg': True}, 'cannot be combined…<br>pipeline.run\_bgl\_pipeline(log\_path='unused.log', loki\_skip\_pushed=1, \*\*options) (L681) | pytest.raises(ValueError, match=f'loki\_skip\_pushed {reason}') (L680)<br>load.assert\_not\_called() (L682) |
| **BGL\_PIPELINE-32**<br>test\_loki\_skip\_pushed\_exceeding\_parsed\_count\_precedes\_io<br>L686–697 | Đầu vào/fixture: bundle, tmp\_path, content, parsed.<br>Tham số 'content,parsed': 2 bộ; \[('', 0), ('bad\\n' + line(20), 1)\]<br>log.write\_text(content, encoding='utf-8') (L688)<br>loki = Loki(\[\]) (L689) | pytest.raises(ValueError) (L691)<br>connect.assert\_not\_called() (L695)<br>str(caught.value) == f'loki\_skip\_pushed ({parsed + 1}) exceeds parsed line count ({parsed})' (L696)<br>not loki.events (L697) |
| **BGL\_PIPELINE-33**<br>test\_cli\_help\_explains\_loki\_skip\_pushed<br>L700–709 | Đầu vào/fixture: capsys.<br>main(\['run', '--help'\]) (L704)<br>help\_text = ' '.join(capsys.readouterr().out.split()) (L706) | pytest.raises(SystemExit) (L703)<br>exit\_info.value.code == 0 (L705)<br>'--loki-skip-pushed' in help\_text (L707)<br>'Skip the first N parsed lines AFTER sorting by (ts\_epoch, line\_no)' in help\_text (L708)<br>'Requires --push-loki and cannot be combined with --write-pg.' in help\_text (L709) |
| **BGL\_PIPELINE-34**<br>test\_preflight\_precedes\_all\_outputs<br>L714–745 | Đầu vào/fixture: case, content, bundle, tmp\_path.<br>Tham số 'content': 2 bộ; \['', 'bad line\\n' + line(0, fatal=True)\]<br>Tham số 'case': 3 bộ; \['missing-rule', 'drift', 'legacy'\]<br>log.write\_text(content, encoding='utf-8') (L718)<br>manifest = Path(bundle.save(directory)\['bundle\_manifest'\]) (L720) | pytest.raises(error, match=reason) (L736)<br>not quarantine.exists() (L742)<br>pg.events == \[\] (L743)<br>loki.batches == \[\] (L744)<br>not out.exists() (L745) |
| **BGL\_PIPELINE-35**<br>test\_cli\_strict\_config\_fit\_run\_and\_drift<br>L748–766 | Đầu vào/fixture: train\_log, tmp\_path, capsys.<br>config.write\_bytes(rule + b'alert\_engine: {dedup\_window\_minutes: 20}\\n') (L753)<br>capsys.readouterr() (L758)<br>config.write\_bytes(rule + b'alert\_engine: {dedup\_window\_minutes: 0}\\n') (L762) | main(\['fit-bundle', '--log', str(train\_log), \*options\]) == 0 (L756)<br>pipeline.BGLModelBundle.load(directory).dedup\_window\_minutes == 20 (L757)<br>main(args) == 0 (L760)<br>json.loads(capsys.readouterr().out)\['counts\_by\_detector'\]\['Rule\_FATAL'\] == 1 (L761)<br>main(\[\*args, '--quarantine', str(quarantine), '--out-alerts-json', str(out)\]) == 1 (L764)<br>+ 2 điều kiện khác trong thân hàm. |
| **BGL\_PIPELINE-36**<br>test\_run\_rejects\_non\_bool\_strict\_config\_before\_load<br>L770–774 | Đầu vào/fixture: invalid.<br>Tham số 'invalid': 2 bộ; \[1, 'yes'\]<br>pipeline.run\_bgl\_pipeline(log\_path='unused.log', strict\_config=invalid) (L773) | pytest.raises(ValueError, match='strict\_config must be a bool') (L772)<br>load.assert\_not\_called() (L774) |
| **BGL\_PIPELINE-37**<br>test\_run\_reads\_detection\_config\_once<br>L778–785 | Đầu vào/fixture: strict, bundle, train\_log, tmp\_path.<br>Tham số 'strict': 2 bộ; \[False, True\]<br>directory = tmp\_path / 'models' (L779)<br>bundle.save(directory) (L780)<br>result = pipeline.run\_bgl\_pipeline(log\_path=train\_log, bundle\_dir=directory, strict\_config=strict) (L782) | result.counts\_by\_detector\['Rule\_FATAL'\] == 1 (L783)<br>list(result.timings\_sec)\[:3\] == \['load\_bundle', 'preflight\_config', 'parse'\] (L784)<br>len(\[c for c in spy.call\_args\_list if str(c.args\[0\]).endswith('detection.yaml')\]) == 1 (L785) |
| **BGL\_PIPELINE-38**<br>test\_strict\_missing\_fitted\_rule\_preserves\_outputs<br>L791–822 | Đầu vào/fixture: content, explicit, train\_log, tmp\_path, monkeypatch.<br>Tham số 'explicit': 2 bộ; \[False, True\]<br>Tham số 'content': 3 bộ; \['', line(0, fatal=True), 'bad line\\n' + line(0, fatal=True)\]<br>config.write\_bytes(b'alert\_engine: {dedup\_window\_minutes: 7}\\n') (L795) | bundle.detection\_config\_sha256 == hashlib.sha256(config.read\_bytes()).hexdigest() (L799)<br>pytest.raises(pipeline.ConfigDriftError, match='rule') (L807)<br>quarantine.read\_text(encoding='utf-8') == 'sentinel-quarantine' (L813)<br>out.read\_text(encoding='utf-8') == '{"sentinel": true}' (L814)<br>pg.events == \[\] (L815)<br>loki.batches == \[\] (L816)<br>+ 3 điều kiện khác trong thân hàm. |

#### A.4.4 test_detector_bridge.py

11 hàm. Chuyển raw detector thành alerts, validate, evidence và dedup. Truy vết cấp file: FR-03; FR-04.01–04.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_detector_bridge.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **DETECTOR\_BRIDGE-01**<br>test\_detect\_rejects\_invalid\_second\_raw\_alert\_before\_merge<br>L98–113 | Đầu vào/fixture: adjacent\_fatal\_windows, schema.<br>Tham số 'schema': 2 bộ; \['Evidence Schema', 'Alert Schema'\]<br>alerts = super().from\_detector\_predictions(\*args, \*\*kwargs) (L101)<br>pipeline = DetectorAlertPipeline(bundle, factory=CorruptingFactory()) (L111)<br>pipeline.detect(windows) (L113) | \[a.ts\_epoch for a in alerts\] == \[BASE\_EPOCH, BASE\_EPOCH + 300\] (L103)<br>pytest.raises(ValueError, match=f'\\\\(raw\\\\).\*{schema}') (L112) |
| **DETECTOR\_BRIDGE-02**<br>test\_detect\_rejects\_corruption\_after\_merge<br>L116–128 | Đầu vào/fixture: adjacent\_fatal\_windows.<br>merged = super().deduplicate(alerts, \*\*kwargs) (L119)<br>pipeline = DetectorAlertPipeline(bundle, deduplicator=CorruptingDeduplicator()) (L126)<br>pipeline.detect(windows) (L128) | fatal.evidence\['deduplication'\]\['occurrence\_count'\] == 2 (L121)<br>pytest.raises(ValueError, match='\\\\(deduped\\\\).\*Alert Schema') (L127) |
| **DETECTOR\_BRIDGE-03**<br>test\_classify\_if\_alert\_type\_cases<br>L131–165 | classify\_if\_alert\_type({'top\_features': \[{'name': 'f\_tpl\_12'}\]}) (L132)<br>classify\_if\_alert\_type({'top\_features': \[{'name': 'f\_n\_new\_tpl\_lines'}\]}) (L133) | classify\_if\_alert\_type({'top\_features': \[{'name': 'f\_tpl\_12'}\]}) == 'IF\_TEMPLATE\_DRIFT' (L132)<br>classify\_if\_alert\_type({'top\_features': \[{'name': 'f\_n\_new\_tpl\_lines'}\]}) == 'IF\_TEMPLATE\_DRIFT' (L133)<br>classify\_if\_alert\_type({'top\_features': \[{'name': 'f\_n\_rare\_tpl\_lines'}\]}) == 'IF\_TEMPLATE\_DRIFT' (L134)<br>+ 6 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-04**<br>test\_all\_five\_detectors\_fire\_and\_validate\_contracts<br>L168–218 | \_append\_burst(rows, t0, 40, sev='FATAL', comp='KERNEL', msg\_prefix='scheduled periodic health check passed code') (L177)<br>ok\_a, err\_a = validate\_alert(alert) (L213)<br>ok\_e, err\_e = validate\_evidence(alert.evidence) (L214) | result.counts\_by\_detector\[det\_name\] &gt;= 1 (L196)<br>pb\_map\['RULE\_FATAL\_LOG'\] == 'PB-001' (L199)<br>pb\_map\['ZSCORE\_LOG\_VOLUME'\] == 'PB-002' (L200)<br>pb\_map\['NEW\_TEMPLATE'\] == 'PB-003' (L201)<br>pb\_map\['RARE\_TEMPLATE\_BURST'\] == 'PB-003' (L202)<br>any((a.detector == 'Isolation\_Forest' for a in w1\_alerts)) (L206)<br>alert.severity == 'CRITICAL' (L208)<br>+ 6 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-05**<br>test\_end\_to\_end\_if\_template\_drift\_classification<br>L221–255 | train\_df = \_make\_clean\_train\_df(n\_windows=120) (L222)<br>bundle = BGLModelBundle.fit\_from\_clean\_train(train\_df, if\_features=\['f\_n\_logs', 'f\_tpl\_1', 'f\_tpl\_2', 'f\_sev\_INFO'\]) (L223) | len(if\_alerts) == 1 (L253)<br>if\_alerts\[0\].alert\_type == 'IF\_TEMPLATE\_DRIFT' (L254)<br>if\_alerts\[0\].playbook\_id == 'PB-004' (L255) |
| **DETECTOR\_BRIDGE-06**<br>test\_cross\_detector\_three\_plus\_and\_storm\_dedup\_suppression<br>L258–313 | train\_df = \_make\_clean\_train\_df(n\_windows=20) (L259)<br>bundle = BGLModelBundle.fit\_from\_clean\_train(train\_df, min\_train\_rows=10) (L260)<br>rows\_storm.append({'ts\_epoch': t0 + k \* 300, 'node': 'R02-M1-N0', 'component': 'KERNEL', 'severity\_raw': 'FATAL', 'message': 'scheduled per… (L286) | len(res\_three.raw\_alerts) == 3 (L280)<br>all((a.severity == 'CRITICAL' for a in res\_three.deduped\_alerts)) (L281)<br>storm\_res.counts\_by\_detector\['Rule\_FATAL'\] == 4 (L306)<br>len(storm\_res.deduped\_alerts) == 1 (L307)<br>merged.severity == 'CRITICAL' (L309)<br>merged.evidence\['deduplication'\]\['occurrence\_count'\] == 4 (L310)<br>+ 3 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-07**<br>test\_empty\_windows\_all\_empty\_and\_set\_a\_only\_fallback<br>L316–467 | pipeline.detect(zero\_win.drop(columns=\['ts\_epoch'\])) (L347)<br>pipeline.detect(bad\_ts\_bool) (L352)<br>pipeline.detect(bad\_ts\_neg) (L357) | res\_empty.raw\_alerts == \[\] (L324)<br>res\_empty.deduped\_alerts == \[\] (L325)<br>res\_empty.flagged\_window\_epochs == frozenset() (L326)<br>res\_zero.raw\_alerts == \[\] (L334)<br>res\_zero.deduped\_alerts == \[\] (L335)<br>res\_a.counts\_by\_detector\['Rule\_FATAL'\] == 1 (L342)<br>res\_a.counts\_by\_detector\['Rule\_NewTemplate'\] == 0 (L343)<br>+ 23 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-08**<br>test\_prev\_next\_window\_alert\_uses\_timestamp\_adjacency<br>L470–513 | \_append\_burst(gap\_rows, t0, 40, sev='FATAL', comp='KERNEL', msg\_prefix='scheduled periodic health check passed code') (L478)<br>\_append\_burst(gap\_rows, t0 + 3600, 40, sev='FATAL', comp='KERNEL', msg\_prefix='scheduled periodic health check passed code') (L479) | len(det\_alerts) == 2 (L490)<br>alert.evidence\['context'\]\['prev\_window\_alert'\] is False (L492)<br>alert.evidence\['context'\]\['next\_window\_alert'\] is False (L493)<br>set(by\_ts) == {t0, t0 + 300} (L509)<br>by\_ts\[t0\].evidence\['context'\]\['prev\_window\_alert'\] is False (L510)<br>by\_ts\[t0\].evidence\['context'\]\['next\_window\_alert'\] is True (L511)<br>+ 2 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-09**<br>test\_count\_normalization\_serialization\_guards\_and\_thread\_safety<br>L516–597 | pipeline.detect(bad\_win) (L544)<br>pipeline.detect(bad\_neg\_alert) (L550)<br>pipeline.detect(dup\_win) (L571) | pytest.raises(ValueError, match=col) (L543)<br>pytest.raises(ValueError, match='f\_n\_logs') (L549)<br>norm\_res.counts\_by\_detector\['Rule\_FATAL'\] == 1 (L558)<br>fatal\_alert.evidence\['window'\]\['total\_logs'\] == 10 (L560)<br>type(fatal\_alert.evidence\['features'\]\['f\_n\_logs'\]) is int (L561)<br>fatal\_alert.evidence\['features'\]\['f\_n\_logs'\] == 10 (L562)<br>+ 10 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-10**<br>test\_evidence\_preserves\_int\_counts\_when\_dataframe\_has\_float\_column<br>L600–620 | train\_df = \_make\_clean\_train\_df(n\_windows=80) (L601)<br>bundle = BGLModelBundle.fit\_from\_clean\_train(train\_df) (L602)<br>\_append\_burst(rows, t0, 40, sev='FATAL', comp='KERNEL', msg\_prefix='scheduled periodic health check passed code') (L607) | all((dt.kind in ('i', 'u', 'f') for dt in win\_df.dtypes)) (L610)<br>win\_df.iloc\[0\]\['f\_n\_logs'\].dtype == pd.Series(\[1.5\]).dtype (L611)<br>res.counts\_by\_detector\['Rule\_FATAL'\] &gt;= 1 (L614)<br>res.counts\_by\_detector\['Isolation\_Forest'\] &gt;= 1 (L615)<br>type(alert.evidence\['features'\]\['f\_n\_logs'\]) is int (L617)<br>+ 3 điều kiện khác trong thân hàm. |
| **DETECTOR\_BRIDGE-11**<br>test\_zscore\_alert\_type\_mapping\_and\_if\_top\_k\_timedelta\_guard<br>L623–687 | Đầu vào/fixture: tmp\_path.<br>unsup\_yaml.write\_text(yaml.safe\_dump(unsup\_cfg), encoding='utf-8') (L649)<br>DetectorAlertPipeline(unsup\_bundle, detection\_config\_path=unsup\_yaml) (L652)<br>pipeline.detect(df\_in) (L664) | len(z\_alerts) == 1 (L642)<br>z\_alerts\[0\].alert\_type == 'ZSCORE\_LOG\_VOLUME' (L643)<br>z\_alerts\[0\].playbook\_id == 'PB-002' (L644)<br>pytest.raises(ValueError, match=bad\_z\_col) (L651)<br>pytest.raises(ValueError, match=expected) (L663)<br>pytest.raises(ValueError, match='y') (L671)<br>pytest.raises(ValueError, match='y') (L679)<br>+ 1 điều kiện khác trong thân hàm. |

### A.5. Alert Engine, severity, dedup và playbook

#### A.5.1 test_alert_factory.py

12 hàm. Schema 16 trường, UUID, validation, evidence. Truy vết cấp file: FR-04.01–04.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_alert_factory.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ALERT\_FACTORY-01**<br>test\_create\_alert\_has\_exact\_16\_schema\_fields<br>L83–121 | Đầu vào/fixture: factory.<br>alert = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='Isolation\_Forest', alert\_type='IF\_MULTIVARIATE', score=0.892, thr… (L84)<br>is\_valid, errors = validate\_alert(data) (L104)<br>parsed = json.loads(alert.to\_json()) (L115) | tuple(data.keys()) == ALERT\_SCHEMA\_FIELDS (L101)<br>len(data) == 16 (L102)<br>is\_valid (L105)<br>data\['ts\_utc'\] == '2005-06-14T16:05:00Z' (L108)<br>data\['severity'\] == 'CRITICAL' (L109)<br>data\['severity\_score'\] == 4 (L110)<br>data\['playbook\_id'\] == 'PB-004' (L111)<br>data\['dedup\_key'\] == 'bgl:Isolation\_Forest:IF\_MULTIVARIATE' (L112)<br>+ 4 điều kiện khác trong thân hàm. |
| **ALERT\_FACTORY-02**<br>test\_playbook\_auto\_mapping\_for\_all\_detectors<br>L124–146 | Đầu vào/fixture: factory.<br>cases = \[('RULE\_FATAL\_LOG', 'PB-001'), ('RULE\_ERROR\_SPIKE', 'PB-001'), ('ZSCORE\_LOG\_VOLUME', 'PB-002'), ('ZSCORE\_SEVERITY\_SPIKE', 'PB-002')… (L125)<br>a = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='TestDetector', alert\_type=atype, score=4.0, threshold=3.0) (L136) | a.playbook\_id == expected\_pb (L144)<br>ok (L146) |
| **ALERT\_FACTORY-03**<br>test\_from\_detector\_predictions\_batch\_conversion<br>L149–181 | Đầu vào/fixture: factory, sample\_windows\_df.<br>y\_pred = np.array(\[0, 1, 1\]) (L150)<br>scores = np.array(\[0.5, 6.4, 3.8\]) (L151)<br>ok, errs = validate\_alert(a) (L176) | len(alerts) == 2 (L163)<br>alerts\[0\].ts\_epoch == 1118765100 (L164)<br>alerts\[0\].severity == 'HIGH' (L165)<br>alerts\[0\].evidence\['context'\]\['prev\_window\_alert'\] is False (L166)<br>alerts\[0\].evidence\['context'\]\['next\_window\_alert'\] is True (L167)<br>'total\_alerts\_gt' not in alerts\[0\].evidence\['window'\] (L168)<br>alerts\[1\].ts\_epoch == 1118765400 (L170)<br>+ 6 điều kiện khác trong thân hàm. |
| **ALERT\_FACTORY-04**<br>test\_from\_detector\_predictions\_length\_mismatch\_raises<br>L184–193 | Đầu vào/fixture: factory, sample\_windows\_df.<br>factory.from\_detector\_predictions(windows\_df=sample\_windows\_df, y\_pred=\[0, 1\], scores=\[0.1, 0.9\], detector='Rule\_FATAL', alert\_type='RULE\_F… (L186) | pytest.raises(ValueError) (L185) |
| **ALERT\_FACTORY-05**<br>test\_validate\_alert\_detects\_schema\_violations<br>L196–223 | Đầu vào/fixture: factory.<br>valid = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=1.0, threshold=0.… (L197)<br>ok1, errs1 = validate\_alert(bad1) (L208)<br>ok2, errs2 = validate\_alert(bad2) (L214) | not ok1 (L209)<br>any(('severity\_score' in e for e in errs1)) (L210)<br>not ok2 (L215)<br>any(('dedup\_key' in e for e in errs2)) (L216)<br>not ok3 (L222)<br>any(('evidence' in e for e in errs3)) (L223) |
| **ALERT\_FACTORY-06**<br>test\_helpers\_epoch\_and\_dedup\_key<br>L226–245 | rec = AlertRecord.from\_dict(AlertFactory().create\_alert(ts\_epoch=1118765100, source='openssh', detector='Rule\_SSH', alert\_type='RULE\_ERROR\_… (L232) | epoch\_to\_iso\_utc(1117869872) == '2005-06-04T07:24:32Z' (L227)<br>build\_dedup\_key('bgl', 'Rule\_FATAL', 'RULE\_FATAL\_LOG') == 'bgl:Rule\_FATAL:RULE\_FATAL\_LOG' (L228)<br>rec.source == 'openssh' (L244)<br>rec.severity == 'HIGH' (L245) |
| **ALERT\_FACTORY-07**<br>test\_title\_uses\_gte\_operator\_at\_threshold\_for\_rules\_and\_if<br>L258–271 | Đầu vào/fixture: factory, detector, alert\_type, score, threshold, expected\_cmp, forbidden\_cmp.<br>Tham số ('detector', 'alert\_type', 'score', 'threshold', 'expected\_cmp', 'forbidden\_cmp'): 5 bộ; \[('Rule\_FATAL', 'RULE\_FATAL\_LOG', 1.0, 1.0, '(1.00 &gt;= 1.00)', '(1.00 &gt; 1.00)'), ('Rule\_NewTemplate'…<br>alert = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector=detector, alert\_type=alert\_type, score=score, threshold=threshold) (L261) | expected\_cmp in alert.title (L269)<br>forbidden\_cmp not in alert.title (L270)<br>alert.title.endswith(')') (L271) |
| **ALERT\_FACTORY-08**<br>test\_title\_uses\_gte\_operator\_above\_threshold\_and\_from\_predictions<br>L274–307 | Đầu vào/fixture: factory.<br>above = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=5.0, threshold=1.… (L275)<br>df = pd.DataFrame({'ts\_epoch': \[1118765100\], 'f\_n\_logs': \[20\], 'f\_n\_nodes': \[1\], feat\_col: \[int(threshold)\]}) (L290) | '(5.00 &gt;= 1.00)' in above.title (L283)<br>len(alerts) == 1 (L306)<br>f'({threshold:.2f} &gt;= {threshold:.2f})' in alerts\[0\].title (L307) |
| **ALERT\_FACTORY-09**<br>test\_title\_operator\_for\_zscore\_strict\_and\_rounded\_tie<br>L310–330 | Đầu vào/fixture: factory.<br>strict = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='ZScore\_LogVolume', alert\_type='ZSCORE\_LOG\_VOLUME', score=6.4, th… (L311) | '(6.40 &gt; 3.00)' in strict.title (L319)<br>'(3.00 &gt;= 3.00)' in rounded\_tie.title (L329)<br>'(3.00 &gt; 3.00)' not in rounded\_tie.title (L330) |
| **ALERT\_FACTORY-10**<br>test\_dedup\_peak\_score\_update\_preserves\_gte\_title<br>L333–357 | Đầu vào/fixture: factory.<br>a1 = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=1.0, threshold=1.0, … (L336) | len(incidents) == 1 (L355)<br>'(5.00 &gt;= 1.00)' in incidents\[0\].title (L356)<br>'\[peak=' not in incidents\[0\].title (L357) |
| **ALERT\_FACTORY-11**<br>test\_title\_uses\_gte\_operator\_above\_threshold\_for\_gte\_types<br>L367–380 | Đầu vào/fixture: factory, detector, alert\_type, score, threshold, expected\_cmp, forbidden\_cmp.<br>Tham số ('detector', 'alert\_type', 'score', 'threshold', 'expected\_cmp', 'forbidden\_cmp'): 2 bộ; \[('Rule\_NewTemplate', 'NEW\_TEMPLATE', 3.0, 1.0, '(3.00 &gt;= 1.00)', '(3.00 &gt; 1.00)'), ('Rule\_RareTemp…<br>alert = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector=detector, alert\_type=alert\_type, score=score, threshold=threshold) (L370) | expected\_cmp in alert.title (L378)<br>forbidden\_cmp not in alert.title (L379)<br>alert.title.endswith(')') (L380) |
| **ALERT\_FACTORY-12**<br>test\_title\_uses\_gt\_operator\_above\_threshold\_for\_if\_types<br>L391–404 | Đầu vào/fixture: factory, detector, alert\_type, score, threshold, expected\_cmp, forbidden\_cmp.<br>Tham số ('detector', 'alert\_type', 'score', 'threshold', 'expected\_cmp', 'forbidden\_cmp'): 3 bộ; \[('Isolation\_Forest', 'IF\_MULTIVARIATE', 0.892, 0.634, '(0.89 &gt; 0.63)', '(0.89 &gt;= 0.63)'), ('Isolat…<br>alert = factory.create\_alert(ts\_epoch=1118765100, source='bgl', detector=detector, alert\_type=alert\_type, score=score, threshold=threshold) (L394) | expected\_cmp in alert.title (L402)<br>forbidden\_cmp not in alert.title (L403)<br>alert.title.endswith(')') (L404) |

#### A.5.2 test_evidence.py

9 hàm. Evidence JSON, baseline stats, loại ground truth. Truy vết cấp file: FR-04.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_evidence.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **EVIDENCE-01**<br>test\_compute\_train\_stats\_and\_build\_top\_features<br>L25–52 | train\_df = pd.DataFrame({'f\_n\_logs': \[100, 110, 90, 105, 95\], 'f\_n\_nodes': \[10, 12, 8, 11, 9\], 'f\_sev\_FATAL': \[0, 0, 0, 0, 0\], 'f\_sev\_ERROR… (L26)<br>stats = compute\_train\_feature\_stats(train\_df, cols) (L35)<br>top3 = build\_top\_features(window\_row, stats, top\_k=3) (L44) | len(top3) == 3 (L46)<br>top3\[0\]\['name'\] == 'f\_n\_logs' (L47)<br>top3\[0\]\['z'\] &gt; 0 (L48)<br>any((item\['name'\] == 'f\_n\_nodes' for item in top3)) (L49)<br>all((item\['name'\] != 'gt\_is\_alert' for item in top3)) (L50)<br>set(item.keys()) == {'name', 'value', 'train\_mean', 'train\_std', 'z'} (L52) |
| **EVIDENCE-02**<br>test\_build\_evidence\_and\_validate\_passes<br>L55–75 | ev = build\_evidence(ts\_epoch=1118765100, features={'f\_n\_logs': 16422, 'f\_sev\_FATAL': 16384, 'y': 1, 'gt\_alert\_lines': 16384}, method='isola… (L56)<br>ok, errors = validate\_evidence(ev) (L74) | 'y' not in ev\['features'\] (L71)<br>'gt\_alert\_lines' not in ev\['features'\] (L72)<br>ok (L75) |
| **EVIDENCE-03**<br>test\_validate\_evidence\_catches\_leakage\_and\_missing\_fields<br>L78–93 | bad\_ev = {'window': {'ts\_epoch': 1118765100, 'ts\_utc': '2005-06-14T16:05:00', 'duration\_sec': 300, 'total\_logs': 10}, 'features': {'f\_n\_log… (L79)<br>ok, errors = validate\_evidence(bad\_ev) (L89) | not ok (L90)<br>any(('ts\_utc' in e for e in errors)) (L91)<br>any(('gt\_is\_alert' in e for e in errors)) (L92)<br>any(('train\_mean' in e for e in errors)) (L93) |
| **EVIDENCE-04**<br>test\_alert\_factory\_output\_passes\_evidence\_validator<br>L96–107 | alert = AlertFactory().create\_alert(ts\_epoch=1118765100, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=76.0, thre… (L97)<br>ok, errors = validate\_evidence(alert.evidence) (L106) | ok (L107) |
| **EVIDENCE-05**<br>test\_top\_features\_filters\_label\_even\_when\_present\_in\_train\_stats<br>L110–119 | stats = {'f\_n\_logs': (100.0, 10.0), 'gt\_is\_alert': (0.0, 0.0), 'y': (0.0, 0.0)} (L111)<br>window = {'f\_n\_logs': 150.0, 'gt\_is\_alert': 1.0, 'y': 1.0} (L116)<br>top = build\_top\_features(window, stats, top\_k=3, use\_log1p=False) (L117) | \[item\['name'\] for item in top\] == \['f\_n\_logs'\] (L118)<br>top\[0\]\['z'\] == 5.0 (L119) |
| **EVIDENCE-06**<br>test\_validate\_evidence\_negative\_cases<br>L139–152 | Đầu vào/fixture: mutator, expected\_substr.<br>Tham số 'mutator,expected\_substr': 7 bộ; \[(lambda ev: ev\['window'\].\_\_setitem\_\_('ts\_utc', 'not-a-timestampZ'), 'ts\_utc'), (lambda ev: ev\['win…<br>ev = build\_evidence(ts\_epoch=1118765100, features={'f\_n\_logs': 100}, method='isolation\_forest', detector\_version='if\_v1', score=0.9, thresh… (L140) | not ok (L151)<br>any((expected\_substr in err for err in errors)) (L152) |
| **EVIDENCE-07**<br>test\_extra\_detector\_detail\_cannot\_override\_top\_features<br>L155–174 | ev = build\_evidence(ts\_epoch=1118765100, features={'f\_n\_logs': 100}, method='isolation\_forest', detector\_version='if\_v1', score=0.9, thresh… (L156)<br>ok, errors = validate\_evidence(ev) (L173) | ev\['detector\_detail'\]\['note'\] == 'ok' (L170)<br>'gt\_is\_alert' not in ev\['detector\_detail'\] (L171)<br>\[item\['name'\] for item in ev\['detector\_detail'\]\['top\_features'\]\] == \['f\_n\_logs'\] (L172)<br>ok (L174) |
| **EVIDENCE-08**<br>test\_constant\_train\_feature\_does\_not\_explode\_z\_with\_tiny\_std<br>L177–190 | train\_df = pd.DataFrame({'f\_sev\_other': \[0, 0, 0, 0\], 'f\_sev\_FATAL': \[0, 1, 0, 2\]}) (L179)<br>stats = compute\_train\_feature\_stats(train\_df, \['f\_sev\_other', 'f\_sev\_FATAL'\]) (L183)<br>top = build\_top\_features({'f\_sev\_other': 1, 'f\_sev\_FATAL': 50}, stats, top\_k=2) (L184) | top\[0\]\['name'\] == 'f\_sev\_FATAL' (L186)<br>top\[0\]\['z'\] &gt; 0 (L187)<br>other\_item\['z'\] == 0.0 (L189)<br>other\_item\['is\_constant\_break'\] is True (L190) |
| **EVIDENCE-09**<br>test\_build\_and\_validate\_evidence\_rejects\_python\_float\_nan\_and\_total\_alerts\_gt<br>L193–215 | ev = build\_evidence(ts\_epoch=1118765100, features={'f\_n\_logs': 10, 'f\_bad\_nan': float('nan'), 'f\_bad\_inf': float('inf')}, method='rule\_fata… (L194)<br>ok, errors = validate\_evidence(ev) (L206)<br>ok2, errors2 = validate\_evidence(ev) (L212) | ev\['features'\]\['f\_bad\_nan'\] == 0.0 (L203)<br>ev\['features'\]\['f\_bad\_inf'\] == 0.0 (L204)<br>'total\_alerts\_gt' not in ev\['window'\] (L205)<br>ok (L207)<br>not ok2 (L213)<br>any(('NaN/Inf' in e for e in errors2)) (L214)<br>any(('total\_alerts\_gt' in e for e in errors2)) (L215) |

#### A.5.3 test_evidence_regressions.py

3 hàm. Constant breaks, serialization và hồi quy evidence. Truy vết cấp file: FR-04.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_evidence_regressions.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **EVIDENCE\_REGRESSIONS-01**<br>test\_prediction\_alert\_preserves\_constant\_breaks\_and\_serializes\_clean\_features<br>L10–54 | window = {'ts\_epoch': 1118765100, 'f\_n\_logs': 18, 'f\_n\_nodes': 8, 'f\_n\_components': 4, 'f\_sev\_other': 1, 'f\_sev\_WARNING': float('nan'), 'f\_… (L11)<br>details = build\_feature\_deviation\_details(window, stats) (L29) | 'total\_alerts\_gt' not in evidence\['window'\] (L41)<br>'gt\_alert\_lines' not in evidence\['features'\] (L42)<br>evidence\['features'\]\[name\] == 0.0 (L44)<br>\[item\['name'\] for item in detector\_detail\['top\_features'\]\] == \['f\_n\_logs', 'f\_n\_nodes', 'f\_n\_components'\] (L46)<br>constant\_break\['name'\] == 'f\_sev\_other' (L50)<br>constant\_break\['z'\] == 0.0 (L51)<br>+ 3 điều kiện khác trong thân hàm. |
| **EVIDENCE\_REGRESSIONS-02**<br>test\_direct\_factory\_omits\_ground\_truth\_and\_normalizes\_numpy\_values<br>L57–71 | alert = AlertFactory().create\_alert(ts\_epoch=1118765100, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=1.0, thres… (L58) | 'total\_alerts\_gt' not in alert.evidence\['window'\] (L68)<br>alert.evidence\['window'\]\['total\_logs'\] == 0 (L69)<br>alert.evidence\['features'\] == {'f\_n\_logs': 0.0} (L70)<br>validate\_evidence(alert.evidence) == (True, \[\]) (L71) |
| **EVIDENCE\_REGRESSIONS-03**<br>test\_isolation\_forest\_evidence\_can\_report\_only\_constant\_breaks<br>L74–92 | details = build\_feature\_deviation\_details(features, {'f\_n\_logs': (0.0, 0.0)}) (L76)<br>evidence = build\_evidence(ts\_epoch=1118765100, features=features, method='isolation\_forest', detector\_version='if\_v1', score=0.9, threshold… (L77)<br>valid, errors = validate\_evidence(evidence) (L90) | evidence\['detector\_detail'\]\['top\_features'\] == \[\] (L86)<br>validate\_evidence(evidence) == (True, \[\]) (L87)<br>not valid (L91)<br>any(('constant\_break\_features\[0\]' in error for error in errors)) (L92) |

#### A.5.4 test_severity.py

10 hàm. Ánh xạ mức LOW–CRITICAL và escalation. Truy vết cấp file: FR-04.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_severity.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **SEVERITY-01**<br>test\_severity\_level\_enum\_values<br>L28–38 | SeverityLevel.from\_name('UNKNOWN') (L36)<br>SeverityLevel.from\_score(99) (L38) | int(SeverityLevel.LOW) == 1 (L29)<br>int(SeverityLevel.MEDIUM) == 2 (L30)<br>int(SeverityLevel.HIGH) == 3 (L31)<br>int(SeverityLevel.CRITICAL) == 4 (L32)<br>SeverityLevel.from\_name('high') == SeverityLevel.HIGH (L33)<br>SeverityLevel.from\_score(4) == SeverityLevel.CRITICAL (L34)<br>pytest.raises(ValueError) (L35)<br>pytest.raises(ValueError) (L37) |
| **SEVERITY-02**<br>test\_max\_severity<br>L41–44 | max\_severity(\['LOW', 'MEDIUM', 'HIGH'\]) (L42)<br>max\_severity(\['MEDIUM', 'CRITICAL', 'LOW'\]) (L43) | max\_severity(\['LOW', 'MEDIUM', 'HIGH'\]) == SeverityLevel.HIGH (L42)<br>max\_severity(\['MEDIUM', 'CRITICAL', 'LOW'\]) == SeverityLevel.CRITICAL (L43)<br>max\_severity(\[\]) == SeverityLevel.LOW (L44) |
| **SEVERITY-03**<br>test\_rule\_fatal\_mapping<br>L47–61 | Đầu vào/fixture: mapper.<br>d\_single = mapper.map\_severity('RULE\_FATAL\_LOG', score=1, threshold=0, features={'f\_sev\_FATAL': 1}) (L49)<br>d\_high = mapper.map\_severity('RULE\_FATAL\_LOG', score=150, threshold=0, features={'f\_sev\_FATAL': 150}) (L54) | d\_single.severity == 'MEDIUM' (L50)<br>d\_single.severity\_score == 2 (L51)<br>d\_high.severity == 'HIGH' (L55)<br>d\_high.severity\_score == 3 (L56)<br>d\_crit.severity == 'CRITICAL' (L60)<br>d\_crit.severity\_score == 4 (L61) |
| **SEVERITY-04**<br>test\_zscore\_mapping\_boundaries<br>L64–72 | Đầu vào/fixture: mapper.<br>mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=2.5, threshold=2.0) (L66)<br>mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=3.8, threshold=3.0) (L68) | mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=2.5, threshold=2.0).severity == 'LOW' (L66)<br>mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=3.8, threshold=3.0).severity == 'MEDIUM' (L68)<br>mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=6.2, threshold=3.0).severity == 'HIGH' (L70)<br>+ 1 điều kiện khác trong thân hàm. |
| **SEVERITY-05**<br>test\_isolation\_forest\_mapping<br>L75–84 | Đầu vào/fixture: mapper.<br>d\_if = mapper.map\_severity('IF\_MULTIVARIATE', score=0.75, threshold=0.634, features={'f\_sev\_FATAL': 0, 'f\_n\_logs': 200}) (L77) | d\_if.severity == 'HIGH' (L83)<br>d\_if.severity\_score == 3 (L84) |
| **SEVERITY-06**<br>test\_new\_template\_mapping<br>L87–93 | Đầu vào/fixture: mapper.<br>mapper.map\_severity('NEW\_TEMPLATE', score=3, features={'f\_n\_new\_tpl\_lines': 3}) (L89)<br>mapper.map\_severity('NEW\_TEMPLATE', score=20, features={'f\_n\_new\_tpl\_lines': 20}) (L91) | mapper.map\_severity('NEW\_TEMPLATE', score=3, features={'f\_n\_new\_tpl\_lines': 3}).severity == 'LOW' (L89)<br>mapper.map\_severity('NEW\_TEMPLATE', score=20, features={'f\_n\_new\_tpl\_lines': 20}).severity == 'MEDIUM' (L91)<br>mapper.map\_severity('NEW\_TEMPLATE', score=51, features={'f\_n\_new\_tpl\_lines': 51}).severity == 'HIGH' (L93) |
| **SEVERITY-07**<br>test\_rare\_template\_burst\_mapping<br>L96–99 | Đầu vào/fixture: mapper.<br>mapper.map\_severity('RARE\_TEMPLATE\_BURST', score=12, features={'f\_n\_rare\_tpl\_lines': 12}) (L97)<br>mapper.map\_severity('RARE\_TEMPLATE\_BURST', score=80, features={'f\_n\_rare\_tpl\_lines': 80}) (L98) | mapper.map\_severity('RARE\_TEMPLATE\_BURST', score=12, features={'f\_n\_rare\_tpl\_lines': 12}).severity == 'MEDIUM' (L97)<br>mapper.map\_severity('RARE\_TEMPLATE\_BURST', score=80, features={'f\_n\_rare\_tpl\_lines': 80}).severity == 'HIGH' (L98)<br>+ 1 điều kiện khác trong thân hàm. |
| **SEVERITY-08**<br>test\_escalation\_fatal\_plus\_isolation\_forest<br>L102–122 | Đầu vào/fixture: mapper.<br>d = mapper.map\_severity('IF\_MULTIVARIATE', score=0.892, threshold=0.634, features={'f\_sev\_FATAL': 5, 'f\_n\_logs': 500}) (L104)<br>d2 = mapper.map\_severity('RULE\_FATAL\_LOG', score=2, threshold=0, features={'f\_sev\_FATAL': 2}, concurrent\_alert\_types=\['IF\_MULTIVARIATE'\]) (L114) | d.severity == 'CRITICAL' (L110)<br>d.matched\_rule == 'ESCALATION\_FATAL\_PLUS\_IF' (L111)<br>d2.severity == 'CRITICAL' (L121)<br>d2.matched\_rule == 'ESCALATION\_FATAL\_PLUS\_IF' (L122) |
| **SEVERITY-09**<br>test\_escalation\_prolonged\_incident\_over\_10\_mins<br>L125–138 | Đầu vào/fixture: mapper.<br>d\_short = mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=3.5, threshold=3.0, incident\_duration\_sec=600) (L127)<br>d\_long = mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=3.5, threshold=3.0, incident\_duration\_sec=900) (L131) | d\_short.severity == 'MEDIUM' (L128)<br>d\_long.severity == 'CRITICAL' (L132)<br>d\_long.matched\_rule == 'ESCALATION\_PROLONGED\_INCIDENT' (L133)<br>d\_windows.severity == 'CRITICAL' (L137)<br>d\_windows.matched\_rule == 'ESCALATION\_PROLONGED\_INCIDENT' (L138) |
| **SEVERITY-10**<br>test\_escalation\_three\_concurrent\_detectors<br>L141–149 | Đầu vào/fixture: mapper.<br>d = mapper.map\_severity('ZSCORE\_LOG\_VOLUME', score=3.2, threshold=3.0, concurrent\_detectors=\['Rule\_FATAL', 'Baseline\_ZScore', 'Isolation\_Fo… (L142) | d.severity == 'CRITICAL' (L148)<br>d.matched\_rule == 'ESCALATION\_MULTI\_DETECTOR' (L149) |

#### A.5.5 test_dedup.py

9 hàm. Khóa nhóm, biên thời gian, peak, occurrence. Truy vết cấp file: FR-04.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_dedup.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **DEDUP-01**<br>test\_exact\_duplicate\_dedup\_key\_merged<br>L45–66 | Đầu vào/fixture: factory.<br>a1 = \_make\_alert(factory, ts\_epoch=ts, score=3.4) (L48)<br>result = dedup.deduplicate(\[a1, a2\]) (L52)<br>ok, errs = validate\_alert(merged) (L65) | len(result) == 1 (L54)<br>merged.score == pytest.approx(6.1) (L56)<br>merged.severity == 'HIGH' (L57)<br>merged.severity\_score == 3 (L58)<br>merged.evidence\['deduplication'\]\['occurrence\_count'\] == 1 (L59)<br>merged.evidence\['deduplication'\]\['exact\_duplicate\_count'\] == 1 (L60)<br>merged.evidence\['deduplication'\]\['duration\_sec'\] == 0 (L61)<br>+ 3 điều kiện khác trong thân hàm. |
| **DEDUP-02**<br>test\_sliding\_window\_merges\_consecutive\_storm\_and\_escalates<br>L69–110 | Đầu vào/fixture: factory.<br>alerts = \[\_make\_alert(factory, ts\_epoch=base\_ts + i \* 300, score=3.5 + i \* 0.2) for i in range(4)\] (L76)<br>result = dedup.deduplicate(alerts) (L82)<br>ok, errs = validate\_alert(inc) (L109) | len(result) == 1 (L84)<br>meta\['occurrence\_count'\] == 4 (L88)<br>meta\['first\_ts\_epoch'\] == base\_ts (L89)<br>meta\['last\_ts\_epoch'\] == base\_ts + 900 (L90)<br>meta\['duration\_sec'\] == 900 (L91)<br>len(meta\['merged\_alert\_ids'\]) == 3 (L92)<br>len(meta\['window\_timestamps'\]) == 4 (L93)<br>inc.score == pytest.approx(4.1) (L94)<br>inc.severity == 'CRITICAL' (L97)<br>+ 9 điều kiện khác trong thân hàm. |
| **DEDUP-03**<br>test\_gap\_exceeding\_window\_creates\_two\_separate\_incidents<br>L113–129 | Đầu vào/fixture: factory.<br>a1 = \_make\_alert(factory, ts\_epoch=base\_ts, score=3.5) (L116)<br>a2 = \_make\_alert(factory, ts\_epoch=base\_ts + 300, score=3.8) (L117)<br>result = dedup.deduplicate(\[a1, a2, a3\]) (L121) | len(result) == 2 (L123)<br>result\[0\].evidence\['deduplication'\]\['occurrence\_count'\] == 2 (L124)<br>result\[0\].evidence\['deduplication'\]\['duration\_sec'\] == 300 (L125)<br>result\[0\].severity == 'MEDIUM' (L126)<br>result\[1\].evidence\['deduplication'\]\['occurrence\_count'\] == 1 (L128)<br>result\[1\].ts\_epoch == base\_ts + 1500 (L129) |
| **DEDUP-04**<br>test\_different\_sources\_detectors\_or\_types\_not\_merged<br>L132–154 | Đầu vào/fixture: factory.<br>a\_bgl\_rule = \_make\_alert(factory, ts\_epoch=ts, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=2, threshold=0) (L135)<br>a\_bgl\_z = \_make\_alert(factory, ts\_epoch=ts, source='bgl', detector='Baseline\_ZScore', alert\_type='ZSCORE\_LOG\_VOLUME', score=4.0) (L138) | len(result) == 3 (L148)<br>keys == {('bgl', 'Rule\_FATAL', 'RULE\_FATAL\_LOG'), ('bgl', 'Baseline\_ZScore', 'ZSCORE\_LOG\_VOLUME'), ('openssh', 'Rule\_FATAL', 'RULE\_FATAL\_LOG')} (L150) |
| **DEDUP-05**<br>test\_out\_of\_order\_input\_handled\_consistently<br>L157–171 | Đầu vào/fixture: factory.<br>a1 = \_make\_alert(factory, ts\_epoch=base\_ts, score=3.2) (L160)<br>a2 = \_make\_alert(factory, ts\_epoch=base\_ts + 300, score=4.5) (L161)<br>result = dedup.deduplicate(\[a3, a1, a2\]) (L165) | len(result) == 1 (L167)<br>result\[0\].ts\_epoch == base\_ts (L168)<br>result\[0\].evidence\['deduplication'\]\['occurrence\_count'\] == 3 (L169)<br>result\[0\].evidence\['deduplication'\]\['duration\_sec'\] == 600 (L170)<br>result\[0\].score == pytest.approx(4.5) (L171) |
| **DEDUP-06**<br>test\_cross\_detector\_escalation\_fatal\_plus\_if\_same\_window<br>L174–206 | Đầu vào/fixture: factory.<br>a\_rule = \_make\_alert(factory, ts\_epoch=ts, detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=2.0, threshold=0.0, features={'f\_n\_log… (L177) | a\_rule.severity == 'MEDIUM' (L196)<br>a\_if.severity == 'HIGH' (L197)<br>len(result) == 2 (L202)<br>rec.severity == 'CRITICAL' (L204)<br>rec.severity\_score == 4 (L205)<br>len(rec.evidence\['context'\]\['corroborating\_detectors'\]) == 1 (L206) |
| **DEDUP-07**<br>test\_consolidate\_by\_window\_picks\_highest\_severity<br>L209–221 | Đầu vào/fixture: factory.<br>a\_low = \_make\_alert(factory, ts\_epoch=ts, detector='Baseline\_ZScore', alert\_type='ZSCORE\_LOG\_VOLUME', score=2.4, threshold=2.0) (L212)<br>a\_high = \_make\_alert(factory, ts\_epoch=ts, detector='Isolation\_Forest', alert\_type='IF\_MULTIVARIATE', score=0.81, threshold=0.63) (L213) | len(consolidated) == 1 (L218)<br>consolidated\[0\].detector == 'Isolation\_Forest' (L219)<br>consolidated\[0\].severity == 'HIGH' (L220)<br>len(consolidated\[0\].evidence\['context'\]\['consolidated\_alerts'\]) == 1 (L221) |
| **DEDUP-08**<br>test\_streaming\_process\_one\_and\_reset<br>L224–242 | Đầu vào/fixture: factory.<br>act1, \_ = dedup.process\_one(\_make\_alert(factory, ts\_epoch=base\_ts, score=3.4)) (L229)<br>act2, \_ = dedup.process\_one(\_make\_alert(factory, ts\_epoch=base\_ts, score=3.9)) (L230)<br>act3, \_ = dedup.process\_one(\_make\_alert(factory, ts\_epoch=base\_ts + 300, score=4.2)) (L231) | act1 == 'NEW' (L234)<br>act2 == 'MERGED\_EXACT' (L235)<br>act3 == 'MERGED\_WINDOW' (L236)<br>act4 == 'NEW' (L237)<br>len(dedup.flush()) == 2 (L238)<br>dedup.flush() == \[\] (L241)<br>dedup.get\_stats().input\_count == 0 (L242) |
| **DEDUP-09**<br>test\_empty\_input\_and\_invalid\_window\_mins<br>L245–252 | dedup = AlertDeduplicator(window\_mins=15) (L246)<br>AlertDeduplicator(window\_mins=-5) (L252) | dedup.deduplicate(\[\]) == \[\] (L247)<br>dedup.consolidate\_by\_window(\[\]) == \[\] (L248)<br>dedup.get\_stats().suppression\_rate == 0.0 (L249)<br>pytest.raises(ValueError) (L251) |

#### A.5.6 test_playbook_loader.py

11 hàm. Front matter, validation, lỗi file, cache. Truy vết cấp file: FR-04.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_playbook_loader.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **PLAYBOOK\_LOADER-01**<br>test\_parse\_and\_validate\_valid\_playbook<br>L77–90 | raw = \_build\_raw\_playbook() (L78)<br>pb = parse\_playbook\_markdown(raw, file\_path='PB-001\_fatal.md') (L79)<br>ok, errors = validate\_playbook(pb) (L80) | ok is True (L82)<br>errors == \[\] (L83)<br>pb.playbook\_id == 'PB-001' (L84)<br>pb.title == 'Xử lý log FATAL &amp; ERROR Spike' (L85)<br>pb.version == '1.0.0' (L86)<br>pb.alert\_types == \['RULE\_FATAL\_LOG', 'RULE\_ERROR\_SPIKE'\] (L87)<br>payload\['markdown\_body'\].startswith('# \[PB-001\]') (L89)<br>payload\['sla\_minutes'\]\['CRITICAL'\] == 5 (L90) |
| **PLAYBOOK\_LOADER-02**<br>test\_parse\_rejects\_yaml\_null\_metadata<br>L97–101 | Đầu vào/fixture: field.<br>Tham số 'field': 6 bộ; \['playbook\_id', 'title', 'version', 'status', 'owner', 'default\_severity'\]<br>raw = \_build\_raw\_playbook({field: None}) (L99)<br>parse\_playbook\_markdown(raw, file\_path='invalid\_null.md') (L101) | pytest.raises(ValueError, match=field) (L100) |
| **PLAYBOOK\_LOADER-03**<br>test\_parse\_rejects\_wrong\_types\_and\_empty\_values<br>L130–134 | Đầu vào/fixture: field, bad\_value.<br>Tham số ('field', 'bad\_value'): 21 bộ; \[('title', ''), ('title', ' '), ('title', 123), ('title', True), ('title', \['a', 'b'\]), ('version',…<br>raw = \_build\_raw\_playbook({field: bad\_value}) (L132)<br>parse\_playbook\_markdown(raw, file\_path='invalid\_type.md') (L134) | pytest.raises(ValueError) (L133) |
| **PLAYBOOK\_LOADER-04**<br>test\_parse\_allows\_missing\_optional\_owner<br>L137–142 | raw = \_build\_raw\_playbook() (L138)<br>lines = \[line for line in raw.splitlines() if not line.startswith('owner:')\] (L140)<br>pb = parse\_playbook\_markdown('\\n'.join(lines), file\_path='no\_owner.md') (L141) | pb.owner == '' (L142) |
| **PLAYBOOK\_LOADER-05**<br>test\_validate\_playbook\_rejects\_empty\_version\_and\_fenced\_headings<br>L145–166 | fenced\_body = VALID\_BODY.replace('## 8. Tài liệu tham chiếu &amp; Lịch sử thay đổi', '~~~\\n## 8. Heading giả nằm trong code fence\\n~~~') (L146)<br>pb = Playbook(playbook\_id='PB-001', title='Valid Title', version=' ', status='ACTIVE', owner='', sources=\['bgl'\], alert\_types=\['RULE\_FATAL\_… (L150) | ok is False (L164)<br>any(('version' in e for e in errors)) (L165)<br>any(('## 8.' in e for e in errors)) (L166) |
| **PLAYBOOK\_LOADER-06**<br>test\_loader\_loads\_valid\_files\_ignores\_non\_pb\_and\_handles\_oov<br>L169–182 | Đầu vào/fixture: tmp\_path.<br>(tmp\_path / 'PB-001\_fatal.md').write\_text(\_build\_raw\_playbook(), encoding='utf-8') (L170)<br>(tmp\_path / 'README.md').write\_text('# Ignore me', encoding='utf-8') (L171)<br>(tmp\_path / 'template.md').write\_text('not a pb file', encoding='utf-8') (L172) | \[pb.playbook\_id for pb in loader.list\_playbooks()\] == \['PB-001'\] (L175)<br>loader.get\_by\_id('pb-001') is not None (L176)<br>loader.get\_by\_alert\_type('RULE\_FATAL\_LOG') is not None (L177)<br>loader.get\_by\_id('PB-999') is None (L179)<br>loader.get\_by\_id(None) is None (L180)<br>loader.get\_by\_alert\_type('UNKNOWN\_ALERT') is None (L181)<br>+ 1 điều kiện khác trong thân hàm. |
| **PLAYBOOK\_LOADER-07**<br>test\_loader\_lookup\_handles\_non\_string\_safely<br>L186–190 | Đầu vào/fixture: tmp\_path, bad\_key.<br>Tham số 'bad\_key': 5 bộ; \[None, 123, True, \[\], {}\]<br>(tmp\_path / 'PB-001\_fatal.md').write\_text(\_build\_raw\_playbook(), encoding='utf-8') (L187)<br>loader = PlaybookLoader(str(tmp\_path)) (L188) | loader.get\_by\_id(bad\_key) is None (L189)<br>loader.get\_by\_alert\_type(bad\_key) is None (L190) |
| **PLAYBOOK\_LOADER-08**<br>test\_loader\_reload\_is\_atomic\_and\_rejects\_duplicate\_ids<br>L193–204 | Đầu vào/fixture: tmp\_path.<br>pb1.write\_text(\_build\_raw\_playbook(), encoding='utf-8') (L195)<br>pb2.write\_text(\_build\_raw\_playbook(), encoding='utf-8') (L201)<br>loader.reload() (L203) | loader.get\_by\_id('PB-001') is not None (L197)<br>pytest.raises(ValueError, match='Trùng playbook\_id') (L202)<br>\[pb.playbook\_id for pb in loader.list\_playbooks()\] == \['PB-001'\] (L204) |
| **PLAYBOOK\_LOADER-09**<br>test\_validate\_playbook\_commonmark\_fence\_length\_and\_indentation<br>L217–234 | Đầu vào/fixture: opener, candidate, closer.<br>Tham số ('opener', 'candidate', 'closer'): 5 bộ; \[('\`\`\`\`markdown', '\`\`\`', '\`\`\`\`'), ('\`\`\`\`markdown', '~~~~', '\`\`\`\`'), ('\`\`\`\`markdown', '\`\`\`\`text', '\`…<br>fake\_headings = '\\n'.join((f'## {i}. Đề mục giả trong fence' for i in range(1, 8))) (L221) | ok is False (L231)<br>any((f'## {i}.' in err for err in errors)) (L233)<br>not any(('## 8.' in err for err in errors)) (L234) |
| **PLAYBOOK\_LOADER-10**<br>test\_parse\_preserves\_first\_line\_indentation\_for\_heading\_validation<br>L237–247 | valid\_rest = '\\n'.join((f'## {i}. Mục {i}' for i in range(2, 9))) (L239)<br>pb = parse\_playbook\_markdown(\_build\_raw\_playbook(body=body), file\_path='indented\_first.md') (L241)<br>ok, errors = validate\_playbook(pb) (L243) | pb.markdown\_body.startswith(' ## 1.') (L242)<br>ok is False (L244)<br>any(('## 1.' in err for err in errors)) (L245)<br>not any((f'## {i}.' in err for err in errors)) (L247) |
| **PLAYBOOK\_LOADER-11**<br>test\_parse\_frontmatter\_with\_empty\_body\_reports\_empty\_markdown\_body<br>L252–270 | Đầu vào/fixture: eol, ending.<br>Tham số 'eol': 2 bộ; \['\\n', '\\r\\n'\]<br>Tham số 'ending': 3 bộ; \['', 'trailing\_eol', 'whitespace'\]<br>front\_only = \_build\_raw\_playbook(body='').rstrip() (L254)<br>pb = parse\_playbook\_markdown(raw\_input, file\_path='empty\_body.md') (L264)<br>ok, errors = validate\_playbook(pb) (L266) | pb.markdown\_body == '' (L265)<br>ok is False (L267)<br>any(('markdown\_body không được rỗng' in err for err in errors)) (L268)<br>any((f'## {i}.' in err for err in errors)) (L270) |

#### A.5.7 test_playbooks.py

8 hàm. Ánh xạ playbook, tệp chính thức. Truy vết cấp file: FR-04.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_playbooks.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **PLAYBOOKS-01**<br>test\_all\_four\_required\_playbooks\_loaded<br>L28–31 | Đầu vào/fixture: loader.<br>pbs = loader.list\_playbooks() (L29)<br>ids = \[pb.playbook\_id for pb in pbs\] (L30) | ids == \['PB-001', 'PB-002', 'PB-003', 'PB-004'\] (L31) |
| **PLAYBOOKS-02**<br>test\_all\_playbooks\_pass\_k9\_schema\_validation<br>L34–43 | Đầu vào/fixture: loader.<br>ok, errors = validate\_playbook(pb) (L36)<br>payload = pb.to\_dict() (L41) | ok (L37)<br>pb.status == 'ACTIVE' (L38)<br>'logql' in pb.markdown\_body.lower() (L39)<br>'sql' in pb.markdown\_body.lower() (L40)<br>payload\['playbook\_id'\] == pb.playbook\_id (L42)<br>len(payload\['markdown\_body'\]) &gt; 200 (L43) |
| **PLAYBOOKS-03**<br>test\_every\_alert\_type\_resolves\_to\_existing\_playbook<br>L46–52 | Đầu vào/fixture: loader.<br>pb = loader.get\_by\_alert\_type(alert\_type) (L49) | pb is not None (L50)<br>pb.playbook\_id == expected\_pb\_id (L51)<br>alert\_type in pb.alert\_types (L52) |
| **PLAYBOOKS-04**<br>test\_end\_to\_end\_alert\_factory\_to\_playbook\_lookup<br>L55–68 | Đầu vào/fixture: loader.<br>alert = AlertFactory().create\_alert(ts\_epoch=1118765100, source='bgl', detector='Isolation\_Forest', alert\_type='IF\_MULTIVARIATE', score=0.8… (L56)<br>pb = loader.get\_by\_id(alert.playbook\_id) (L65) | pb is not None (L66)<br>pb.playbook\_id == 'PB-004' (L67)<br>pb.sla\_minutes\['CRITICAL'\] == 5 (L68) |
| **PLAYBOOKS-05**<br>test\_parse\_invalid\_frontmatter\_raises<br>L71–73 | parse\_playbook\_markdown('# Missing frontmatter', file\_path='broken.md') (L73) | pytest.raises(ValueError) (L72) |
| **PLAYBOOKS-06**<br>test\_parse\_invalid\_metadata\_types\_raises<br>L76–93 | bad\_yaml = '---\\nplaybook\_id: PB-999\\ntitle: Bad Types\\nversion: "1.0"\\nstatus: ACTIVE\\nalert\_types: RULE\_FATAL\_LOG\\ndefault\_severity: HIGH… (L77)<br>parse\_playbook\_markdown(bad\_yaml, file\_path='bad\_types.md') (L93) | pytest.raises(ValueError, match='alert\_types') (L92) |
| **PLAYBOOKS-07**<br>test\_reload\_atomic\_keeps\_previous\_cache\_on\_duplicate\_id<br>L96–126 | Đầu vào/fixture: tmp\_path.<br>(tmp\_path / 'PB-901\_a.md').write\_text(valid\_md, encoding='utf-8') (L119)<br>(tmp\_path / 'PB-901\_b.md').write\_text(valid\_md, encoding='utf-8') (L123)<br>pb\_loader.reload() (L125) | \[pb.playbook\_id for pb in pb\_loader.list\_playbooks()\] == \['PB-901'\] (L121)<br>pytest.raises(ValueError, match='Trùng playbook\_id') (L124)<br>\[pb.playbook\_id for pb in pb\_loader.list\_playbooks()\] == \['PB-901'\] (L126) |
| **PLAYBOOKS-08**<br>test\_validate\_playbook\_ignores\_headings\_inside\_tilde\_code\_fence<br>L129–157 | md\_with\_fake\_headings = '---\\nplaybook\_id: PB-902\\ntitle: Fake Headings\\nversion: "1.0"\\nstatus: ACTIVE\\nalert\_types: \["RULE\_FATAL\_LOG"\]\\nd… (L130)<br>pb = parse\_playbook\_markdown(md\_with\_fake\_headings, file\_path='fake.md') (L154)<br>ok, errors = validate\_playbook(pb) (L155) | not ok (L156)<br>any(('## 2.' in err for err in errors)) (L157) |

### A.6. PostgreSQL, Loki và hợp đồng truy vấn

#### A.6.1 test_pg_alerts.py

11 hàm. Insert/upsert, conflict, batch và tính toàn vẹn DB. Truy vết cấp file: FR-04.05; NFR-04.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_pg_alerts.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **PG\_ALERTS-01**<br>test\_empty\_inputs\_never\_open\_cursor<br>L35–38 | storage.windows\_df\_to\_db\_rows(pd.DataFrame(columns=\['ts\_epoch'\])) (L36)<br>pd.DataFrame(columns=\['ts\_epoch'\]) (L36) | storage.windows\_df\_to\_db\_rows(pd.DataFrame(columns=\['ts\_epoch'\])) == \[\] (L36)<br>storage.upsert\_log\_windows(None, iter(())) == 0 (L37)<br>storage.insert\_alerts(None, \[\]) == (0, 0) (L38) |
| **PG\_ALERTS-02**<br>test\_window\_mapping\_and\_ground\_truth\_opt\_in<br>L41–60 | df = pd.DataFrame(\[dict(ts\_epoch=300, f\_n\_logs=28, f\_sev\_INFO=1, f\_sev\_WARNING=2, f\_sev\_SEVERE=3, f\_sev\_ERROR=4, f\_sev\_FATAL=5, f\_sev\_FAILU… (L42)<br>expected = dict(source='bgl', epoch=300, window\_start\_utc=datetime(1970, 1, 1, 0, 5), n\_logs=28, n\_info=1, n\_warning=2, n\_severe=3, n\_error… (L47) | row == expected and row\['window\_start\_utc'\].tzinfo is None (L54)<br>storage.windows\_df\_to\_db\_rows(frame, include\_ground\_truth=True) == \[dict(expected, n\_alert\_lines=10, is\_alert\_window=True)\] (L56)<br>storage.windows\_df\_to\_db\_rows(df.assign(y='bad', gt\_alert\_lines=-1)) == \[expected\] (L59)<br>+ 1 điều kiện khác trong thân hàm. |
| **PG\_ALERTS-03**<br>test\_window\_validation<br>L63–84 | storage.windows\_df\_to\_db\_rows(invalid) (L67)<br>storage.windows\_df\_to\_db\_rows(df, source) (L71)<br>storage.check\_time\_overlap(None, source, 0, 300) (L73) | pytest.raises((KeyError, ValueError)) (L66)<br>storage.windows\_df\_to\_db\_rows(df, 'a' \* 20)\[0\]\['source'\] == 'a' \* 20 (L68)<br>pytest.raises(ValueError) (L70)<br>pytest.raises(ValueError) (L72)<br>pytest.raises(ValueError) (L75)<br>pytest.raises(ValueError) (L83) |
| **PG\_ALERTS-04**<br>test\_chunk\_and\_row\_validation\_before\_cursor<br>L87–94 | write(None, \[\], chunk\_size=size) (L91)<br>write(None, \[bad\]) (L94) | pytest.raises(ValueError) (L90)<br>pytest.raises((ValueError, KeyError, TypeError)) (L93) |
| **PG\_ALERTS-05**<br>test\_upsert\_chunks\_all\_window\_fields\_without\_commit<br>L97–110 | conn = Connection() (L98)<br>rows = storage.windows\_df\_to\_db\_rows(pd.DataFrame({'ts\_epoch': range(5)})) (L99)<br>insert, update = sql.split('DO UPDATE SET') (L104) | storage.upsert\_log\_windows(conn, iter(rows), 2) == 5 (L100)<br>\[chunk for \_, chunk in conn.calls\] == \[rows\[:2\], rows\[2:4\], rows\[4:\]\] (L101)<br>'ON CONFLICT (source, window\_start\_utc) DO UPDATE SET' in sql (L103)<br>f'%({key})s' in insert (L106)<br>f'{key} = EXCLUDED.{key}' in update (L108)<br>+ 2 điều kiện khác trong thân hàm. |
| **PG\_ALERTS-06**<br>test\_alerts\_ignore\_conflicts\_and\_preserve\_feedback<br>L113–133 | alert = AlertFactory().create\_alert(ts\_epoch=300, source='bgl', detector='Rule\_FATAL', alert\_type='RULE\_FATAL\_LOG', score=2, threshold=1, f… (L114)<br>mapping = alert.to\_dict() (L118)<br>storage.insert\_alerts(Connection(counts=\[count\]), \[mapping\]) (L133) | storage.insert\_alerts(conn, \[alert\] + \[mapping\] \* 4, chunk\_size=2) == (2, 3) (L121)<br>convert.assert\_called\_once\_with() (L122)<br>\[len(rows) for \_, rows in conn.calls\] == \[2, 2, 1\] (L124)<br>sql.startswith('INSERT INTO public.alerts') (L125)<br>\[key.strip() for key in sql.split('(', 1)\[1\].split(')')\[0\].split(',')\] == list(ALERT\_SCHEMA\_FIELDS) (L126)<br>+ 5 điều kiện khác trong thân hàm. |
| **PG\_ALERTS-07**<br>test\_overlap\_inclusive\_bounds\_and\_row\_factories<br>L136–149 | conn = Connection(result) (L139)<br>overlap = storage.check\_time\_overlap(conn, ' BGL ', 300, 600) (L140)<br>storage.check\_time\_overlap(None, 'bgl', lo, hi) (L149) | overlap == storage.TimeOverlapResult(bool(count), count, lo, hi) (L141)<br>bool(overlap) is bool(count) (L142)<br>'epoch &gt;= %(min\_epoch)s AND epoch &lt;= %(max\_epoch)s' in sql (L144)<br>params == dict(source='bgl', min\_epoch=300, max\_epoch=600) (L145)<br>not storage.check\_time\_overlap(Connection(), 'bgl', 0, 0) (L146)<br>pytest.raises(ValueError) (L148) |
| **PG\_ALERTS-08**<br>test\_upsert\_ground\_truth\_requires\_explicit\_bool<br>L152–161 | rows = storage.windows\_df\_to\_db\_rows(pd.DataFrame({'ts\_epoch': \[300\]})) (L153)<br>update = conn.calls\[0\]\[0\].split('DO UPDATE SET')\[1\] (L156)<br>storage.upsert\_log\_windows(None, \[\], update\_ground\_truth=flag) (L161) | storage.upsert\_log\_windows(conn, rows, update\_ground\_truth=True) == 1 (L155)<br>f'{key} = EXCLUDED.{key}' in update (L158)<br>pytest.raises(ValueError, match='update\_ground\_truth') (L160) |
| **PG\_ALERTS-09**<br>test\_storage\_rejects\_long\_source\_before\_cursor<br>L165–173 | Đầu vào/fixture: source.<br>Tham số 'source': 2 bộ; \['a' \* 21, 'a' \* 33\]<br>storage.upsert\_log\_windows(None, \[row, dict(row, source=source)\]) (L169)<br>storage.insert\_alerts(None, \[dict(alert, source=source)\]) (L171)<br>storage.check\_replay\_compatibility(None, source, 0, 300, \[\], \[\]) (L173) | pytest.raises(ValueError, match='source') (L168)<br>pytest.raises(ValueError, match='source') (L170)<br>pytest.raises(ValueError, match='source') (L172) |
| **PG\_ALERTS-10**<br>test\_replay\_matches\_counts\_ignores\_gt\_and\_missing\_empty\_windows<br>L185–201 | rows = storage.windows\_df\_to\_db\_rows(pd.DataFrame({'ts\_epoch': \[300\], 'f\_n\_logs': \[2\]})) (L186)<br>conn = ReplayConnection(\[(300, 2, \*\[0\] \* 9), (600, \*\[0\] \* 10)\], \[('id', 'key', 300, 300)\]) (L187)<br>storage.check\_replay\_compatibility(conn, ' BGL ', 300, 600, rows, iter(alerts)) (L190) | params == other\_params == dict(source='bgl', min\_epoch=300, max\_epoch=600) (L192)<br>'FROM public.log\_windows' in windows and 'ORDER BY epoch' in windows (L193)<br>'epoch &gt;= %(min\_epoch)s AND epoch &lt;= %(max\_epoch)s' in windows (L194)<br>'FROM public.alerts' in incidents and 'source = %(source)s' in incidents (L195)<br>+ 3 điều kiện khác trong thân hàm. |
| **PG\_ALERTS-11**<br>test\_partial\_replay\_reports\_all\_conflicts\_and\_checks\_incident\_intersection<br>L204–221 | rows = storage.windows\_df\_to\_db\_rows(pd.DataFrame({'ts\_epoch': \[300\], 'f\_n\_logs': \[2\]})) (L205)<br>conn = ReplayConnection(\[dict(rows\[0\], n\_components=1), dict(rows\[0\], epoch=600)\], \[('left', 'a', 0, 300), ('right', 'b', 600, 900), ('orig… (L206) | pytest.raises(storage.PartialReplayError) (L212)<br>isinstance(error, storage.TimeOverlapError) (L215)<br>list(error.mismatched\_epochs) == \[300\] (L216)<br>list(error.missing\_epochs) == \[600\] (L217)<br>list(error.split\_alert\_ids) == \['left', 'right'\] (L218)<br>list(error.shifted\_alert\_ids) == \['original'\] (L219)<br>field in str(error) (L221) |

#### A.6.2 test_loki_client.py

9 hàm. Stream labels, sort, payload, lỗi Loki. Truy vết cấp file: FR-05.05; NFR-04.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_loki_client.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **LOKI\_CLIENT-01**<br>test\_build\_streams\_groups\_by\_three\_labels\_and\_sorts\_values<br>L50–64 | streams = build\_streams(\_logs()) (L51)<br>fatal = next((item for item in streams if item\['stream'\]\['severity'\] == 'FATAL')) (L55)<br>records = \[json.loads(value\[1\]) for item in streams for value in item\['values'\]\] (L60) | len(streams) == 2 (L53)<br>all((set(item\['stream'\]) == {'source', 'severity', 'component'} for item in streams)) (L54)<br>len(fatal\['values'\]) == 2 (L56)<br>\[value\[0\] for value in fatal\['values'\]\] == \['100000000000', '200000000000'\] (L57)<br>all((isinstance(value\[0\], str) for item in streams for value in item\['values'\])) (L58)<br>+ 4 điều kiện khác trong thân hàm. |
| **LOKI\_CLIENT-02**<br>test\_build\_payload\_wraps\_streams<br>L67–68 | build\_payload(\_logs()) (L68)<br>\_logs() (L68) | build\_payload(\_logs()) == {'streams': build\_streams(\_logs())} (L68) |
| **LOKI\_CLIENT-03**<br>test\_build\_streams\_rejects\_missing\_column<br>L71–73 | build\_streams(\_logs().drop(columns='message')) (L73) | pytest.raises(ValueError, match='Thiếu cột bắt buộc.\*message') (L72) |
| **LOKI\_CLIENT-04**<br>test\_build\_streams\_rejects\_invalid\_epoch<br>L77–82 | Đầu vào/fixture: value.<br>Tham số 'value': 4 bộ; \['not-a-number', float('nan'), float('inf'), 1.5\]<br>df = \_logs() (L78)<br>df\['ts\_epoch'\] = df\['ts\_epoch'\].astype(object) (L79)<br>build\_streams(df) (L82) | pytest.raises(ValueError, match='ts\_epoch') (L81) |
| **LOKI\_CLIENT-05**<br>test\_push\_retries\_429\_then\_accepts\_204<br>L85–107 | Đầu vào/fixture: monkeypatch.<br>calls.append((url, json, timeout)) (L96)<br>monkeypatch.setattr(requests, 'post', fake\_post) (L100)<br>monkeypatch.setattr('src.loki.loki\_client.time.sleep', sleeps.append) (L101) | client.push(\_logs()) == 3 (L104)<br>len(calls) == 2 (L105)<br>sleeps == \[0.5\] (L106)<br>calls\[0\]\[1\] == build\_payload(\_logs()) (L107) |
| **LOKI\_CLIENT-06**<br>test\_push\_raises\_with\_loki\_response\_for\_other\_4xx<br>L110–119 | Đầu vào/fixture: monkeypatch.<br>monkeypatch.setattr(requests, 'post', lambda \*args, \*\*kwargs: Response()) (L115)<br>client = LokiClient() (L116)<br>client.push(\_logs()) (L119) | pytest.raises(requests.HTTPError, match='invalid labels from Loki') (L118) |
| **LOKI\_CLIENT-07**<br>test\_query\_range\_sends\_epoch\_nanoseconds<br>L122–143 | Đầu vào/fixture: monkeypatch.<br>captured.update(url=url, params=params, timeout=timeout) (L133)<br>monkeypatch.setattr(requests, 'get', fake\_get) (L136)<br>client = LokiClient() (L137) | client.query\_range('{source="bgl"}', 100, 200, limit=9, step=1) == {'status': 'success'} (L139)<br>captured\['url'\].endswith('/loki/api/v1/query\_range') (L140)<br>captured\['params'\]\['start'\] == '100000000000' (L141)<br>captured\['params'\]\['end'\] == '200000000000' (L142)<br>captured\['params'\]\['step'\] == 1 (L143) |
| **LOKI\_CLIENT-08**<br>test\_query\_instant\_sends\_epoch\_nanoseconds<br>L146–166 | Đầu vào/fixture: monkeypatch.<br>captured.update(url=url, params=params, timeout=timeout) (L157)<br>monkeypatch.setattr(requests, 'get', fake\_get) (L160)<br>client = LokiClient() (L161) | client.query\_instant('{source="bgl"}', 123, limit=50) == {'status': 'success'} (L163)<br>captured\['url'\].endswith('/loki/api/v1/query') (L164)<br>captured\['params'\]\['time'\] == '123000000000' (L165)<br>captured\['params'\]\['limit'\] == 50 (L166) |
| **LOKI\_CLIENT-09**<br>test\_flush\_posts\_to\_flush\_endpoint<br>L169–184 | Đầu vào/fixture: monkeypatch.<br>calls = \[\] (L170)<br>calls.append(url) (L178)<br>monkeypatch.setattr('src.loki.loki\_client.requests.post', fake\_post) (L181) | LokiClient('http://loki:3100/').flush() == 204 (L183)<br>calls == \['http://loki:3100/flush'\] (L184) |

#### A.6.3 test_alert_query_builder.py

7 hàm. Lọc/sắp xếp/phân trang, tham số SQL. Truy vết cấp file: FR-06.01; NFR-03.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_alert_query_builder.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ALERT\_QUERY\_BUILDER-01**<br>test\_no\_filters\_uses\_default\_order\_and\_only\_pagination\_params<br>L10–17 | count\_sql, list\_sql, params = build\_alert\_list\_query(AlertFilters()) (L11) | ' WHERE ' not in count\_sql (L13)<br>' WHERE ' not in list\_sql (L14)<br>'ORDER BY ts\_epoch DESC, alert\_id DESC' in list\_sql (L15)<br>params == {'limit': 50, 'offset': 0} (L16)<br>'evidence' not in list\_sql and 'description' not in list\_sql (L17) |
| **ALERT\_QUERY\_BUILDER-02**<br>test\_filters\_are\_parameterized\_and\_use\_epoch\_not\_ts\_utc<br>L20–64 | filters = AlertFilters(from\_epoch=100, to\_epoch=200, source='bgl-special', severity=\['HIGH', 'CRITICAL'\], min\_severity\_score=3, detector='D… (L21)<br>count\_sql, list\_sql, params = build\_alert\_list\_query(filters) (L34) | condition in count\_sql (L47)<br>'ts\_utc' not in count\_sql (L48)<br>'bgl-special' not in count\_sql + list\_sql (L49)<br>'Detector-X' not in count\_sql + list\_sql (L50)<br>'TYPE-X' not in count\_sql + list\_sql (L51)<br>+ 1 điều kiện khác trong thân hàm. |
| **ALERT\_QUERY\_BUILDER-03**<br>test\_severity\_sort\_is\_whitelisted<br>L67–70 | \_, list\_sql, \_ = build\_alert\_list\_query(AlertFilters(sort='severity\_desc')) (L68) | 'ORDER BY severity\_score DESC, ts\_epoch DESC, alert\_id DESC' in list\_sql (L70) |
| **ALERT\_QUERY\_BUILDER-04**<br>test\_unknown\_sort\_is\_rejected<br>L73–75 | build\_alert\_list\_query(AlertFilters(sort='ts\_epoch;DROP')) (L75) | pytest.raises(ValueError, match='sort\|Sort\|sắp xếp\|sort') (L74) |
| **ALERT\_QUERY\_BUILDER-05**<br>test\_detail\_query\_selects\_evidence\_with\_param<br>L81–86 | sql, params = build\_alert\_detail\_query('alert-1') (L82) | 'evidence' in sql and 'operator\_note' in sql (L84)<br>'WHERE alert\_id = %(alert\_id)s' in sql (L85)<br>params == {'alert\_id': 'alert-1'} (L86) |
| **ALERT\_QUERY\_BUILDER-06**<br>test\_feedback\_update\_only\_sets\_sent\_columns\_and\_reviewed\_at<br>L89–95 | sql, params = build\_feedback\_update('alert-1', {'operator\_label': 'FALSE\_POSITIVE'}) (L90) | 'SET operator\_label = %(operator\_label)s, reviewed\_at = CURRENT\_TIMESTAMP' in sql (L92)<br>'status =' not in sql (L93)<br>'RETURNING' in sql (L94)<br>params == {'alert\_id': 'alert-1', 'operator\_label': 'FALSE\_POSITIVE'} (L95) |
| **ALERT\_QUERY\_BUILDER-07**<br>test\_feedback\_update\_rejects\_empty\_or\_unknown\_columns<br>L99–101 | Đầu vào/fixture: changes.<br>Tham số 'changes': 3 bộ; \[{}, {'score': 1.0}, {'evidence': {}}\]<br>build\_feedback\_update('alert-1', changes) (L101) | pytest.raises(ValueError) (L100) |

#### A.6.4 test_alert_links.py

19 hàm. Tạo LogQL và biên thời gian, dedup, giới hạn int64. Truy vết cấp file: FR-06.01–06.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_alert_links.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ALERT\_LINKS-01**<br>test\_single\_window\_uses\_evidence\_window<br>L12–23 | alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100, 'duration\_sec': 300}}) (L13)<br>query = build\_loki\_query(alert) (L15) | query == {'logql': '{source="bgl"}', 'start': '2005-06-14T16:05:00Z', 'end': '2005-06-14T16:10:00Z', 'start\_epoch': 1118765100, 'end\_epoch': 1118765400} (L17) |
| **ALERT\_LINKS-02**<br>test\_missing\_evidence\_falls\_back\_to\_alert\_ts\_and\_300s<br>L26–30 | query = build\_loki\_query(base\_alert(evidence=None)) (L27) | query\['start\_epoch'\] == 1118765100 (L29)<br>query\['end\_epoch'\] == 1118765400 (L30) |
| **ALERT\_LINKS-03**<br>test\_deduplicated\_incident\_covers\_first\_to\_last\_window<br>L33–44 | alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100, 'duration\_sec': 300}, 'deduplication': {'first\_ts\_epoch': 1118765100, 'last… (L34)<br>query = build\_loki\_query(alert) (L41) | query\['start\_epoch'\] == 1118765100 (L43)<br>query\['end\_epoch'\] == 1118766300 (L44) |
| **ALERT\_LINKS-04**<br>test\_unsafe\_source\_is\_rejected<br>L48–50 | Đầu vào/fixture: bad\_source.<br>Tham số 'bad\_source': 3 bộ; \['bgl"} or {x="1', '', 'a b'\]<br>build\_loki\_query(base\_alert(source=bad\_source)) (L50) | pytest.raises(ValueError) (L49) |
| **ALERT\_LINKS-05**<br>test\_invalid\_duration\_falls\_back\_to\_300\_not\_truncated<br>L60–63 | Đầu vào/fixture: bad\_duration.<br>Tham số 'bad\_duration': 6 bộ; \[300.5, 0, -5, '300', True, None\]<br>alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100, 'duration\_sec': bad\_duration}}) (L62) | \_bounds(alert) == (1118765100, 1118765400) (L63) |
| **ALERT\_LINKS-06**<br>test\_fractional\_duration\_below\_one\_not\_truncated\_to\_zero<br>L66–68 | alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100, 'duration\_sec': 0.9}}) (L67) | \_bounds(alert) == (1118765100, 1118765400) (L68) |
| **ALERT\_LINKS-07**<br>test\_whole\_float\_values\_accepted<br>L71–73 | alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100.0, 'duration\_sec': 600.0}}) (L72) | \_bounds(alert) == (1118765100, 1118765700) (L73) |
| **ALERT\_LINKS-08**<br>test\_invalid\_window\_epoch\_falls\_back\_to\_alert\_ts<br>L77–79 | Đầu vào/fixture: bad\_ts.<br>Tham số 'bad\_ts': 4 bộ; \[1118765100.5, '1118765100', True, 253402300800\]<br>alert = base\_alert(ts\_epoch=1118764800, evidence={'window': {'ts\_epoch': bad\_ts, 'duration\_sec': 300}}) (L78) | \_bounds(alert) == (1118764800, 1118765100) (L79) |
| **ALERT\_LINKS-09**<br>test\_invalid\_dedup\_uses\_single\_window<br>L91–93 | Đầu vào/fixture: dedup.<br>Tham số 'dedup': 4 bộ; \[{'first\_ts\_epoch': 1118766000, 'last\_ts\_epoch': 1118765100}, {'first\_ts\_epoch': 1118765100.5, 'las…<br>alert = base\_alert(evidence={'window': {'ts\_epoch': 1118765100, 'duration\_sec': 300}, 'deduplication': dedup}) (L92) | \_bounds(alert) == (1118765100, 1118765400) (L93) |
| **ALERT\_LINKS-10**<br>test\_dedup\_range\_also\_covers\_representative\_window\_outside\_it<br>L96–103 | alert = base\_alert(evidence={'window': {'ts\_epoch': 1118767200, 'duration\_sec': 300}, 'deduplication': {'first\_ts\_epoch': 1118765100, 'last… (L97) | \_bounds(alert) == (1118765100, 1118767500) (L103) |
| **ALERT\_LINKS-11**<br>test\_out\_of\_loki\_range\_raises\_value\_error<br>L115–120 | Đầu vào/fixture: alert\_ts, window\_ts.<br>Tham số 'alert\_ts, window\_ts': 4 bộ; \[(253402300799, None), (253402300800, 253402300800), (9223372036, None), (-9223372037, None)\]<br>window = {'duration\_sec': 300} (L116)<br>window\['ts\_epoch'\] = window\_ts (L118) | pytest.raises(ValueError) (L119) |
| **ALERT\_LINKS-12**<br>test\_loki\_range\_edges\_and\_iso\_format<br>L123–128 | q = build\_loki\_query(base\_alert(ts\_epoch=9223371736, evidence=None)) (L124)<br>q = build\_loki\_query(base\_alert(ts\_epoch=-9223372036, evidence=None)) (L127) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (9223371736, 9223372036) (L125)<br>q\['end'\] == '2262-04-11T23:47:16Z' (L126)<br>q\['start'\] == '1677-09-21T00:12:44Z' (L128) |
| **ALERT\_LINKS-13**<br>test\_iso\_utc\_does\_not\_use\_fromtimestamp<br>L131–142 | Đầu vào/fixture: monkeypatch.<br>monkeypatch.setattr(links, 'datetime', \_NoFromTimestamp) (L140)<br>q = build\_loki\_query(base\_alert(ts\_epoch=-86400, evidence=None)) (L141) | q\['start'\] == '1969-12-31T00:00:00Z' (L142) |
| **ALERT\_LINKS-14**<br>test\_alert\_ts\_out\_of\_utc\_range\_still\_uses\_valid\_dedup<br>L145–154 | alert = {'source': 'bgl', 'ts\_epoch': 253402300800, 'evidence': {'deduplication': {'first\_ts\_epoch': 1118765100, 'last\_ts\_epoch': 111876600… (L148)<br>q = build\_loki\_query(alert) (L153) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (1118765100, 1118766300) (L154) |
| **ALERT\_LINKS-15**<br>test\_no\_valid\_start\_and\_no\_valid\_dedup\_raises<br>L157–164 | alert = {'source': 'bgl', 'ts\_epoch': 253402300800, 'evidence': {'deduplication': {'first\_ts\_epoch': 1118766000, 'last\_ts\_epoch': 111876510… (L158)<br>build\_loki\_query(alert) (L164) | pytest.raises(ValueError) (L163) |
| **ALERT\_LINKS-16**<br>test\_high\_precision\_window\_epoch\_is\_not\_whole\_second<br>L169–174 | Đầu vào/fixture: raw.<br>Tham số 'raw': 2 bộ; \['1118765100.00000001', '1118765099.99999999'\]<br>evidence = json.loads('{"window": {"ts\_epoch": %s, "duration\_sec": 300}}' % raw, parse\_float=\_\_import\_\_('decimal').Decimal) (L171) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (1118765400, 1118765700) (L174) |
| **ALERT\_LINKS-17**<br>test\_high\_precision\_duration\_falls\_back\_to\_300<br>L177–181 | evidence = {'window': {'ts\_epoch': 1118765400, 'duration\_sec': Decimal('600.00000000000001')}} (L179)<br>q = build\_loki\_query({'source': 'bgl', 'ts\_epoch': 1118765400, 'evidence': evidence}) (L180) | q\['end\_epoch'\] - q\['start\_epoch'\] == 300 (L181) |
| **ALERT\_LINKS-18**<br>test\_decimal\_whole\_values\_accepted<br>L185–189 | Đầu vào/fixture: raw.<br>Tham số 'raw': 3 bộ; \['1118765100.0', '1118765100.000000000000', '1.1187651E+9'\]<br>evidence = {'window': {'ts\_epoch': Decimal(raw), 'duration\_sec': Decimal('300.0')}} (L187)<br>q = build\_loki\_query({'source': 'bgl', 'ts\_epoch': 0, 'evidence': evidence}) (L188) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (1118765100, 1118765400) (L189) |
| **ALERT\_LINKS-19**<br>test\_jsonb\_loads\_keeps\_digits\_and\_plain\_numbers\_restores\_float<br>L192–200 | ev = JSONB\_LOADS('{"a": 1118765100.00000001, "b": \[300, 2.5\], "c": {"d": "x"}}') (L196)<br>plain = plain\_json\_numbers(ev) (L198) | ev\['a'\] == Decimal('1118765100.00000001') and isinstance(ev\['b'\]\[0\], int) (L197)<br>plain == {'a': 1118765100.0, 'b': \[300, 2.5\], 'c': {'d': 'x'}} (L199)<br>type(plain\['a'\]) is float and type(plain\['b'\]\[0\]) is int (L200) |

#### A.6.5 test_alert_links_sql_parity.py

1 hàm. Python/SQL parity trên DB cô lập; cần DSN. Truy vết cấp file: FR-06.03; NFR-04.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_alert_links_sql_parity.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **ALERT\_LINKS\_SQL\_PARITY-01**<br>test\_python\_matches\_sql\_alert\_loki\_bounds<br>L79–102 | exists = conn.execute("SELECT to\_regproc('public.alert\_loki\_bounds') IS NOT NULL").fetchone()\[0\] (L81)<br>set\_json\_loads(JSONB\_LOADS, conn) (L84)<br>mismatches.append((alert\_ts, payload, tuple(sql), py)) (L100) | n &gt; 1000 (L101)<br>not mismatches (L102) |

### A.7. API FastAPI

#### A.7.1 test_api_health.py

2 hàm. Health của dependency. Truy vết cấp file: FR-05.03; NFR-04.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_health.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_HEALTH-01**<br>test\_health\_is\_ok\_when\_both\_dependencies\_are\_ready<br>L22–32 | Đầu vào/fixture: client.<br>test\_client, app = client (L23)<br>app.dependency\_overrides\[health.check\_postgres\] = lambda: True (L24)<br>response = test\_client.get('/health') (L27) | response.status\_code == 200 (L29)<br>response.json() == {'status': 'ok', 'postgres': True, 'loki': True, 'version': '0.1.0'} (L30) |
| **API\_HEALTH-02**<br>test\_health\_is\_degraded\_but\_still\_200<br>L39–49 | Đầu vào/fixture: client, postgres, loki.<br>Tham số ('postgres', 'loki'): 3 bộ; \[(False, True), (True, False), (False, False)\]<br>test\_client, app = client (L40)<br>app.dependency\_overrides\[health.check\_postgres\] = lambda: postgres (L41)<br>response = test\_client.get('/health') (L44) | response.status\_code == 200 (L46)<br>response.json()\['status'\] == 'degraded' (L47)<br>response.json()\['postgres'\] is postgres (L48)<br>response.json()\['loki'\] is loki (L49) |

#### A.7.2 test_api_ingest.py

13 hàm. Upload/validation, job ID, file cleanup. Truy vết cấp file: FR-05.02–05.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_ingest.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_INGEST-01**<br>test\_valid\_file\_is\_stored\_and\_job\_can\_be\_read<br>L53–73 | Đầu vào/fixture: api.<br>content = f'{VALID\_1}\\n{VALID\_2}\\n{VALID\_1}\\n'.encode('utf-8') (L55)<br>response = post\_file(client, content) (L57)<br>job\_response = client.get(f"/ingest/{result\['job\_id'\]}") (L70) | response.status\_code == 202 (L59)<br>result\['status'\] == 'QUEUED' (L61)<br>result\['bytes'\] == len(content) (L62)<br>result\['sample\_lines'\] == 3 (L63)<br>result\['sample\_bad\_lines'\] == 0 (L64)<br>result\['job\_id'\].startswith('ing\_') (L65)<br>saved.read\_bytes() == content (L67)<br>store.get(result\['job\_id'\]).status == 'QUEUED' (L68)<br>+ 3 điều kiện khác trong thân hàm. |
| **API\_INGEST-02**<br>test\_unknown\_job\_returns\_404<br>L76–79 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L77) | client.get('/ingest/missing').status\_code == 404 (L79) |
| **API\_INGEST-03**<br>test\_unsupported\_source\_returns\_422\_without\_saving<br>L82–88 | Đầu vào/fixture: api.<br>client, \_, settings = api (L83)<br>response = post\_file(client, VALID\_1.encode(), source='openssh') (L85) | response.status\_code == 422 (L87)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L88) |
| **API\_INGEST-04**<br>test\_bad\_text\_returns\_examples\_and\_removes\_job\_dir<br>L91–100 | Đầu vào/fixture: api.<br>client, \_, settings = api (L92)<br>response = post\_file(client, b'not a BGL line\\n') (L94)<br>detail = response.json()\['detail'\] (L97) | response.status\_code == 400 (L96)<br>detail\['bad\_lines'\] == 1 (L98)<br>detail\['examples'\] (L99)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L100) |
| **API\_INGEST-05**<br>test\_bad\_ratio\_equal\_to\_threshold\_is\_accepted<br>L103–111 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L104)<br>content = ('\\n'.join(\[VALID\_1\] \* 4 + \['bad line'\]) + '\\n').encode() (L105)<br>response = post\_file(client, content) (L107) | response.status\_code == 202 (L109)<br>response.json()\['sample\_lines'\] == 5 (L110)<br>response.json()\['sample\_bad\_lines'\] == 1 (L111) |
| **API\_INGEST-06**<br>test\_upload\_over\_size\_limit\_returns\_413\_and\_cleans\_directory<br>L114–122 | Đầu vào/fixture: api.<br>client, \_, settings = api (L115)<br>settings = Settings(incoming\_dir=settings.incoming\_dir, ingest\_max\_bytes=100) (L116)<br>response = post\_file(client, (VALID\_1 + '\\n').encode()) (L119) | response.status\_code == 413 (L121)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L122) |
| **API\_INGEST-07**<br>test\_binary\_or\_blank\_file\_is\_rejected\_and\_cleaned<br>L129–136 | Đầu vào/fixture: api, content, message.<br>Tham số ('content', 'message'): 2 bộ; \[(b'\\x00binary\\n', 'File nhị phân'), (b' \\n\\r\\n', 'File rỗng')\]<br>client, \_, settings = api (L130)<br>response = post\_file(client, content) (L132) | response.status\_code == 400 (L134)<br>message in response.json()\['detail'\] (L135)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L136) |
| **API\_INGEST-08**<br>test\_filename\_is\_sanitized\_inside\_job\_directory<br>L139–147 | Đầu vào/fixture: api.<br>client, \_, settings = api (L140)<br>response = post\_file(client, VALID\_1.encode(), filename='../../evil name.log') (L142)<br>result = response.json() (L145) | response.status\_code == 202 (L144)<br>result\['file\_name'\] == 'evil\_name.log' (L146)<br>(settings.incoming\_dir / result\['job\_id'\] / 'evil\_name.log').is\_file() (L147) |
| **API\_INGEST-09**<br>test\_bad\_line\_examples\_are\_numbered\_from\_one<br>L150–157 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L151)<br>content = 'dong rac khong phai BGL\\n'.encode('utf-8') (L152)<br>response = post\_file(client, content) (L154) | response.status\_code == 400 (L156)<br>response.json()\['detail'\]\['examples'\]\[0\]\['line\_no'\] == 1 (L157) |
| **API\_INGEST-10**<br>test\_unexpected\_error\_still\_removes\_job\_dir<br>L160–174 | Đầu vào/fixture: api, monkeypatch.<br>client, store, settings = api (L163)<br>monkeypatch.setattr(ingest\_router, '\_sample\_lines', broken\_sample) (L168)<br>post\_file(client, f'{VALID\_1}\\n'.encode('utf-8')) (L171) | pytest.raises(OSError) (L170)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L173)<br>store.has\_running() is False (L174) |
| **API\_INGEST-11**<br>test\_missing\_file\_returns\_422<br>L177–185 | Đầu vào/fixture: api.<br>client, store, settings = api (L178)<br>response = client.post('/ingest', data={'source': 'bgl'}) (L180) | response.status\_code == 422 (L182)<br>'file' in response.json()\['detail'\]\[0\]\['loc'\] (L183)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L184)<br>store.has\_running() is False (L185) |
| **API\_INGEST-12**<br>test\_missing\_source\_returns\_422<br>L188–199 | Đầu vào/fixture: api.<br>client, store, settings = api (L189)<br>response = client.post('/ingest', files={'file': ('bgl\_new.log', VALID\_1.encode(), 'text/plain')}) (L191) | response.status\_code == 422 (L196)<br>'source' in response.json()\['detail'\]\[0\]\['loc'\] (L197)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L198)<br>store.has\_running() is False (L199) |
| **API\_INGEST-13**<br>test\_push\_to\_loki\_false\_is\_saved\_in\_job<br>L201–227 | Đầu vào/fixture: api.<br>response = client.post('/ingest', data={'source': 'bgl', 'push\_to\_loki': 'false'}, files={'file': ('bgl\_new.log', content, 'text/plain')}) (L205)<br>job = store.get(job\_id) (L219)<br>job\_response = client.get(f'/ingest/{job\_id}') (L224) | response.status\_code == 202 (L216)<br>job is not None (L221)<br>job.push\_to\_loki is False (L222)<br>job\_response.status\_code == 200 (L226)<br>job\_response.json()\['push\_to\_loki'\] is False (L227) |

#### A.7.3 test_api_ingest_pipeline.py

11 hàm. Job lifecycle, 409 busy, commit/failure. Truy vết cấp file: FR-05.03–05.04. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_ingest_pipeline.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_INGEST\_PIPELINE-01**<br>test\_success\_moves\_job\_to\_done\_with\_summary<br>L86–108 | Đầu vào/fixture: api, fake\_pipeline.<br>seen.extend((job.status for job in store.\_jobs.values())) (L91)<br>calls = fake\_pipeline(outcome) (L94)<br>job = run\_job(client, push\_to\_loki='false') (L95) | seen == \['RUNNING'\] (L97)<br>job\['status'\] == 'DONE' (L98)<br>job\['error'\] is None (L99)<br>job\['summary'\]\['n\_pg\_alerts\_inserted'\] == 2 (L100)<br>job\['created\_at'\] &lt;= job\['started\_at'\] &lt;= job\['finished\_at'\] (L101)<br>+ 2 điều kiện khác trong thân hàm. |
| **API\_INGEST\_PIPELINE-02**<br>test\_active\_job\_returns\_409\_without\_saving<br>L112–119 | Đầu vào/fixture: api, fake\_pipeline, status.<br>Tham số 'status': 2 bộ; \['QUEUED', 'RUNNING'\]<br>client, store, settings = api (L113)<br>calls = fake\_pipeline(PipelineRunSummary('bgl')) (L114)<br>store.add(make\_job(status=status)) (L115) | post(client).status\_code == 409 (L117)<br>calls == \[\] (L118)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L119) |
| **API\_INGEST\_PIPELINE-03**<br>test\_job\_registered\_during\_upload\_returns\_409\_and\_cleans\_directory<br>L122–137 | Đầu vào/fixture: api, fake\_pipeline, monkeypatch.<br>calls = fake\_pipeline(PipelineRunSummary('bgl')) (L125)<br>store.add(make\_job(job\_id='ing\_other')) (L129)<br>monkeypatch.setattr(ingest\_router, '\_sample\_lines', sample\_then\_lose\_race) (L132) | post(client).status\_code == 409 (L134)<br>calls == \[\] (L135)<br>list(store.\_jobs) == \['ing\_other'\] (L136)<br>list(settings.incoming\_dir.iterdir()) == \[\] (L137) |
| **API\_INGEST\_PIPELINE-04**<br>test\_overlap\_fails\_job\_with\_range<br>L147–155 | Đầu vào/fixture: api, fake\_pipeline, error.<br>Tham số 'error': 2 bộ; \[TimeOverlapError('bgl', 1117838400, 1117838700, 2), PartialReplayError('bgl', 1117838400, 11178387…<br>client, \_, \_ = api (L148)<br>fake\_pipeline(error) (L149)<br>job = run\_job(client) (L151) | job\['status'\] == 'FAILED' (L153)<br>'\[1117838400, 1117838700\]' in job\['error'\] (L154)<br>job\['summary'\] is None (L155) |
| **API\_INGEST\_PIPELINE-05**<br>test\_partial\_write\_fails\_job\_but\_keeps\_summary<br>L158–168 | Đầu vào/fixture: api, fake\_pipeline.<br>summary = PipelineRunSummary('bgl', n\_pg\_windows\_upserted=3, n\_loki\_pushed=5000) (L160)<br>fake\_pipeline(PipelineExecutionError('Loki push thất bại', summary=summary)) (L161)<br>job = run\_job(client) (L163) | job\['status'\] == 'FAILED' (L165)<br>'Loki push thất bại' in job\['error'\] (L166)<br>job\['summary'\]\['n\_pg\_windows\_upserted'\] == 3 (L167)<br>job\['summary'\]\['n\_loki\_pushed'\] == 5000 (L168) |
| **API\_INGEST\_PIPELINE-06**<br>test\_postgres\_error\_does\_not\_leak\_connection\_details<br>L171–178 | Đầu vào/fixture: api, fake\_pipeline.<br>client, \_, \_ = api (L172)<br>fake\_pipeline(psycopg.OperationalError('connection to "db.internal" failed for user "vnpt"')) (L173)<br>job = run\_job(client) (L175) | job\['status'\] == 'FAILED' (L177)<br>job\['error'\] == 'Không kết nối được PostgreSQL' (L178) |
| **API\_INGEST\_PIPELINE-07**<br>test\_missing\_bundle\_fails\_job\_with\_hint<br>L181–187 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L182)<br>job = run\_job(client) (L184) | job\['status'\] == 'FAILED' (L186)<br>'fit-bundle' in job\['error'\] (L187) |
| **API\_INGEST\_PIPELINE-08**<br>test\_unexpected\_error\_fails\_job\_and\_next\_upload\_is\_accepted<br>L190–197 | Đầu vào/fixture: api, fake\_pipeline.<br>fake\_pipeline(RuntimeError('hỏng')) (L192)<br>job = run\_job(client) (L193)<br>fake\_pipeline(PipelineRunSummary('bgl')) (L196) | (job\['status'\], job\['error'\]) == ('FAILED', 'RuntimeError: hỏng') (L194)<br>run\_job(client)\['status'\] == 'DONE' (L197) |
| **API\_INGEST\_PIPELINE-09**<br>test\_upload\_named\_like\_quarantine\_file\_is\_renamed<br>L201–206 | Đầu vào/fixture: api, fake\_pipeline, filename.<br>Tham số 'filename': 2 bộ; \['quarantine.txt', 'Quarantine.TXT'\]<br>client, \_, \_ = api (L202)<br>calls = fake\_pipeline(PipelineRunSummary('bgl')) (L203) | run\_job(client, filename=filename)\['file\_name'\] == f'upload\_{filename}' (L205)<br>calls\[0\]\['log\_path'\] != calls\[0\]\['quarantine\_path'\] (L206) |
| **API\_INGEST\_PIPELINE-10**<br>test\_try\_add\_if\_idle\_accepts\_only\_one\_of\_many\_threads<br>L209–218 | store, workers = (JobStore(), 16) (L210)<br>barrier = Barrier(workers) (L211)<br>barrier.wait() (L214) | sum(pool.map(add, range(workers))) == 1 (L218) |
| **API\_INGEST\_PIPELINE-11**<br>test\_update\_rejects\_unknown\_field\_and\_invalid\_status<br>L221–229 | store.add(make\_job()) (L223)<br>store.update('ing\_1', statuss='DONE') (L226)<br>store.update('ing\_1', status='FINISHED') (L228) | pytest.raises(ValueError, match='statuss') (L225)<br>pytest.raises(ValueError) (L227)<br>store.get('ing\_1').status == 'QUEUED' (L229) |

#### A.7.4 test_api_alerts.py

12 hàm. Danh sách, filter, sort, status code. Truy vết cấp file: FR-06.01; NFR-03.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_alerts.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_ALERTS-01**<br>test\_list\_shape\_and\_omits\_evidence<br>L59–70 | Đầu vào/fixture: api.<br>client, \_ = api (L60)<br>response = client.get('/alerts') (L62)<br>body = response.json() (L65) | response.status\_code == 200 (L64)<br>set(body) == {'total', 'limit', 'offset', 'items'} (L66)<br>body\['total'\] == 1 (L67)<br>body\['items'\]\[0\]\['detector'\] == 'Isolation\_Forest' (L68)<br>'evidence' not in body\['items'\]\[0\] (L69)<br>'description' not in body\['items'\]\[0\] (L70) |
| **API\_ALERTS-02**<br>test\_utc\_range\_is\_converted\_to\_epoch<br>L73–87 | Đầu vào/fixture: api.<br>client, repository = api (L74)<br>response = client.get('/alerts', params={'from': '2005-06-14T16:00:00Z', 'to': '2005-06-14T17:00:00Z'}) (L76) | response.status\_code == 200 (L81)<br>repository.filters.from\_epoch == int(datetime(2005, 6, 14, 16, 0, tzinfo=timezone.utc).timestamp()) (L82)<br>repository.filters.to\_epoch == int(datetime(2005, 6, 14, 17, 0, tzinfo=timezone.utc).timestamp()) (L85) |
| **API\_ALERTS-03**<br>test\_offset\_datetime\_is\_converted\_to\_utc\_epoch<br>L90–97 | Đầu vào/fixture: api.<br>client, repository = api (L91)<br>response = client.get('/alerts', params={'from': '2005-06-14T16:00:00+07:00'}) (L93)<br>expected = datetime(2005, 6, 14, 9, 0, tzinfo=timezone.utc).timestamp() (L96) | response.status\_code == 200 (L95)<br>repository.filters.from\_epoch == int(expected) (L97) |
| **API\_ALERTS-04**<br>test\_naive\_datetime\_is\_rejected<br>L100–106 | Đầu vào/fixture: api.<br>client, \_ = api (L101)<br>response = client.get('/alerts', params={'from': '2005-06-14T16:00:00'}) (L103) | response.status\_code == 422 (L105)<br>'from phải có múi giờ' in response.json()\['detail'\] (L106) |
| **API\_ALERTS-05**<br>test\_from\_must\_precede\_to<br>L109–117 | Đầu vào/fixture: api.<br>client, \_ = api (L110)<br>response = client.get('/alerts', params={'from': '2005-06-14T17:00:00Z', 'to': '2005-06-14T16:00:00Z'}) (L112) | response.status\_code == 422 (L117) |
| **API\_ALERTS-06**<br>test\_invalid\_query\_parameters\_are\_rejected<br>L130–133 | Đầu vào/fixture: api, params.<br>Tham số 'params': 5 bộ; \[{'limit': 501}, {'severity': 'BAD'}, {'sort': 'ts\_epoch;DROP'}, {'min\_severity\_score': 5}, {'offse…<br>client, \_ = api (L131) | client.get('/alerts', params=params).status\_code == 422 (L133) |
| **API\_ALERTS-07**<br>test\_repeated\_severity\_parameters\_are\_passed\_as\_list<br>L136–142 | Đầu vào/fixture: api.<br>client, repository = api (L137)<br>response = client.get('/alerts?severity=HIGH&amp;severity=CRITICAL') (L139) | response.status\_code == 200 (L141)<br>repository.filters.severity == \['HIGH', 'CRITICAL'\] (L142) |
| **API\_ALERTS-08**<br>test\_postgres\_operational\_error\_returns\_safe\_503<br>L145–153 | Đầu vào/fixture: api.<br>client, repository = api (L146)<br>repository.error = psycopg.OperationalError('password must not leak') (L147)<br>response = client.get('/alerts') (L149) | response.status\_code == 503 (L151)<br>response.json() == {'detail': 'Không kết nối được PostgreSQL'} (L152)<br>'password' not in response.text (L153) |
| **API\_ALERTS-09**<br>test\_non\_finite\_min\_score\_is\_rejected<br>L157–163 | Đầu vào/fixture: api, value.<br>Tham số 'value': 3 bộ; \['nan', 'inf', '-inf'\]<br>client, repository = api (L158)<br>response = client.get('/alerts', params={'min\_score': value}) (L160) | response.status\_code == 422 (L162)<br>repository.filters is None (L163) |
| **API\_ALERTS-10**<br>test\_list\_uses\_default\_filters<br>L165–184 | Đầu vào/fixture: api.<br>client, repository = api (L166)<br>response = client.get('/alerts') (L168)<br>filters = repository.filters (L171) | response.status\_code == 200 (L170)<br>filters.from\_epoch is None (L173)<br>filters.to\_epoch is None (L174)<br>filters.source is None (L175)<br>filters.severity is None (L176)<br>filters.min\_severity\_score is None (L177)<br>filters.detector is None (L178)<br>filters.alert\_type is None (L179)<br>filters.status is None (L180)<br>filters.min\_score is None (L181)<br>+ 3 điều kiện khác trong thân hàm. |
| **API\_ALERTS-11**<br>test\_empty\_alert\_list\_returns\_empty\_items<br>L187–199 | Đầu vào/fixture: api.<br>client, repository = api (L188)<br>response = client.get('/alerts') (L191)<br>body = response.json() (L194) | response.status\_code == 200 (L193)<br>body\['total'\] == 0 (L196)<br>body\['items'\] == \[\] (L197)<br>body\['limit'\] == 50 (L198)<br>body\['offset'\] == 0 (L199) |
| **API\_ALERTS-12**<br>test\_list\_passes\_filters\_and\_pagination<br>L201–234 | Đầu vào/fixture: api.<br>client, repository = api (L202)<br>response = client.get('/alerts', params=params) (L217)<br>body = response.json() (L232) | response.status\_code == 200 (L219)<br>filters.source == 'bgl' (L222)<br>filters.detector == 'Isolation\_Forest' (L223)<br>filters.alert\_type == 'IF\_MULTIVARIATE' (L224)<br>filters.status == \['OPEN', 'ACK'\] (L225)<br>filters.min\_score == 0.75 (L226)<br>filters.min\_severity\_score == 3 (L227)<br>filters.sort == 'severity\_desc' (L228)<br>filters.limit == 25 (L229)<br>+ 3 điều kiện khác trong thân hàm. |

#### A.7.5 test_api_alert_detail.py

11 hàm. Detail, evidence, feedback và lỗi repository. Truy vết cấp file: FR-06.01–06.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_alert_detail.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_ALERT\_DETAIL-01**<br>test\_detail\_returns\_evidence\_playbook\_and\_loki\_query<br>L81–93 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L82)<br>response = client.get('/alerts/alert-1') (L84)<br>body = response.json() (L87) | response.status\_code == 200 (L86)<br>body\['evidence'\]\['window'\]\['duration\_sec'\] == 300 (L88)<br>body\['description'\] == 'Mô tả' (L89)<br>body\['playbook'\]\['playbook\_id'\] == 'PB-004' (L90)<br>body\['loki\_query'\]\['logql'\] == '{source="bgl"}' (L91)<br>body\['loki\_query'\]\['start'\] == '2005-06-14T16:05:00Z' (L92)<br>+ 1 điều kiện khác trong thân hàm. |
| **API\_ALERT\_DETAIL-02**<br>test\_unknown\_playbook\_gives\_null\_but\_alert\_still\_returned<br>L96–102 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L97)<br>body = client.get('/alerts/alert-2').json() (L99) | body\['playbook\_id'\] == 'PB-999' (L101)<br>body\['playbook'\] is None (L102) |
| **API\_ALERT\_DETAIL-03**<br>test\_without\_playbook\_loader\_playbook\_is\_null<br>L105–109 | Đầu vào/fixture: api.<br>client, \_, app = api (L106)<br>app.dependency\_overrides\[get\_playbook\_provider\] = lambda: NullPlaybookProvider() (L107) | client.get('/alerts/alert-1').json()\['playbook'\] is None (L109) |
| **API\_ALERT\_DETAIL-04**<br>test\_unknown\_alert\_returns\_404<br>L112–115 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L113) | client.get('/alerts/missing').status\_code == 404 (L115) |
| **API\_ALERT\_DETAIL-05**<br>test\_too\_long\_alert\_id\_returns\_422<br>L118–121 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L119) | client.get('/alerts/' + 'x' \* 65).status\_code == 422 (L121) |
| **API\_ALERT\_DETAIL-06**<br>test\_feedback\_updates\_only\_sent\_fields<br>L124–139 | Đầu vào/fixture: api.<br>client, repository, \_ = api (L125)<br>response = client.patch('/alerts/alert-1/feedback', json={'status': 'RESOLVED', 'operator\_label': 'FALSE\_POSITIVE', 'operator\_note': 'Bảo t… (L127)<br>body = response.json() (L133) | response.status\_code == 200 (L132)<br>body\['status'\] == 'RESOLVED' (L134)<br>body\['operator\_label'\] == 'FALSE\_POSITIVE' (L135)<br>body\['reviewed\_at'\].startswith('2026-12-09T13:00:00') (L136)<br>repository.updates == \[('alert-1', {'status': 'RESOLVED', 'operator\_label': 'FALSE\_POSITIVE', 'operator\_note': 'Bảo trì định kỳ'})\] (L137) |
| **API\_ALERT\_DETAIL-07**<br>test\_feedback\_null\_label\_clears\_it<br>L142–148 | Đầu vào/fixture: api.<br>client, repository, \_ = api (L143)<br>response = client.patch('/alerts/alert-1/feedback', json={'operator\_label': None}) (L145) | response.status\_code == 200 (L147)<br>repository.updates == \[('alert-1', {'operator\_label': None})\] (L148) |
| **API\_ALERT\_DETAIL-08**<br>test\_invalid\_feedback\_returns\_422\_without\_update<br>L162–168 | Đầu vào/fixture: api, payload.<br>Tham số 'payload': 6 bộ; \[{}, {'status': None}, {'status': 'CLOSED'}, {'operator\_label': 'MAYBE'}, {'score': 0.1}, {'operato…<br>client, repository, \_ = api (L163)<br>response = client.patch('/alerts/alert-1/feedback', json=payload) (L165) | response.status\_code == 422 (L167)<br>repository.updates == \[\] (L168) |
| **API\_ALERT\_DETAIL-09**<br>test\_feedback\_unknown\_alert\_returns\_404<br>L171–176 | Đầu vào/fixture: api.<br>client, \_, \_ = api (L172)<br>response = client.patch('/alerts/missing/feedback', json={'status': 'ACK'}) (L174) | response.status\_code == 404 (L176) |
| **API\_ALERT\_DETAIL-10**<br>test\_detail\_postgres\_error\_returns\_safe\_503<br>L178–195 | Đầu vào/fixture: api, monkeypatch.<br>client, repository, \_ = api (L179)<br>monkeypatch.setattr(repository, 'get\_alert', raise\_db\_error) (L186)<br>response = client.get('/alerts/alert-1') (L188) | response.status\_code == 503 (L190)<br>response.json() == {'detail': 'Không kết nối được PostgreSQL'} (L191)<br>'secret' not in response.text (L194)<br>'db.internal' not in response.text (L195) |
| **API\_ALERT\_DETAIL-11**<br>test\_feedback\_postgres\_error\_returns\_safe\_503<br>L198–218 | Đầu vào/fixture: api, monkeypatch.<br>client, repository, \_ = api (L199)<br>monkeypatch.setattr(repository, 'update\_feedback', raise\_db\_error) (L206)<br>response = client.patch('/alerts/alert-1/feedback', json={'status': 'ACK'}) (L208) | response.status\_code == 503 (L213)<br>response.json() == {'detail': 'Không kết nối được PostgreSQL'} (L214)<br>'secret' not in response.text (L217)<br>'db.internal' not in response.text (L218) |

#### A.7.6 test_api_alert_loki_bounds.py

4 hàm. Biên Loki và degrade an toàn. Truy vết cấp file: FR-06.01–06.03. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_api_alert_loki_bounds.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **API\_ALERT\_LOKI\_BOUNDS-01**<br>test\_out\_of\_range\_timestamp\_returns\_200\_without\_loki\_query<br>L89–94 | Đầu vào/fixture: client, alert\_id.<br>Tham số 'alert\_id': 2 bộ; \['year-9999', 'past-loki'\]<br>resp = client.get(f'/alerts/{alert\_id}') (L90)<br>body = resp.json() (L92) | resp.status\_code == 200 (L91)<br>body\['alert\_id'\] == alert\_id and body\['loki\_query'\] is None (L93)<br>body\['evidence'\]\['window'\]\['duration\_sec'\] == 300 (L94) |
| **API\_ALERT\_LOKI\_BOUNDS-02**<br>test\_fractional\_duration\_uses\_default\_window<br>L97–99 | Đầu vào/fixture: client.<br>q = client.get('/alerts/frac-duration').json()\['loki\_query'\] (L98) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (1118765100, 1118765400) (L99) |
| **API\_ALERT\_LOKI\_BOUNDS-03**<br>test\_dedup\_window\_end\_inclusive\_of\_last\_window<br>L102–104 | Đầu vào/fixture: client.<br>q = client.get('/alerts/dedup').json()\['loki\_query'\] (L103) | q\['start'\] == '2005-06-14T16:05:00Z' and q\['end'\] == '2005-06-14T16:25:00Z' (L104) |
| **API\_ALERT\_LOKI\_BOUNDS-04**<br>test\_high\_precision\_epoch\_not\_rounded\_and\_evidence\_stays\_numeric<br>L107–114 | Đầu vào/fixture: client.<br>body = client.get('/alerts/high-precision').json() (L108)<br>q = body\['loki\_query'\] (L109) | (q\['start\_epoch'\], q\['end\_epoch'\]) == (1118765400, 1118765700) (L111)<br>body\['evidence'\]\['window'\]\['ts\_epoch'\] == 1118765100.0 (L113)<br>body\['evidence'\]\['score\_detail'\] == \[0.75, 2\] (L114) |

### A.8. Grafana P6–P8 và nghiệm thu integration

#### A.8.1 test_grafana_provisioning.py

5 hàm. Dashboard inventory, provisioning và live smoke P12. Truy vết cấp file: FR-06.03; NFR-05.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_grafana_provisioning.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **GRAFANA\_PROVISIONING-01**<br>test\_dashboard\_inventory<br>L53–55 | set(DASHBOARDS) (L54)<br>(GRAFANA / 'dashboards').rglob('\*.json') (L54) | {p.stem for p in (GRAFANA / 'dashboards').rglob('\*.json')} == set(DASHBOARDS) (L54)<br>len(list((GRAFANA / 'dashboards').rglob('\*.json'))) == len(DASHBOARDS) (L55) |
| **GRAFANA\_PROVISIONING-02**<br>test\_portable\_dashboard\_contract<br>L59–96 | Đầu vào/fixture: uid.<br>Tham số 'uid': DASHBOARDS<br>panel\_ids, datasource, variables, time\_from = DASHBOARDS\[uid\] (L60)<br>dashboard = load\_dashboard(uid) (L61)<br>content = json.dumps(dashboard, ensure\_ascii=False) (L92) | dashboard\['uid'\] == uid (L63)<br>dashboard\['title'\] (L64)<br>dashboard\['schemaVersion'\] == 40 (L65)<br>dashboard.get('id') is None (L66)<br>dashboard\['timezone'\] == 'utc' (L67)<br>dashboard\['time'\] == {'from': time\_from, 'to': 'now'} (L68)<br>not {'\_\_inputs', '\_\_requires', 'dashboard', 'overwrite'} &amp; dashboard.keys() (L69)<br>+ 12 điều kiện khác trong thân hàm. |
| **GRAFANA\_PROVISIONING-03**<br>test\_providers\_and\_datasources\_match\_read\_only\_compose\_mounts<br>L99–136 | config = yaml.safe\_load((ROOT / 'docker-compose.yml').read\_text(encoding='utf-8')) (L100)<br>mount\_parts = \[mount.split(':') for mount in mounts\] (L112)<br>provided.append(uid) (L135) | len(datasources) == len(DATASOURCES) (L105)<br>{source\['uid'\]: source\['type'\] for source in datasources} == {'vnpt-postgres': 'postgres', 'vnpt-loki': 'loki'} (L106)<br>'./config/grafana/datasources.yaml:/etc/grafana/provisioning/datasources/vnpt.yaml:ro' in mounts (L109)<br>provider\_config\['apiVersion'\] == 1 (L116)<br>+ 10 điều kiện khác trong thân hàm. |
| **GRAFANA\_PROVISIONING-04**<br>test\_live\_dashboard\_inventory\_and\_datasources<br>L172–178 | Đầu vào/fixture: grafana\_api.<br>dashboards = grafana\_api('/api/search?type=dash-db') (L173)<br>datasources = grafana\_api('/api/datasources') (L175) | sorted((item\['uid'\] for item in dashboards)) == sorted(DASHBOARDS) (L174)<br>sorted((item\['uid'\] for item in datasources)) == sorted(DATASOURCES) (L176)<br>grafana\_api(f'/api/datasources/uid/{uid}/health')\['status'\] == 'OK' (L178) |
| **GRAFANA\_PROVISIONING-05**<br>test\_live\_provisioned\_json\_contract<br>L182–190 | Đầu vào/fixture: grafana\_api, uid.<br>Tham số 'uid': DASHBOARDS<br>result = grafana\_api(f'/api/dashboards/uid/{uid}') (L183)<br>source = load\_dashboard(uid) (L185)<br>actual = result\['dashboard'\] (L186) | result\['meta'\]\['provisioned'\] is True (L184)<br>assert\_source\_fields(value, actual\[key\], key) (L190) |

#### A.8.2 test_grafana_dedup.py

3 hàm. P7: drilldown dedup, Loki, quyền readonly. Truy vết cấp file: FR-04.04; FR-06.03; NFR-03.01. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_grafana_dedup.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **GRAFANA\_DEDUP-01**<br>test\_grafana\_drilldown\_for\_three\_deduplicated\_windows<br>L22–198 | Đầu vào/fixture: compose\_running.<br>windows = \[factory.create\_alert(alert\_id=f'{fixture}-{offset}', ts\_epoch=start + offset, source='bgl', detector='Baseline\_ZScore', alert\_ty… (L32)<br>merged, = AlertDeduplicator(window\_mins=15).deduplicate(windows) (L37)<br>normal\_evidence = json.loads(normal\['evidence'\]) (L39) | push.raise\_for\_status() (L71)<br>p6.raise\_for\_status() (L78)<br>p7.raise\_for\_status() (L80)<br>response.raise\_for\_status() (L91)<br>not result.get('error') (L93)<br>drilldown.path == '/d/p7-alert-detail' (L103)<br>parse\_qs(drilldown.query) == {'var-alert\_id': \[merged.alert\_id\], 'from': \[str(start \* 1000)\], 'to': \[str(end \* 1000)\]} (L104)<br>+ 34 điều kiện khác trong thân hàm. |
| **GRAFANA\_DEDUP-02**<br>test\_postgres\_loki\_bounds\_as\_readonly\_grafana\_user<br>L232–233 | Đầu vào/fixture: compose\_running, evidence, expected.<br>Tham số ('evidence', 'expected'): 13 bộ; no-evidence; missing-first; missing-last; reversed…<br>postgres\_loki\_bounds(1118765700, evidence) (L233) | postgres\_loki\_bounds(1118765700, evidence) == expected (L233) |
| **GRAFANA\_DEDUP-03**<br>test\_postgres\_loki\_whole\_second\_limits<br>L244–245 | Đầu vào/fixture: compose\_running, epoch, expected.<br>Tham số ('epoch', 'expected'): 6 bộ; lower-loki-bound; lower-loki-bound-minus-one; upper-loki-bound; upper-loki-bound-plus-one…<br>postgres\_loki\_bounds(epoch, {}) (L245) | postgres\_loki\_bounds(epoch, {}) == expected (L245) |

#### A.8.3 test_p6_alert_overview.py

4 hàm. P6: dashboard UTC, filters, 8 panels đối soát PG, drilldown, ACK. Truy vết cấp file: FR-06.03; FR-06.02. Nguồn: [mã nguồn tại tag](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_p6_alert_overview.py)

| **Mã TC / Tên hàm nguồn** | **Đầu vào / thao tác tiêu biểu (trích)** | **Kết quả kỳ vọng / oracle trích** |
| --- | --- | --- |
| **P6\_ALERT\_OVERVIEW-01**<br>test\_dashboard\_keeps\_utc\_filters\_and\_table\_drilldown<br>L46–60 | dashboard = json.loads(DASHBOARD.read\_text(encoding='utf-8')) (L47)<br>target = panel\['targets'\]\[0\] (L53)<br>table\_sql = next((panel\['targets'\]\[0\]\['rawSql'\] for panel in dashboard\['panels'\] if panel\['id'\] == 1)) (L57) | dashboard\['uid'\] == 'p6-sample-alerts' (L48)<br>dashboard\['timezone'\] == 'utc' (L49)<br>len(dashboard\['panels'\]) == 8 (L50)<br>\[variable\['allValue'\] for variable in dashboard\['templating'\]\['list'\]\] == \['NULL', 'NULL'\] (L51)<br>panel\['datasource'\]\['uid'\] == target\['datasource'\]\['uid'\] == 'vnpt-postgres' (L54)<br>+ 5 điều kiện khác trong thân hàm. |
| **P6\_ALERT\_OVERVIEW-02**<br>test\_all\_panels\_match\_postgresql<br>L118–143 | Đầu vào/fixture: live\_dashboard, start, end, sources, severities, total.<br>Tham số ('start', 'end', 'sources', 'severities', 'total'): 6 bộ; all-over-table-limit; single-source; single-severity; multi-values…<br>expected = db.execute('\\n SELECT alert\_id, ts\_epoch, detector, severity, status\\n FROM public.alerts\\n WHERE ts\_epoch &gt;= %(start)s AND ts\_e… (L120) | len(expected) == total (L128)<br>result\[panel\_id\] == \[{'Cảnh báo': count}\] (L136)<br>result\[7\] == \[{severity: severity\_counts\[severity\] for severity in SEVERITIES}\] (L137)<br>{row\['Detector'\]: row\['Cảnh báo'\] for row in result\[8\]} == Counter((row\['detector'\] for row in expected)) (L138)<br>+ 3 điều kiện khác trong thân hàm. |
| **P6\_ALERT\_OVERVIEW-03**<br>test\_historical\_alert\_drilldown\_with\_relative\_p7\_default<br>L146–168 | Đầu vào/fixture: live\_dashboard.<br>row = query\_panel(http, grafana, panels\[1\], START, END, \['bgl'\], None)\[0\] (L148)<br>params = parse\_qs(detail.query) (L150)<br>response = http.get(grafana + '/api/dashboards/uid/p7-alert-detail', timeout=10) (L157) | detail.path == '/d/p7-alert-detail' (L151)<br>params\['var-alert\_id'\] == \[row\['alert\_id'\]\] (L152)<br>START &lt;= start &lt; end &lt;= END (L154)<br>http.get(grafana + row\['detail\_url'\], timeout=10).raise\_for\_status() (L155)<br>response.raise\_for\_status() (L158)<br>dashboard\['time'\] == {'from': 'now-24h', 'to': 'now'} (L160)<br>len(summary) == 1 (L166)<br>+ 2 điều kiện khác trong thân hàm. |
| **P6\_ALERT\_OVERVIEW-04**<br>test\_ack\_updates\_open\_kpi\_and\_table<br>L171–202 | Đầu vào/fixture: live\_dashboard.<br>\_, http, grafana, panels = live\_dashboard (L174)<br>alert\_id = 'p6-overview-240' (L175)<br>opened = panel\_rows(3)\[0\]\['Cảnh báo'\] (L184) | alert\_status() == 'OPEN' (L183)<br>db.execute(update, ('ACK', alert\_id, 'OPEN')).rowcount == 1 (L196)<br>alert\_status() == 'ACK' (L198)<br>panel\_rows(3) == \[{'Cảnh báo': opened - 1}\] (L199)<br>panel\_rows(2) == \[{'Cảnh báo': 240}\] (L200)<br>db.execute(update, ('OPEN', alert\_id, 'ACK')).rowcount == 1 (L202) |

## Phụ lục B. Tài liệu tham chiếu và biểu mẫu bổ sung

1\. K16 – Test Plan và giao thức T7–T9: [docs/test_plan.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md)

2\. K17 – BGL Freeze Manifest: [docs/bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/bgl_freeze_manifest.md)

3\. K1 – Evaluation Framework: [docs/evaluation_framework.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/evaluation_framework.md)

4\. Phân tích và thiết kế hệ thống – FR/NFR: [docs/system_analysis_and_design.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/system_analysis_and_design.md)

5\. Experiment Configuration: [config/experiment.yaml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/config/experiment.yaml)

6\. Detection Configuration: [config/detection.yaml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/config/detection.yaml)

7\. CI Workflow: [.github/workflows/ci.yml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/.github/workflows/ci.yml)

8\. CI smoke test: [scripts/ci_smoke_test.py](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/scripts/ci_smoke_test.py)

[9. T6 – mã test synthetic fault injection](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/tests/test_synthetic_fault_injection.py)

[10. T7 – báo cáo đánh giá độc lập và PR \#133](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_independent_evaluation.md)

[11. T7 – Zero Data Leakage manifest](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/t7_zero_leakage_manifest.json)

[12. T7 – dữ liệu thực nghiệm Mean ± Std](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/f32180f63ab9bb1f871ae397f262932dc315f48b/reports/evaluation/evaluation_mean_std_summary.csv)

[13. T8 – báo cáo benchmark và audit](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/2907d41f1928e3e683606a7583e8da6aa7109d25/reports/evaluation/t8_benchmark_comparison.md)

[14. T9 – báo cáo FP/FN chi tiết](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/6f9b13359dc9925d858e979ac68d11a7e1fc35ac/reports/evaluation/t9_fp_fn_analysis.md)

[15. CI T8 – bốn job kiểm thử](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52159847259)

[16. CI T9 – bốn job kiểm thử](https://github.com/anhkiet7879/detect-anomaly-network-log/actions/runs/52167132364)

Bổ sung nguồn bằng chứng T6–T9 (đối chiếu tại ngày 29/12/2026). Kết quả từ hồ sơ freeze, artifact đã công bố và CI, không phải một lượt chạy lại toàn bộ suite trong quá trình lập tài liệu v3.0.

### Phiếu xác nhận (điền sau khi có đủ artifact)

Bảng B.1. Xác nhận nghiệm thu

| **Vai trò** | **Họ tên / ngày / chữ ký / kết luận** |
| --- | --- |
| **Independent Tester** | Lý Duy Khang – Technical PASS T6–T9; \[Ngày/chữ ký xác nhận\] |
| **Leader** | Anh Kiệt – PR \#133 đã merge; T8/T9 \[xác nhận sau review\] |
| **Giảng viên/Mentor** |  |

[^1]: Nhóm đề tài N3.10, [docs/test_plan.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md), §1–4, tag bgl-freeze-v1.0.

[^2]: Nhóm đề tài N3.10, [.github/workflows/ci.yml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/.github/workflows/ci.yml), lint-and-config, unit-tests, integration-postgres-smoke, docker-build-check, tag bgl-freeze-v1.0.

[^3]: Nhóm đề tài N3.10, [.github/workflows/ci.yml](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/.github/workflows/ci.yml), bốn job kiểm thử, tag bgl-freeze-v1.0.

[^4]: Nhóm đề tài N3.10, [docs/test_plan.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/test_plan.md), §3.1–3.2 (bản cập nhật sau review PR \#132), tag bgl-freeze-v1.0.

[^5]: Nhóm đề tài N3.10, [docs/bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/bgl_freeze_manifest.md), §1–2, tag bgl-freeze-v1.0.

[^6]: Nhóm đề tài N3.10, [docs/bgl_freeze_manifest.md](https://github.com/anhkiet7879/detect-anomaly-network-log/blob/ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6/docs/bgl_freeze_manifest.md), §3 – kiểm thử, kiểm toán, tag bgl-freeze-v1.0.
