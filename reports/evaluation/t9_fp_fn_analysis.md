# T9 — Báo cáo phân tích lỗi False Positive và False Negative

## 1. Thông tin chung

| Hạng mục | Nội dung |
|---|---|
| Đề tài | N3.10 – Phát hiện bất thường trong log và dữ liệu vận hành mạng |
| Đơn vị | UTH – VNPT NET |
| Công việc | T9 – Issue #58 |
| Người thực hiện | Lý Duy Khang |
| Vai trò | Independent Tester |
| Ngày thực hiện | 28/12/2026 |
| Nhánh | `feat/t9-fp-fn-analysis` |
| Freeze tag | `bgl-freeze-v1.0` |
| Freeze commit | `ccf8627eecc7e2ebc66e58d9747459b8a1bf93d6` |
| Nguồn dự đoán | T7 – PR #133 đã merge |
| Trạng thái | Technical PASS – Chờ reviewer nghiệm thu |

## 2. Mục tiêu và phương pháp

T9 phân tích các trường hợp cảnh báo nhầm (FP) và bỏ sót
bất thường (FN) của Rule_FATAL, Baseline_ZScore và Isolation Forest.

Nguồn phân tích là 504.126 bản ghi dự đoán từ 7 kịch bản,
13 folds và 39 nhóm detector-fold của T7.

Phương pháp lựa chọn:

- Tối đa 5 FP và 5 FN cho mỗi detector.
- Loại trùng timestamp trong từng nhóm detector và loại lỗi.
- Phân tầng theo đặc điểm severity.
- Lựa chọn FP theo các vị trí phân bố số lượng log.
- Lựa chọn FN ưu tiên các tổ hợp alert type khác nhau.
- Không sử dụng anomaly score để xếp hạng và chọn mẫu.
- Giữ nguyên scenario và fold của dự đoán được chọn.

Đây là lấy mẫu có chủ đích phục vụ phân tích chuyên sâu,
không phải lấy mẫu ngẫu nhiên đại diện thống kê cho BGL.

Không huấn luyện lại mô hình hoặc điều chỉnh threshold.

## 3. Thống kê toàn bộ lỗi trên dữ liệu T7

| Detector | Loại lỗi | Lượt dự đoán lỗi | Cửa sổ lỗi duy nhất | Mẫu được chọn |
| --- | --- | --- | --- | --- |
| Rule_FATAL | FP | 1539 | 379 | 5 |
| Rule_FATAL | FN | 54 | 12 | 5 |
| Baseline_ZScore | FP | 1014 | 250 | 5 |
| Baseline_ZScore | FN | 2131 | 598 | 5 |
| Isolation_Forest | FP | 132 | 47 | 5 |
| Isolation_Forest | FN | 2086 | 568 | 5 |

Các kịch bản có thể sử dụng những cửa sổ Test trùng nhau.
Do đó, lượt dự đoán lỗi không được diễn giải thành số
sự cố độc lập.

## 4. Kiểm chứng dữ liệu và quyết định

- Trích xuất 30 trường hợp trên 25 cửa sổ duy nhất.
- Truy xuất 15.794 dòng log gốc đã parse.
- Tái tính 20 đặc trưng trên mỗi cửa sổ.
- Đối chiếu ground truth và feature: PASS.
- Khôi phục 13 tập Train sạch và xác minh timestamp hash.
- Kiểm chứng 168.042 dự đoán Rule_FATAL.
- Kiểm chứng 168.042 dự đoán Baseline_ZScore.
- Kiểm tra tính nhất quán của Isolation Forest: 13/13 folds.

Rule_FATAL sử dụng điều kiện `f_sev_FATAL > 0`.

Baseline_ZScore sử dụng log1p(f_n_logs), Median và MAD
trên các cửa sổ Train sạch không rỗng. Điểm được chặn
không âm và cảnh báo khi score > 3.

Isolation Forest sử dụng 20 đặc trưng Bộ A và score_quantile
bằng 0.99 trên Train của từng fold.

Ngưỡng chính xác của từng fold Isolation Forest không có
trong artifact T7. T9 chỉ kiểm tra khoảng ngưỡng tương thích
với dự đoán lưu trữ, không tái huấn luyện hoặc sử dụng
khoảng này để thay đổi quyết định của mô hình.

## 5. Phân tích chi tiết 30 trường hợp

### Detector: Rule_FATAL

#### RF-FP-01

- Scenario: `expanding_cv`, fold 0.
- Cửa sổ UTC: 2005-09-19T05:45:00Z (epoch 1127108700).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 256.000000000.
- Số log: 256; dòng có nhãn bất thường: 0.
- Severity: FATAL: 256.
- Component: APP: 256.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3389871, severity FATAL, component APP, GT=0: ` ciod: Error loading /home/spelce1/HPCC_IBM/TomAndJeff/bin/untested_copro/untested_copro.rts: invalid or missing program image, Permission denied `

**Phân tích nguyên nhân:**

Cửa sổ có 256 dòng FATAL nên luật f_sev_FATAL > 0 kích hoạt cảnh báo. Tuy nhiên, không có dòng log nào mang nhãn bất thường của BGL. Đây là sự khác biệt giữa điều kiện severity của luật và ground truth, không phải bằng chứng khẳng định sự kiện vận hành vô hại.

