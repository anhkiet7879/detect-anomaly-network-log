# H8 — Bằng chứng top-3 đặc trưng cho alert Isolation Forest (BGL)

Kịch bản `holdout_70_30` (fold 0). IF cấu hình detection.yaml: score_quantile=0.99, n_estimators=100, phiên bản `if_bgl_v1.0`. Ngưỡng = 0.6529.

- Train sạch: 42479 cửa sổ (IF học trên 9418, bỏ 33061 rỗng). Test: 18541 cửa sổ.
- Alert IF trên Test: **58** (đúng 46, báo nhầm 12). Evidence không hợp lệ theo validate_evidence(): **0**.
- Alert IF mà Rule_FATAL không báo: 0 đúng, 7 báo nhầm.
- Đặc trưng hằng số trên Train (std log1p < 1e-6): f_comp_MONITOR, f_sev_other. IF không thể tách theo đặc trưng hằng số, nên thay đổi ở các cột này KHÔNG làm tăng điểm IF; chúng chỉ xuất hiện trong `constant_break_features` để kỹ sư thấy.

## Đặc trưng đứng đầu (top-1)

- Alert đúng: f_comp_APP (23), f_sev_FAILURE (16), f_n_components (2), f_comp_CMCS (2), f_comp_HARDWARE (2)
- Báo nhầm: f_comp_APP (4), f_comp_CMCS (2), f_comp_HARDWARE (2), f_sev_SEVERE (2), f_n_components (1)

## Xuất hiện trong top-3

- Alert đúng: f_n_components (46), f_comp_APP (26), f_sev_FATAL (24), f_comp_BGLMASTER (18), f_sev_FAILURE (16)
- Báo nhầm: f_n_components (7), f_sev_SEVERE (5), f_comp_HARDWARE (5), f_comp_APP (4), f_sev_FATAL (4)

## Cách đọc

`value` là giá trị gốc của cửa sổ; `train_mean`/`train_std` ở không gian log1p (expm1(train_mean) ≈ mức điển hình trên Train, ví dụ train_mean 0,69 ≈ 1 dòng). z tính trên log1p so với Train sạch, chỉ cho biết đặc trưng nào khác thường nhiều nhất; nó KHÔNG phải mức đóng góp của từng đặc trưng vào điểm IF. Ví dụ cụ thể (kèm nhãn chỉ để đối chiếu) ở `h8_alert_examples.json`.
