# H7 — Isolation Forest trên BGL (Bộ A, cửa sổ 5 phút)

Dữ liệu: `data/features/bgl_windows_A.parquet` (61841 cửa sổ, 47347 rỗng, 1054 cửa sổ alert). Đặc trưng: 20 cột Bộ A. Seed 42.

Chọn tham số trên validation cắt từ cuối Train của từng fold; Test không dùng để chọn.

## Trung bình theo kịch bản (mean ± std qua fold)

| Kịch bản | Detector | Precision | Recall | F1 | FPR | Episode recall | FP |
|---|---|---|---|---|---|---|---|
| holdout_80_20 | Rule_FATAL | 0.708 | 1.000 | 0.829 | 0.005 | 1.000 | 64 |
| holdout_80_20 | Baseline_ZScore | 0.375 | 0.194 | 0.255 | 0.004 | 0.257 | 50 |
| holdout_80_20 | IF_default | 0.826 | 0.245 | 0.378 | 0.001 | 0.349 | 8 |
| holdout_80_20 | IF_tuned | 0.483 | 0.742 | 0.585 | 0.010 | 0.844 | 123 |
| holdout_80_20 | Rule_FATAL_OR_IF_default | 0.695 | 1.000 | 0.820 | 0.006 | 1.000 | 68 |
| holdout_80_20 | Rule_FATAL_OR_IF_tuned | 0.508 | 1.000 | 0.674 | 0.012 | 1.000 | 150 |
| holdout_75_25 | Rule_FATAL | 0.703 | 0.986 | 0.821 | 0.006 | 0.987 | 91 |
| holdout_75_25 | Baseline_ZScore | 0.358 | 0.197 | 0.254 | 0.005 | 0.235 | 77 |
| holdout_75_25 | IF_default | 0.855 | 0.216 | 0.344 | 0.001 | 0.288 | 8 |
| holdout_75_25 | IF_tuned | 0.485 | 0.748 | 0.588 | 0.011 | 0.758 | 173 |
| holdout_75_25 | Rule_FATAL_OR_IF_default | 0.691 | 0.986 | 0.813 | 0.006 | 0.987 | 96 |
| holdout_75_25 | Rule_FATAL_OR_IF_tuned | 0.513 | 0.991 | 0.676 | 0.013 | 0.993 | 205 |
| holdout_70_30 | Rule_FATAL | 0.599 | 0.963 | 0.739 | 0.009 | 0.961 | 157 |
| holdout_70_30 | Baseline_ZScore | 0.220 | 0.193 | 0.205 | 0.009 | 0.225 | 167 |
| holdout_70_30 | IF_default | 0.793 | 0.189 | 0.305 | 0.001 | 0.242 | 12 |
| holdout_70_30 | IF_tuned | 0.494 | 0.512 | 0.503 | 0.007 | 0.551 | 128 |
| holdout_70_30 | Rule_FATAL_OR_IF_default | 0.589 | 0.963 | 0.731 | 0.009 | 0.961 | 164 |
| holdout_70_30 | Rule_FATAL_OR_IF_tuned | 0.492 | 0.975 | 0.654 | 0.013 | 0.978 | 246 |
| holdout_60_40 | Rule_FATAL | 0.554 | 0.971 | 0.706 | 0.010 | 0.970 | 246 |
| holdout_60_40 | Baseline_ZScore | 0.058 | 0.019 | 0.029 | 0.004 | 0.025 | 98 |
| holdout_60_40 | IF_default | 0.770 | 0.149 | 0.250 | 0.001 | 0.191 | 14 |
| holdout_60_40 | IF_tuned | 0.469 | 0.384 | 0.422 | 0.006 | 0.415 | 137 |
| holdout_60_40 | Rule_FATAL_OR_IF_default | 0.547 | 0.971 | 0.700 | 0.010 | 0.970 | 253 |
| holdout_60_40 | Rule_FATAL_OR_IF_tuned | 0.489 | 0.981 | 0.653 | 0.013 | 0.983 | 323 |
| holdout_episodes_70_30 | Rule_FATAL | 0.558 | 0.969 | 0.709 | 0.010 | 0.968 | 223 |
| holdout_episodes_70_30 | Baseline_ZScore | 0.203 | 0.168 | 0.184 | 0.009 | 0.187 | 192 |
| holdout_episodes_70_30 | IF_default | 0.784 | 0.137 | 0.234 | 0.000 | 0.174 | 11 |
| holdout_episodes_70_30 | IF_tuned | 0.545 | 0.378 | 0.446 | 0.004 | 0.393 | 92 |
| holdout_episodes_70_30 | Rule_FATAL_OR_IF_default | 0.553 | 0.969 | 0.704 | 0.010 | 0.968 | 228 |
| holdout_episodes_70_30 | Rule_FATAL_OR_IF_tuned | 0.509 | 0.979 | 0.670 | 0.012 | 0.982 | 275 |
| expanding_cv | Rule_FATAL | 0.606 ± 0.097 | 0.982 ± 0.028 | 0.746 ± 0.077 | 0.010 ± 0.004 | 0.982 ± 0.029 | 95 |
| expanding_cv | Baseline_ZScore | 0.153 ± 0.127 | 0.090 ± 0.113 | 0.099 ± 0.112 | 0.005 ± 0.007 | 0.108 ± 0.126 | 45 |
| expanding_cv | IF_default | 0.567 ± 0.202 | 0.108 ± 0.085 | 0.177 ± 0.131 | 0.001 ± 0.001 | 0.145 ± 0.110 | 10 |
| expanding_cv | IF_tuned | 0.377 ± 0.163 | 0.309 ± 0.114 | 0.331 ± 0.121 | 0.010 ± 0.006 | 0.343 ± 0.087 | 88 |
| expanding_cv | Rule_FATAL_OR_IF_default | 0.593 ± 0.088 | 0.982 ± 0.028 | 0.736 ± 0.072 | 0.011 ± 0.004 | 0.982 ± 0.029 | 100 |
| expanding_cv | Rule_FATAL_OR_IF_tuned | 0.502 ± 0.099 | 0.987 ± 0.019 | 0.661 ± 0.090 | 0.017 ± 0.007 | 0.988 ± 0.017 | 152 |
| rolling_cv | Rule_FATAL | 0.606 ± 0.097 | 0.982 ± 0.028 | 0.746 ± 0.077 | 0.010 ± 0.004 | 0.982 ± 0.029 | 95 |
| rolling_cv | Baseline_ZScore | 0.213 ± 0.126 | 0.172 ± 0.168 | 0.177 ± 0.164 | 0.007 ± 0.006 | 0.197 ± 0.200 | 62 |
| rolling_cv | IF_default | 0.547 ± 0.230 | 0.127 ± 0.135 | 0.196 ± 0.193 | 0.001 ± 0.001 | 0.144 ± 0.130 | 10 |
| rolling_cv | IF_tuned | 0.316 ± 0.116 | 0.527 ± 0.338 | 0.381 ± 0.182 | 0.016 ± 0.008 | 0.552 ± 0.331 | 150 |
| rolling_cv | Rule_FATAL_OR_IF_default | 0.588 ± 0.083 | 0.982 ± 0.028 | 0.733 ± 0.068 | 0.011 ± 0.003 | 0.982 ± 0.029 | 100 |
| rolling_cv | Rule_FATAL_OR_IF_tuned | 0.433 ± 0.096 | 0.994 ± 0.007 | 0.599 ± 0.092 | 0.022 ± 0.009 | 0.995 ± 0.006 | 198 |
Gắn cờ khi điểm > ngưỡng (bất đẳng thức chặt). `Rule_FATAL_OR_IF_default` dùng cấu hình chốt (q = 0,99); `Rule_FATAL_OR_IF_tuned` dùng tham số chọn trên validation (chỉ tham khảo).