**Đối chiếu dữ liệu:** PASS.

#### RF-FP-02

- Scenario: `expanding_cv`, fold 0.
- Cửa sổ UTC: 2005-09-20T03:10:00Z (epoch 1127185800).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 32.000000000.
- Số log: 32; dòng có nhãn bất thường: 0.
- Severity: FATAL: 32.
- Component: APP: 32.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3393755, severity FATAL, component APP, GT=0: ` ciod: LOGIN chdir(/home/loewe/romio_tests) failed: No such file or directory `

**Phân tích nguyên nhân:**

Cửa sổ có 32 dòng FATAL nên luật f_sev_FATAL > 0 kích hoạt cảnh báo. Tuy nhiên, không có dòng log nào mang nhãn bất thường của BGL. Đây là sự khác biệt giữa điều kiện severity của luật và ground truth, không phải bằng chứng khẳng định sự kiện vận hành vô hại.

**Đối chiếu dữ liệu:** PASS.

#### RF-FP-03

- Scenario: `expanding_cv`, fold 1.
- Cửa sổ UTC: 2005-10-05T11:05:00Z (epoch 1128510300).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 1024.000000000.
- Số log: 1033; dòng có nhãn bất thường: 0.
- Severity: FATAL: 1024, INFO: 9.
- Component: APP: 1024, KERNEL: 9.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3550108, severity FATAL, component APP, GT=0: ` ciod: Error loading /home/spelce1/HPCC_IBM/Urgent/VNM/64K/vnm.rts: invalid or missing program image, Permission denied `

**Phân tích nguyên nhân:**

Cửa sổ có 1024 dòng FATAL nên luật f_sev_FATAL > 0 kích hoạt cảnh báo. Tuy nhiên, không có dòng log nào mang nhãn bất thường của BGL. Đây là sự khác biệt giữa điều kiện severity của luật và ground truth, không phải bằng chứng khẳng định sự kiện vận hành vô hại.

**Đối chiếu dữ liệu:** PASS.

#### RF-FP-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-10-18T11:00:00Z (epoch 1129633200).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 1.000000000.
- Số log: 1; dòng có nhãn bất thường: 0.
- Severity: FATAL: 1.
- Component: KERNEL: 1.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3622253, severity FATAL, component KERNEL, GT=0: ` Kill job 46514 timed out. Block freed. `

**Phân tích nguyên nhân:**

Cửa sổ có 1 dòng FATAL nên luật f_sev_FATAL > 0 kích hoạt cảnh báo. Tuy nhiên, không có dòng log nào mang nhãn bất thường của BGL. Đây là sự khác biệt giữa điều kiện severity của luật và ground truth, không phải bằng chứng khẳng định sự kiện vận hành vô hại.

**Đối chiếu dữ liệu:** PASS.

#### RF-FP-05

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-04T18:20:00Z (epoch 1131128400).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 8.000000000.
- Số log: 8; dòng có nhãn bất thường: 0.
- Severity: FATAL: 8.
- Component: APP: 8.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3975525, severity FATAL, component APP, GT=0: ` ciod: Error loading /g/g23/fady/csar/codes/Vicar3d/VICAR3DP_1.2/vicar3dp_1.2: invalid or missing program image, No such file or directory `

**Phân tích nguyên nhân:**

Cửa sổ có 8 dòng FATAL nên luật f_sev_FATAL > 0 kích hoạt cảnh báo. Tuy nhiên, không có dòng log nào mang nhãn bất thường của BGL. Đây là sự khác biệt giữa điều kiện severity của luật và ground truth, không phải bằng chứng khẳng định sự kiện vận hành vô hại.

**Đối chiếu dữ liệu:** PASS.

#### RF-FN-01

- Scenario: `expanding_cv`, fold 0.
- Cửa sổ UTC: 2005-09-01T04:55:00Z (epoch 1125550500).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.000000000.
- Số log: 2; dòng có nhãn bất thường: 1.
- Severity: FAILURE: 1, INFO: 1.
- Component: BGLMASTER: 1, MMCS: 1.
- Alert type: MASABNORM.
- Episode giao với cửa sổ: 309.

**Log minh chứng:**
- Line 3309456, severity FAILURE, component BGLMASTER, GT=1: ` mmcs_server exited abnormally due to signal: Segmentation fault `
- Line 3309457, severity INFO, component MMCS, GT=0: ` mmcs_db_server has been started: ./mmcs_db_server --useDatabase BGL --dbproperties serverdb.properties --iolog /bgl/BlueLight/logs/BGL --reconnect-blocks all `

**Phân tích nguyên nhân:**

Cửa sổ có 1 dòng FAILURE và 1 dòng được gắn nhãn bất thường (MASABNORM), nhưng không có FATAL. Do đó score của luật bằng 0 và cửa sổ bị bỏ sót. Cơ chế lỗi đã được xác minh.

**Đối chiếu dữ liệu:** PASS.

#### RF-FN-02

- Scenario: `expanding_cv`, fold 0.
- Cửa sổ UTC: 2005-09-23T14:30:00Z (epoch 1127485800).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.000000000.
- Số log: 3; dòng có nhãn bất thường: 2.
- Severity: FAILURE: 2, SEVERE: 1.
- Component: MONITOR: 2, HARDWARE: 1.
- Alert type: MONNULL|MONPOW.
- Episode giao với cửa sổ: 432.

