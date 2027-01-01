# P10 – Phát hiện lỗi xác thực OpenSSH

## Mục tiêu và phạm vi

P10 đếm số lần xác thực bằng mật khẩu thất bại trên OpenSSH và đánh dấu cửa sổ 5 phút đạt ngưỡng cấu hình. P10 tổng hợp log theo cửa sổ rồi dự đoán bằng detector `fit()` / `predict()`.

## Schema đầu vào và đầu ra

`build_openssh_auth_windows(logs)` nhận một `pandas.DataFrame` theo [Common Log Schema](log_schema.md) và sử dụng bốn cột dưới đây.

- `source` và `component` là chuỗi. Bộ lọc chọn đúng `source == "openssh"` và `component == "sshd"`.
- `ts_epoch` là số nguyên Unix epoch tính bằng giây UTC. Mốc đầu cửa sổ phải nằm trong miền `int64`.
- `message` là chuỗi nội dung log. Chuỗi rỗng hợp lệ.

Hàm từ chối giá trị null trong `source` và `component` trên toàn bộ đầu vào, rồi kiểm tra `ts_epoch` và `message` trên các dòng được chọn. Các cột còn lại được bỏ qua, kể cả nhãn ground truth.

Bảng đầu ra có hai cột và được sắp xếp theo thời gian tăng dần.

- `ts_epoch` (`int64`) là mốc đầu cửa sổ.
- `f_n_auth_failures` (`int64`) là số lần xác thực mật khẩu thất bại trong cửa sổ, có tính số lần lặp được syslog gộp.

`predict(windows)` đọc cột `f_n_auth_failures` và trả về hai mảng NumPy `(labels, scores)` theo thứ tự hàng đầu vào. `labels` chứa số nguyên 0 hoặc 1. `scores` có kiểu `float64`.

## Quy tắc nhận diện và cửa sổ

Một dòng được tính khi `message` bắt đầu bằng `Failed password for ` và ký tự tiếp theo khác khoảng trắng. Phép so khớp phân biệt chữ hoa, chữ thường. Cả `Failed password for alice` và `Failed password for invalid user alice` được tính một lần cho mỗi dòng. `Accepted password` và các thông điệp khác đóng góp 0.

Syslog/rsyslog có thể gộp nhiều thông điệp giống nhau thành một dòng, ví dụ `message repeated 5 times: [ Failed password for alice from 192.0.2.1 port 52000 ssh2]`. P10 nhận dạng toàn bộ dòng dạng `message repeated N time(s): [ Failed password for ...]`, đếm đúng N lần (không cộng thêm 1), không bung bản ghi và không suy đoán thời gian của từng lỗi đã bị gộp. Toàn bộ N lần được tính vào cửa sổ 5 phút chứa timestamp của dòng tổng hợp. N là số nguyên thập phân không âm; N = 0 và cú pháp sai đóng góp 0. Số N hoặc tổng số lần trong một cửa sổ vượt `int64` gây `ValueError` thay vì tràn số. Quy tắc độ chính xác float64 của `predict()` vẫn giữ nguyên.

Không đếm dòng `pam_unix(sshd:auth): authentication failure` (kể cả dạng gộp) vì có thể trùng với thông điệp `Failed password` của cùng lần xác thực. Log gộp `Accepted password`, diagnostic chứa cụm từ thất bại, hoặc thông điệp không đúng dạng đều không được tính.

Mốc đầu cửa sổ được tính bằng `start = ts_epoch - (ts_epoch % 300)`. Mỗi cửa sổ bao phủ đoạn `[start, start + 300)`. Ví dụ, mốc 599 thuộc cửa sổ bắt đầu tại 300 và mốc 600 thuộc cửa sổ kế tiếp.

P10 chỉ xuất các cửa sổ chứa ít nhất một dòng `openssh` / `sshd`. Cửa sổ có log phù hợp nhưng không có xác thực thất bại nhận số đếm 0. Nếu chỉ có log phù hợp ở mốc 301 và 901, đầu ra có hai cửa sổ bắt đầu tại 300 và 900. Cửa sổ bắt đầu tại 600 được bỏ qua.

## Score và prediction

- `score = float(f_n_auth_failures)`.
- `prediction = int(f_n_auth_failures >= threshold)`. Phép so sánh dùng số nguyên.
- `threshold` là tham số bắt buộc, nhận số nguyên từ 1 đến `2**63 - 1`.
- Các số đếm phải biểu diễn chính xác được dưới dạng `float64`. Ví dụ, `2**53` và `2**53 + 2` hợp lệ. Giá trị `2**53 + 1` gây `ValueError` vì `float64` sẽ làm tròn.

## Cách sử dụng

Chạy từ thư mục gốc dự án. Ví dụ dùng hai DataFrame log đã chuẩn hóa là `train_logs` và `test_logs`. Ngưỡng minh họa là 3 lần thất bại trong một cửa sổ.