## IF bổ sung cho Rule_FATAL

IF_default (q = 0,99, cấu hình chốt): bắt 348 cửa sổ alert, trong đó 0 cửa sổ Rule_FATAL bỏ sót; 71 cửa sổ báo nhầm mà Rule không báo.

IF_tuned: tổng qua mọi fold IF bắt 1099 cửa sổ alert, trong đó 20 cửa sổ Rule_FATAL bỏ sót (Rule bỏ sót tổng 54); đổi lại 1061 cửa sổ báo nhầm mà Rule không báo.

Loại alert trong các cửa sổ IF_tuned bắt mà Rule bỏ sót: MONPOW (9), MONILL (6), MASNORM (5)

## Quyết định cấu hình (chốt 15/12/2026)

Giữ `score_quantile: 0.99` trong `config/detection.yaml` (tương ứng IF_default). Nhãn BGL được gắn bằng regex trên message và phần lớn dòng alert mang severity FATAL/FAILURE, nên Rule_FATAL gần như trùng định nghĩa nhãn; IF không giám sát không được kỳ vọng vượt luật này. Với q = 0,99, IF là tín hiệu phụ ít báo nhầm cho bất thường không có FATAL. IF_tuned chỉ để tham khảo: q chọn trên validation dao động giữa các fold và thường rơi vào mép dưới lưới.