**Log minh chứng:**
- Line 3499654, severity FAILURE, component MONITOR, GT=1: ` monitor caught java.lang.UnsupportedOperationException: power module U68 not present and is stopping `
- Line 3499653, severity SEVERE, component HARDWARE, GT=0: ` NodeCard power module U68 is not accessible `

**Phân tích nguyên nhân:**

Cửa sổ có 2 dòng FAILURE và 2 dòng được gắn nhãn bất thường (MONNULL|MONPOW), nhưng không có FATAL. Do đó score của luật bằng 0 và cửa sổ bị bỏ sót. Cơ chế lỗi đã được xác minh.

**Đối chiếu dữ liệu:** PASS.

#### RF-FN-03

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-01T18:00:00Z (epoch 1130868000).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.000000000.
- Số log: 8; dòng có nhãn bất thường: 1.
- Severity: INFO: 7, FAILURE: 1.
- Component: MMCS: 5, BGLMASTER: 3.
- Alert type: MASNORM.
- Episode giao với cửa sổ: 554.

**Log minh chứng:**
- Line 3688977, severity FAILURE, component BGLMASTER, GT=1: ` mmcs_server exited normally with exit code 1 `
- Line 3688974, severity INFO, component BGLMASTER, GT=0: ` BGLMaster has been started: ./BGLMaster --consoleip 127.0.0.1 --consoleport 32035 --configfile bglmaster.init --autorestart y `

**Phân tích nguyên nhân:**

Cửa sổ có 1 dòng FAILURE và 1 dòng được gắn nhãn bất thường (MASNORM), nhưng không có FATAL. Do đó score của luật bằng 0 và cửa sổ bị bỏ sót. Cơ chế lỗi đã được xác minh.

**Đối chiếu dữ liệu:** PASS.

#### RF-FN-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-07T22:35:00Z (epoch 1131402900).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.000000000.
- Số log: 41; dòng có nhãn bất thường: 1.
- Severity: ERROR: 27, FAILURE: 13, SEVERE: 1.
- Component: MMCS: 27, MONITOR: 13, HARDWARE: 1.
- Alert type: MONPOW.
- Episode giao với cửa sổ: 565.

**Log minh chứng:**
- Line 4057132, severity FAILURE, component MONITOR, GT=1: ` No power module U58 found found on link card `
- Line 4057124, severity FAILURE, component MONITOR, GT=0: ` Link PGOOD error latched on link card `

**Phân tích nguyên nhân:**

Cửa sổ có 13 dòng FAILURE và 1 dòng được gắn nhãn bất thường (MONPOW), nhưng không có FATAL. Do đó score của luật bằng 0 và cửa sổ bị bỏ sót. Cơ chế lỗi đã được xác minh.

**Đối chiếu dữ liệu:** PASS.

#### RF-FN-05

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-18T15:55:00Z (epoch 1132329300).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.000000000.
- Số log: 301; dòng có nhãn bất thường: 1.
- Severity: FAILURE: 265, INFO: 36.
- Component: MONITOR: 265, KERNEL: 32, MMCS: 3, BGLMASTER: 1.
- Alert type: MONILL.
- Episode giao với cửa sổ: 604.

**Log minh chứng:**
- Line 4226589, severity FAILURE, component MONITOR, GT=1: ` monitor caught java.lang.IllegalStateException: while executing CONTROL Operation caught java.io.EOFException and is stopping `
- Line 4226590, severity FAILURE, component MONITOR, GT=0: ` monitor caught java.lang.IllegalStateException: while executing I2C Operation caught java.net.SocketException: Broken pipe and is stopping `

**Phân tích nguyên nhân:**

Cửa sổ có 265 dòng FAILURE và 1 dòng được gắn nhãn bất thường (MONILL), nhưng không có FATAL. Do đó score của luật bằng 0 và cửa sổ bị bỏ sót. Cơ chế lỗi đã được xác minh.

**Đối chiếu dữ liệu:** PASS.

### Detector: Baseline_ZScore

#### ZS-FP-01

- Scenario: `expanding_cv`, fold 0.
- Cửa sổ UTC: 2005-09-20T19:20:00Z (epoch 1127244000).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 3.102303078.
- Số log: 2225; dòng có nhãn bất thường: 0.
- Severity: INFO: 2224, SEVERE: 1.
- Component: DISCOVERY: 2225.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3464723, severity SEVERE, component DISCOVERY, GT=0: ` Expected 10 active FanModules, but found 9 ( Found J300 J301 J302 J303 J304 J305 J306 J307 J308 ). `

**Phân tích nguyên nhân:**
- Median(log1p): 1.945910149; MAD hoặc fallback: 1.252762968; robust scale: 1.857346377.