```python
from src.evaluation.openssh_auth_failure import (
    OpenSSHAuthFailureDetector,
    build_openssh_auth_windows,
)

train_windows = build_openssh_auth_windows(train_logs)
test_windows = build_openssh_auth_windows(test_logs)

detector = OpenSSHAuthFailureDetector(threshold=3)
detector.fit(train_windows)
labels, scores = detector.predict(test_windows)
predictions = test_windows.assign(prediction=labels, score=scores)
```

`fit()` trả về chính detector để tuân theo interface của Evaluation Runner. Detector dùng trực tiếp ngưỡng do bên gọi truyền vào khi dự đoán.

## Tương thích Alert Factory

Ca kiểm thử dùng dữ liệu OpenSSH giả lập đủ 12 trường Common Log Schema, gọi `fit()`, `reset()`, `predict()` và truyền bảng cửa sổ cùng kết quả dự đoán vào `AlertFactory.from_detector_predictions()`. Ca này dùng tên detector `Rule_OpenSSH`, mã cảnh báo minh họa `RULE_OPENSSH_AUTH_FAILURE`, ngưỡng 2 và `source="openssh"`.

Factory hiện tại tạo AlertRecord đúng 16 trường, lưu `f_n_auth_failures` trong evidence, đặt thời lượng cửa sổ 300 giây, tạo dedup key theo nguồn và hiển thị điều kiện `2.00 >= 2.00` khi số lỗi đúng bằng ngưỡng.

Mã cảnh báo minh họa hiện nhận severity mặc định LOW và `playbook_id` rỗng. Với bảng P10 hai cột, Factory mặc định `evidence.window.total_logs` bằng 0 và tính bối cảnh prev/next theo các hàng liền kề. Khi tích hợp chính thức, K19 cần chốt mã cảnh báo, cấu hình ngưỡng, severity và Playbook, cung cấp tổng số log thực tế cùng bối cảnh theo mốc 300 giây và bảo toàn số lần xác thực thất bại trong evidence.

## Kết quả kiểm thử

### Hồi quy sau review PR #101

Kiểm thử ngày 21/12/2026 trên bản sao cô lập của head `ff4dd2b` cùng bản sửa xử lý syslog gộp (Python 3.12.16).

- `python -B -m pytest -q -p no:cacheprovider tests/test_openssh_auth_failure.py` — **62 passed** (40 ca cũ + 22 ca mới).
- `python -B -m pytest -q -p no:cacheprovider -rs` — **594 passed, 28 skipped, 4 warnings, 0 failed**. 28 ca tích hợp tùy chọn cần PostgreSQL/Grafana/Compose cô lập (1 SQL parity, 20 Grafana P7, 7 dashboard P6); không bật hạ tầng trong lượt này.
- Ruff và `git diff --check` đạt.

### Đối chiếu dữ liệu OpenSSH thật

Dùng [OpenSSH_2k.log của Loghub](https://github.com/logpai/loghub/blob/master/OpenSSH/OpenSSH_2k.log), Git blob `587f66b1ebf40fd59f385addc69a8b0671f34b9c`, SHA-256 `1e4912727fa88245113d41b16a0cd25ceadba7f931e1c406542885b91254264f`. Parser thử nghiệm giữ nguyên message (kể cả dòng gộp), gán năm 2017 và múi giờ UTC vì log syslog không cung cấp hai thông tin này. Cả 2.000 dòng đều parse được, tạo 34 cửa sổ ở cả hai phiên bản.

| Chỉ số | Trước sửa | Sau sửa |
| --- | ---: | ---: |
| Tổng lần xác thực thất bại | 518 | 528 |
| Số cửa sổ cảnh báo với threshold 3 | 14 | 16 |
| Số cửa sổ cảnh báo với threshold 5 | 10 | 12 |
| Số cửa sổ cảnh báo với threshold 10 | 7 | 7 |

Hai dòng tổng hợp ở dòng 30 và 285 mỗi dòng chứa 5 lần thất bại. Giá trị của hai cửa sổ tương ứng tăng từ 2 lên 7 và từ 1 lên 6. Đây là đối chiếu số đếm trên mẫu công khai, không phải phép đo độ chính xác phát hiện sự cố hay nghiệm thu H12/K19. Không sử dụng tập Test BGL chính thức.

## Phụ thuộc khi tích hợp chính thức

- **H12** cung cấp parser OpenSSH để chuyển log thô sang Common Log Schema, gồm timestamp UTC theo giây, nguồn `openssh`, component `sshd` và nội dung `message` nguyên gốc (bao gồm dòng tổng hợp `message repeated N times`), không bung dòng lặp, để P10 nhận diện. [Issue H12 #35](https://github.com/anhkiet7879/detect-anomaly-network-log/issues/35)
- **K19** tích hợp nguồn OpenSSH và Playbook tương ứng. Khi đưa P10 vào pipeline chính thức, bước tích hợp truyền ngưỡng vào detector và dùng kết quả theo cửa sổ để tạo cảnh báo theo [Alert Schema](alert_schema.md). [Issue K19 #7](https://github.com/anhkiet7879/detect-anomaly-network-log/issues/7)