Với 2225 dòng log, điểm robust Z-score tái tính bằng 3.102303, vượt ngưỡng 3.0. Detector nhận diện sự gia tăng số lượng log so với Train sạch nhưng không phân biệt được trạng thái theo nhãn BGL.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FP-02

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-09T20:35:00Z (epoch 1134160500).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 3.478891034.
- Số log: 1733; dòng có nhãn bất thường: 0.
- Severity: FATAL: 1733.
- Component: APP: 1733.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4666076, severity FATAL, component APP, GT=0: ` ciod: Error loading /bgl/apps/SWL/stability/MDCASK/WORK/1332/inferno: invalid or missing program image, Permission denied `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Với 1733 dòng log, điểm robust Z-score tái tính bằng 3.478891, vượt ngưỡng 3.0. Detector nhận diện sự gia tăng số lượng log so với Train sạch nhưng không phân biệt được trạng thái theo nhãn BGL.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FP-03

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-10-31T13:50:00Z (epoch 1130766600).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 3.338697629.
- Số log: 1379; dòng có nhãn bất thường: 0.
- Severity: INFO: 1379.
- Component: KERNEL: 1379.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3678282, severity INFO, component KERNEL, GT=0: ` 16 ddr errors(s) detected and corrected on rank 0, symbol 31, bit 7 `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Với 1379 dòng log, điểm robust Z-score tái tính bằng 3.338698, vượt ngưỡng 3.0. Detector nhận diện sự gia tăng số lượng log so với Train sạch nhưng không phân biệt được trạng thái theo nhãn BGL.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FP-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-04T00:50:00Z (epoch 1131065400).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 3.039730677.
- Số log: 847; dòng có nhãn bất thường: 0.
- Severity: INFO: 847.
- Component: KERNEL: 847.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 3876430, severity INFO, component KERNEL, GT=0: ` 2354412 floating point alignment exceptions `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Với 847 dòng log, điểm robust Z-score tái tính bằng 3.039731, vượt ngưỡng 3.0. Detector nhận diện sự gia tăng số lượng log so với Train sạch nhưng không phân biệt được trạng thái theo nhãn BGL.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FP-05

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-11T07:00:00Z (epoch 1131692400).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 4.143746841.
- Số log: 5120; dòng có nhãn bất thường: 0.
- Severity: INFO: 5120.
- Component: KERNEL: 5120.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4174630, severity INFO, component KERNEL, GT=0: ` 508215 floating point alignment exceptions `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Với 5120 dòng log, điểm robust Z-score tái tính bằng 4.143747, vượt ngưỡng 3.0. Detector nhận diện sự gia tăng số lượng log so với Train sạch nhưng không phân biệt được trạng thái theo nhãn BGL.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FN-01

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-07T22:35:00Z (epoch 1131402900).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 1.194687542.
- Số log: 41; dòng có nhãn bất thường: 1.
- Severity: ERROR: 27, FAILURE: 13, SEVERE: 1.
- Component: MMCS: 27, MONITOR: 13, HARDWARE: 1.
- Alert type: MONPOW.
- Episode giao với cửa sổ: 565.

**Log minh chứng:**
- Line 4057132, severity FAILURE, component MONITOR, GT=1: ` No power module U58 found found on link card `
- Line 4057124, severity FAILURE, component MONITOR, GT=0: ` Link PGOOD error latched on link card `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Mặc dù cửa sổ chứa 1 dòng bất thường và 0 dòng FATAL, điểm robust Z-score chỉ đạt 1.194688, không vượt ngưỡng 3.0. Vì detector chỉ dùng f_n_logs, thông tin severity và alert type không tham gia quyết định trực tiếp.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FN-02

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-03T22:50:00Z (epoch 1133650200).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 2.262216508.
- Số log: 238; dòng có nhãn bất thường: 236.
- Severity: FATAL: 236, FAILURE: 1, INFO: 1.
- Component: APP: 235, BGLMASTER: 1, KERNEL: 1, MMCS: 1.
- Alert type: APPSEV|MASABNORM.
- Episode giao với cửa sổ: 670.

**Log minh chứng:**
- Line 4606935, severity FATAL, component APP, GT=1: ` ciod: Error reading message prefix on CioStream socket to 172.16.96.116:57284, Link has been severed `
- Line 4606934, severity FATAL, component KERNEL, GT=0: ` Kill job 54470 timed out. Block freed. `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Mặc dù cửa sổ chứa 236 dòng bất thường và 236 dòng FATAL, điểm robust Z-score chỉ đạt 2.262217, không vượt ngưỡng 3.0. Vì detector chỉ dùng f_n_logs, thông tin severity và alert type không tham gia quyết định trực tiếp.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FN-03

- Scenario: `expanding_cv`, fold 1.
- Cửa sổ UTC: 2005-10-01T18:00:00Z (epoch 1128189600).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 1.736118737.
- Số log: 175; dòng có nhãn bất thường: 3.
- Severity: FATAL: 123, INFO: 52.
- Component: KERNEL: 175.
- Alert type: KERNMC|KERNRTSP.
- Episode giao với cửa sổ: 463.

**Log minh chứng:**
- Line 3532872, severity FATAL, component KERNEL, GT=1: ` machine check interrupt (bit=0x06): L3 major internal error `
- Line 3532889, severity FATAL, component KERNEL, GT=0: ` instruction address: 0x0001f0b8 `

**Phân tích nguyên nhân:**
- Median(log1p): 1.945910149; MAD hoặc fallback: 1.252762968; robust scale: 1.857346377.

Mặc dù cửa sổ chứa 3 dòng bất thường và 123 dòng FATAL, điểm robust Z-score chỉ đạt 1.736119, không vượt ngưỡng 3.0. Vì detector chỉ dùng f_n_logs, thông tin severity và alert type không tham gia quyết định trực tiếp.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FN-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-10-23T07:25:00Z (epoch 1130052300).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 1.582566492.
- Số log: 78; dòng có nhãn bất thường: 1.
- Severity: INFO: 53, FATAL: 25.
- Component: KERNEL: 78.
- Alert type: KERNMC.
- Episode giao với cửa sổ: 524.

**Log minh chứng:**
- Line 3641971, severity FATAL, component KERNEL, GT=1: ` machine check interrupt `
- Line 3641972, severity FATAL, component KERNEL, GT=0: ` instruction address: 0x0014b200 `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Mặc dù cửa sổ chứa 1 dòng bất thường và 25 dòng FATAL, điểm robust Z-score chỉ đạt 1.582566, không vượt ngưỡng 3.0. Vì detector chỉ dùng f_n_logs, thông tin severity và alert type không tham gia quyết định trực tiếp.

**Đối chiếu dữ liệu:** PASS.

#### ZS-FN-05

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-04T20:05:00Z (epoch 1133726700).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 2.074360987.
- Số log: 175; dòng có nhãn bất thường: 175.
- Severity: FATAL: 175.
- Component: KERNEL: 175.
- Alert type: KERNMNTF.
- Episode giao với cửa sổ: 675.

**Log minh chứng:**
- Line 4617645, severity FATAL, component KERNEL, GT=1: ` Lustre mount FAILED : bglio608 : block_id : location `

**Phân tích nguyên nhân:**
- Median(log1p): 1.791759469; MAD hoặc fallback: 1.098612289; robust scale: 1.628802579.

Mặc dù cửa sổ chứa 175 dòng bất thường và 175 dòng FATAL, điểm robust Z-score chỉ đạt 2.074361, không vượt ngưỡng 3.0. Vì detector chỉ dùng f_n_logs, thông tin severity và alert type không tham gia quyết định trực tiếp.

**Đối chiếu dữ liệu:** PASS.

### Detector: Isolation_Forest

#### IF-FP-01

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-15T17:45:00Z (epoch 1132076700).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 0.702563476.
- Số log: 901; dòng có nhãn bất thường: 0.
- Severity: INFO: 250, WARNING: 223, ERROR: 214, SEVERE: 214.
- Component: DISCOVERY: 892, HARDWARE: 9.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4207013, severity ERROR, component DISCOVERY, GT=0: ` Node card status: no ALERTs are active. Clock Mode is Low. Clock Select is Midplane. Phy JTAG Reset is asserted. ASIC JTAG Reset is asserted. Temperature Mask is not active. No temperature error. Temperature Limit Error Latch is clear. PGOOD IS NOT ASSERTED. PGOOD ERROR LATCH IS ACTIVE. MPGOOD IS NOT OK. MPGOOD ERROR LATCH IS ACTIVE. The 2.5 volt rail is OK. The 1.5 volt rail is OK. `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65698977148821414, 0.65800891243342541).
- Có 4 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_sev_WARNING=223 (Train q01–q99: 0.00–57.95); f_sev_SEVERE=214 (Train q01–q99: 0.00–55.00); f_sev_ERROR=214 (Train q01–q99: 0.00–57.00); f_comp_DISCOVERY=892 (Train q01–q99: 0.00–236.95).

Score lưu trữ tương thích với quyết định phát cảnh báo nhưng ground truth bằng 0. Bằng chứng đặc trưng cung cấp bối cảnh thống kê về cửa sổ, không xác định được chính xác feature gây ra quyết định.

**Đối chiếu dữ liệu:** PASS.

#### IF-FP-02

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-11-29T00:25:00Z (epoch 1133223900).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 0.702880821.
- Số log: 87; dòng có nhãn bất thường: 0.
- Severity: WARNING: 39, ERROR: 31, SEVERE: 15, INFO: 2.
- Component: DISCOVERY: 47, HARDWARE: 24, MMCS: 16.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4304362, severity ERROR, component MMCS, GT=0: ` Ido packet timeout `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65901478787403467, 0.65945237548250424).
- Có 3 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_n_components=3 (Train q01–q99: 1.00–2.00); f_comp_HARDWARE=24 (Train q01–q99: 0.00–8.00); f_comp_MMCS=16 (Train q01–q99: 0.00–1.00).

Score lưu trữ tương thích với quyết định phát cảnh báo nhưng ground truth bằng 0. Bằng chứng đặc trưng cung cấp bối cảnh thống kê về cửa sổ, không xác định được chính xác feature gây ra quyết định.

**Đối chiếu dữ liệu:** PASS.

#### IF-FP-03

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-06T13:50:00Z (epoch 1133877000).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 0.708638778.
- Số log: 1033; dòng có nhãn bất thường: 0.
- Severity: FATAL: 1016, WARNING: 17.
- Component: APP: 1016, HARDWARE: 17.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4625237, severity FATAL, component APP, GT=0: ` ciod: Error loading /bgl/apps/SWL/functional/linpack-128x512-rel2/xhpl.500: invalid or missing program image, Permission denied `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65901478787403467, 0.65945237548250424).
- Có 3 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_sev_FATAL=1016 (Train q01–q99: 0.00–330.00); f_comp_APP=1016 (Train q01–q99: 0.00–256.00); f_comp_HARDWARE=17 (Train q01–q99: 0.00–8.00).

Score lưu trữ tương thích với quyết định phát cảnh báo nhưng ground truth bằng 0. Bằng chứng đặc trưng cung cấp bối cảnh thống kê về cửa sổ, không xác định được chính xác feature gây ra quyết định.

**Đối chiếu dữ liệu:** PASS.

#### IF-FP-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-12-03T17:15:00Z (epoch 1133630100).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 0.660404857.
- Số log: 7; dòng có nhãn bất thường: 0.
- Severity: INFO: 7.
- Component: CMCS: 3, MMCS: 3, BGLMASTER: 1.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4601958, severity INFO, component BGLMASTER, GT=0: ` BGLMaster has been started: ./BGLMaster --consoleip 127.0.0.1 --consoleport 32035 --configfile bglmaster.init --autorestart y --db2profile /u/bgdb2cli/sqllib/db2profile --dbproperties db.properties `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65698977148821414, 0.65800891243342541).
- Có 4 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_n_components=3 (Train q01–q99: 1.00–2.00); f_comp_BGLMASTER=1 (Train q01–q99: 0.00–0.00); f_comp_CMCS=3 (Train q01–q99: 0.00–0.00); f_comp_MMCS=3 (Train q01–q99: 0.00–1.00).

Score lưu trữ tương thích với quyết định phát cảnh báo nhưng ground truth bằng 0. Bằng chứng đặc trưng cung cấp bối cảnh thống kê về cửa sổ, không xác định được chính xác feature gây ra quyết định.

**Đối chiếu dữ liệu:** PASS.

#### IF-FP-05

- Scenario: `expanding_cv`, fold 3.
- Cửa sổ UTC: 2005-12-03T17:40:00Z (epoch 1133631600).
- Ground truth / Prediction: 0 / 1.
- Anomaly score: 0.659094057.
- Số log: 92; dòng có nhãn bất thường: 0.
- Severity: WARNING: 49, INFO: 43.
- Component: HARDWARE: 49, DISCOVERY: 43.
- Alert type: Không có.
- Episode giao với cửa sổ: Không có.

**Log minh chứng:**
- Line 4602197, severity WARNING, component HARDWARE, GT=0: ` PrepareForService shutting down Node card(mLctn(R45-M0-N6), mCardSernum(203231503833343000000000594c31304b34323738303952), mLp(FF:F2:9F:16:EA:80:00:0D:60:E9:15:7F), mIp(10.4.0.123), mType(4)) as part of Service Action 653 `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65048899356532319, 0.6545365793666168).
- Có 1 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_comp_HARDWARE=49 (Train q01–q99: 0.00–8.00).

Score lưu trữ tương thích với quyết định phát cảnh báo nhưng ground truth bằng 0. Bằng chứng đặc trưng cung cấp bối cảnh thống kê về cửa sổ, không xác định được chính xác feature gây ra quyết định.

**Đối chiếu dữ liệu:** PASS.

#### IF-FN-01

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-11-07T22:35:00Z (epoch 1131402900).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.616510526.
- Số log: 41; dòng có nhãn bất thường: 1.
- Severity: ERROR: 27, FAILURE: 13, SEVERE: 1.
- Component: MMCS: 27, MONITOR: 13, HARDWARE: 1.
- Alert type: MONPOW.
- Episode giao với cửa sổ: 565.

**Log minh chứng:**
- Line 4057132, severity FAILURE, component MONITOR, GT=1: ` No power module U58 found found on link card `
- Line 4057124, severity FAILURE, component MONITOR, GT=0: ` Link PGOOD error latched on link card `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65698977148821414, 0.65800891243342541).
- Có 4 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_n_components=3 (Train q01–q99: 1.00–2.00); f_sev_FAILURE=13 (Train q01–q99: 0.00–0.00); f_comp_MMCS=27 (Train q01–q99: 0.00–1.00); f_comp_MONITOR=13 (Train q01–q99: 0.00–0.00).

Cửa sổ có 1 dòng mang nhãn bất thường nhưng score lưu trữ tương thích với quyết định không phát cảnh báo. Đây là FN theo giao thức đánh giá. Chưa xác định được chính xác feature hoặc cây quyết định làm giảm anomaly score.

**Đối chiếu dữ liệu:** PASS.

#### IF-FN-02

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-08T06:15:00Z (epoch 1134022500).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.642719433.
- Số log: 19; dòng có nhãn bất thường: 17.
- Severity: FATAL: 17, FAILURE: 1, INFO: 1.
- Component: APP: 16, BGLMASTER: 1, KERNEL: 1, MMCS: 1.
- Alert type: APPSEV|MASABNORM.
- Episode giao với cửa sổ: 686.

**Log minh chứng:**
- Line 4650707, severity FATAL, component APP, GT=1: ` ciod: Error reading message prefix on CioStream socket to 172.16.96.116:44683, Link has been severed `
- Line 4650706, severity FATAL, component KERNEL, GT=0: ` Kill job 57111 timed out. Block freed. `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65901478787403467, 0.65945237548250424).
- Có 3 feature nằm ngoài khoảng q01–q99 của Train. Một số feature đối chiếu: f_n_components=4 (Train q01–q99: 1.00–2.00); f_sev_FAILURE=1 (Train q01–q99: 0.00–0.00); f_comp_BGLMASTER=1 (Train q01–q99: 0.00–0.00).

Cửa sổ có 17 dòng mang nhãn bất thường nhưng score lưu trữ tương thích với quyết định không phát cảnh báo. Đây là FN theo giao thức đánh giá. Chưa xác định được chính xác feature hoặc cây quyết định làm giảm anomaly score.

**Đối chiếu dữ liệu:** PASS.

#### IF-FN-03

- Scenario: `expanding_cv`, fold 1.
- Cửa sổ UTC: 2005-10-01T18:00:00Z (epoch 1128189600).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.490192749.
- Số log: 175; dòng có nhãn bất thường: 3.
- Severity: FATAL: 123, INFO: 52.
- Component: KERNEL: 175.
- Alert type: KERNMC|KERNRTSP.
- Episode giao với cửa sổ: 463.

**Log minh chứng:**
- Line 3532872, severity FATAL, component KERNEL, GT=1: ` machine check interrupt (bit=0x06): L3 major internal error `
- Line 3532889, severity FATAL, component KERNEL, GT=0: ` instruction address: 0x0001f0b8 `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65164636057336867, 0.65790496451494673).
- Không có feature riêng lẻ nằm ngoài khoảng q01–q99 của Train.

Cửa sổ có 3 dòng mang nhãn bất thường nhưng score lưu trữ tương thích với quyết định không phát cảnh báo. Đây là FN theo giao thức đánh giá. Chưa xác định được chính xác feature hoặc cây quyết định làm giảm anomaly score.

**Đối chiếu dữ liệu:** PASS.

#### IF-FN-04

- Scenario: `holdout_episodes_70_30`, fold 0.
- Cửa sổ UTC: 2005-10-23T07:25:00Z (epoch 1130052300).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.463032844.
- Số log: 78; dòng có nhãn bất thường: 1.
- Severity: INFO: 53, FATAL: 25.
- Component: KERNEL: 78.
- Alert type: KERNMC.
- Episode giao với cửa sổ: 524.

**Log minh chứng:**
- Line 3641971, severity FATAL, component KERNEL, GT=1: ` machine check interrupt `
- Line 3641972, severity FATAL, component KERNEL, GT=0: ` instruction address: 0x0014b200 `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65698977148821414, 0.65800891243342541).
- Không có feature riêng lẻ nằm ngoài khoảng q01–q99 của Train.

Cửa sổ có 1 dòng mang nhãn bất thường nhưng score lưu trữ tương thích với quyết định không phát cảnh báo. Đây là FN theo giao thức đánh giá. Chưa xác định được chính xác feature hoặc cây quyết định làm giảm anomaly score.

**Đối chiếu dữ liệu:** PASS.

#### IF-FN-05

- Scenario: `holdout_80_20`, fold 0.
- Cửa sổ UTC: 2005-12-04T20:05:00Z (epoch 1133726700).
- Ground truth / Prediction: 1 / 0.
- Anomaly score: 0.511968748.
- Số log: 175; dòng có nhãn bất thường: 175.
- Severity: FATAL: 175.
- Component: KERNEL: 175.
- Alert type: KERNMNTF.
- Episode giao với cửa sổ: 675.

**Log minh chứng:**
- Line 4617645, severity FATAL, component KERNEL, GT=1: ` Lustre mount FAILED : bglio608 : block_id : location `

**Phân tích nguyên nhân:**
- Khoảng ngưỡng tương thích với dự đoán lưu trữ: [0.65901478787403467, 0.65945237548250424).
- Không có feature riêng lẻ nằm ngoài khoảng q01–q99 của Train.

Cửa sổ có 175 dòng mang nhãn bất thường nhưng score lưu trữ tương thích với quyết định không phát cảnh báo. Đây là FN theo giao thức đánh giá. Chưa xác định được chính xác feature hoặc cây quyết định làm giảm anomaly score.

**Đối chiếu dữ liệu:** PASS.

## 6. Phân tích trường hợp nhiều detector cùng bỏ sót

Cửa sổ epoch `1131402900`, Episode 565, chứa 41 dòng log,
trong đó có 1 dòng mang nhãn bất thường MONPOW.

Ba trường hợp RF-FN-04, ZS-FN-01 và IF-FN-01 sử dụng
cùng scenario holdout_episodes_70_30, fold 0.

- Rule_FATAL bỏ sót vì cửa sổ không có log FATAL.
- Baseline_ZScore bỏ sót vì điểm khoảng 1.194688,
  không vượt ngưỡng 3.
- Isolation Forest dự đoán bình thường với score
  khoảng 0.616511; chưa có bằng chứng attribution để
  xác định nguyên nhân chính xác ở mức từng feature.

Trường hợp này thể hiện giới hạn của cả ba phương pháp
trên cùng một cửa sổ Test. Không thể kết luận rằng
toàn bộ episode bị bỏ sót chỉ từ một cửa sổ FN.

## 7. Tổng hợp nhận định chuyên môn

| Detector | FP điển hình | FN điển hình |
|---|---|---|
| Rule_FATAL | Có FATAL nhưng ground truth bình thường | FAILURE không có FATAL |
| Baseline_ZScore | Log volume vượt ngưỡng thống kê | Log volume không vượt ngưỡng dù có log bất thường |
| Isolation Forest | Score vượt ngưỡng nhưng nhãn bằng 0 | Score không vượt ngưỡng nhưng nhãn bằng 1 |

### Hướng cải tiến sau mốc đánh giá

- Nghiên cứu bổ sung ngữ nghĩa severity và alert type
  phù hợp với từng nguồn log.
- Nghiên cứu baseline đa đặc trưng thay vì chỉ dựa
  vào tổng số dòng log.
- Đánh giá thêm các phương pháp giải thích Isolation Forest
  bằng dữ liệu Train và kiểm chứng riêng.

Các đề xuất trên không được áp dụng để điều chỉnh
mô hình hoặc ngưỡng trong T7–T9.

## 8. Hạn chế và tính minh bạch

Các trường hợp lỗi được lấy mẫu có chủ đích, không phải
mẫu xác suất đại diện cho toàn bộ BGL.

Nhãn bình thường của BGL không chứng minh tuyệt đối rằng
sự kiện vận hành không có rủi ro.

Phân tích q01–q99 chỉ cung cấp bối cảnh đặc trưng,
không phải feature importance hoặc model attribution.

H7 trước đóng băng đã quan sát tập Test khi chốt q = 0.99.
T7–T8 đóng vai trò kiểm chứng tái lập độc lập không chỉnh
ngưỡng. T9 chỉ phân tích lỗi trên dự đoán đã lưu.

Không sử dụng kết quả T9 để tối ưu lại mô hình trên Test.

## 9. Danh mục bằng chứng và tính toàn vẹn

| Artifact | SHA-256 tại máy đánh giá |
| --- | --- |
| `t9_selected_cases.csv` | `a6c8549a720ddef48a60a29c616a9517af5c1b09ef1b2c2ba90d959f0ef32c9d` |
| `t9_selection_manifest.json` | `ed7be2cc0ba1c2da7fca6bc7c89192e4e44552a24fb6d3a1b7f644e27f983be4` |
| `t9_log_evidence.json` | `f9bafdbb14ddc084e380ab651ba825dc80bd566694d85999da96a5d544581f76` |
| `t9_decision_evidence.json` | `5665064519a9854dcc88c54841543afbbec854ec20042c1da9a935d80c50e590` |
| `baseline_predictions.csv` | `0aaf0e05dca1ea487dc564eb73f801189ca3d3755edd74f65caaf22bd4ed9258` |
| `t9_selected_window_logs.csv` | `2489963d16ddd22097db78ee6784129b9ab7de57fe199a00f9ba945285295600` |

Checksum phản ánh byte gốc tại máy đánh giá.
Git có thể chuẩn hóa CRLF thành LF đối với file văn bản.

Tệp baseline_predictions.csv và t9_selected_window_logs.csv
được lưu ngoài Git và bàn giao nội bộ khi reviewer cần đối soát.

### 9.1. Checksum working copy và Git staged blob

Checksum working copy phản ánh byte gốc tại máy đánh giá.
Checksum staged blob phản ánh nội dung chuẩn bị commit.
Sai khác CRLF/LF đã được kiểm tra và không làm đổi nội dung.

| Tệp | SHA-256 working copy | SHA-256 staged blob |
|---|---|---|
| `t9_selected_cases.csv` | `a6c8549a720ddef48a60a29c616a9517af5c1b09ef1b2c2ba90d959f0ef32c9d` | `a6c8549a720ddef48a60a29c616a9517af5c1b09ef1b2c2ba90d959f0ef32c9d` |
| `t9_selection_manifest.json` | `ed7be2cc0ba1c2da7fca6bc7c89192e4e44552a24fb6d3a1b7f644e27f983be4` | `1f16681a06848702de71fbfa89aaa96061da98bbbbbd1563ef5dce77c0befaad` |
| `t9_log_evidence.json` | `f9bafdbb14ddc084e380ab651ba825dc80bd566694d85999da96a5d544581f76` | `f9bafdbb14ddc084e380ab651ba825dc80bd566694d85999da96a5d544581f76` |
| `t9_decision_evidence.json` | `5665064519a9854dcc88c54841543afbbec854ec20042c1da9a935d80c50e590` | `5665064519a9854dcc88c54841543afbbec854ec20042c1da9a935d80c50e590` |

## 10. Kết luận nghiệm thu kỹ thuật

- 30/30 trường hợp FP/FN có bằng chứng truy vết.
- 25/25 cửa sổ được tái tính đầy đủ đặc trưng Bộ A.
- 13/13 tập Train sạch được xác minh.
- Kiểm chứng toàn bộ dự đoán Rule_FATAL và Baseline_ZScore.
- Kiểm tra nhất quán score và quyết định của Isolation Forest.
- Không gọi fit hoặc predict lại detector.
- Không điều chỉnh mô hình hoặc threshold.

Kết quả T9: PASS về kỹ thuật, chờ nhóm nghiệm thu.
