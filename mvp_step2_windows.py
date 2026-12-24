r"""
mvp_step2_windows.py — MVP Bước 2: gộp log thành cửa sổ 5 phút, tạo đặc trưng Bộ A
(không dùng message), gắn nhãn cửa sổ và chia train / val / test theo thời gian.

Đầu vào : data\processed\bgl_first20.csv
Đầu ra  : data\features\bgl_mvp_windows.csv
          reports\mvp\step2_summary.txt

Cách chia:
  - Xác định mốc Test từ line_no >= SPLIT_LINE.
  - Căn chỉnh mốc Test về đầu cửa sổ.
  - Toàn bộ cửa sổ tại ranh giới được đưa vào Test.
  - Tách một buffer gap tối thiểu 60 phút trước Test.
  - Phần Learn được chia theo thời gian:
        + 80% đầu -> train
        + 20% cuối -> val
  - Không có cửa sổ giao nhau giữa Learn, gap và Test.

QUY ƯỚC TÊN CỘT:
  f_...    đặc trưng (feature) -> mô hình được sử dụng
  gt_...   thông tin ground truth -> chỉ dùng chấm điểm / phân tích
  y        nhãn cửa sổ: 1 nếu có ít nhất 1 dòng alert
"""

import argparse
import os

import numpy as np
import pandas as pd


LEVELS = ["INFO", "WARNING", "SEVERE", "ERROR", "FATAL", "FAILURE"]


def build_windows(d, win_sec, components):
    """Gộp log thành cửa sổ, bao gồm cả cửa sổ không có log."""
    if d.empty:
        raise ValueError("Không thể tạo windows từ DataFrame rỗng.")

    d = d.copy()
    d["win"] = d["ts_epoch"] - d["ts_epoch"] % win_sec

    g = d.groupby("win")

    out = pd.DataFrame({
        "f_n_logs": g.size(),
        "f_n_nodes": g["node"].nunique(),
        "f_n_components": g["component"].nunique(),
        "gt_alert_lines": g["gt_is_alert"].sum(),
    })

    # Đặc trưng theo severity.
    sev = pd.crosstab(d["win"], d["severity_raw"])

    for lv in LEVELS:
        out[f"f_sev_{lv}"] = sev[lv] if lv in sev.columns else 0

    other_cols = [c for c in sev.columns if c not in LEVELS]
    out["f_sev_other"] = (
        sev[other_cols].sum(axis=1) if other_cols else 0
    )

    # Đặc trưng theo component.
    comp = pd.crosstab(d["win"], d["component"])

    for c in components:
        out[f"f_comp_{c}"] = comp[c] if c in comp.columns else 0

    # Ground truth: loại alert trong từng cửa sổ.
    types = (
        d[d["gt_is_alert"] == 1]
        .groupby("win")["gt_alert_type"]
        .agg(lambda s: "|".join(sorted(set(s))))
    )

    out["gt_alert_types"] = types

    # Bổ sung các cửa sổ không có log để chuỗi thời gian liên tục.
    full = np.arange(
        out.index.min(),
        out.index.max() + win_sec,
        win_sec,
    )

    out = out.reindex(full)

    num_cols = [
        c for c in out.columns
        if c != "gt_alert_types"
    ]

    out[num_cols] = out[num_cols].fillna(0).astype("int64")
    out["gt_alert_types"] = out["gt_alert_types"].fillna("")

    out.index.name = "ts_epoch"

    return out.reset_index()


def types_of(s):
    """Lấy tập hợp các loại alert xuất hiện trong một phần dữ liệu."""
    result = set()

    for value in s:
        if value:
            result.update(value.split("|"))

    return result


def main():
    ap = argparse.ArgumentParser()

    ap.add_argument(
        "--input",
        default=os.path.join(
            "data", "processed", "bgl_first20.csv"
        ),
    )

    ap.add_argument(
        "--output",
        default=os.path.join(
            "data", "features", "bgl_mvp_windows.csv"
        ),
    )

    ap.add_argument(
        "--report",
        default=os.path.join(
            "reports", "mvp", "step2_summary.txt"
        ),
    )

    ap.add_argument(
        "--split-line",
        type=int,
        default=474_796,
        help="line_no đầu tiên của phần Test.",
    )

    ap.add_argument(
        "--val-frac",
        type=float,
        default=0.2,
        help="Tỷ lệ thời gian cuối của Learn dùng làm Validation.",
    )

    ap.add_argument(
        "--window-min",
        type=int,
        default=5,
        help="Độ dài cửa sổ tính bằng phút.",
    )

    ap.add_argument(
        "--buffer-gap-min",
        type=int,
        default=60,
        help="Khoảng cách đệm giữa Learn và Test, tính bằng phút.",
    )

    args = ap.parse_args()

    if args.window_min <= 0:
        raise SystemExit("--window-min phải lớn hơn 0.")

    if args.buffer_gap_min < 60:
        raise SystemExit(
            "--buffer-gap-min phải >= 60 theo yêu cầu K1."
        )

    if not 0 < args.val_frac < 1:
        raise SystemExit("--val-frac phải nằm trong khoảng (0, 1).")

    if args.split_line < 0:
        raise SystemExit("--split-line không được âm.")

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    os.makedirs(os.path.dirname(args.report) or ".", exist_ok=True)

    win_sec = args.window_min * 60
    buffer_gap_sec = args.buffer_gap_min * 60

    print(f"Đang đọc {args.input} ...")

    df = pd.read_csv(
        args.input,
        keep_default_na=False,
        usecols=[
            "line_no",
            "ts_epoch",
            "node",
            "component",
            "severity_raw",
            "gt_alert_type",
            "gt_is_alert",
        ],
        dtype={
            "line_no": "int64",
            "ts_epoch": "int64",
            "gt_is_alert": "int8",
            "node": "string",
            "component": "string",
            "severity_raw": "string",
            "gt_alert_type": "string",
        },
    )

    print(f"  {len(df):,} dòng")

    if df.empty:
        raise SystemExit("File đầu vào không có dữ liệu.")

    if df["line_no"].duplicated().any():
        raise SystemExit("line_no bị trùng.")

    if not df["line_no"].is_monotonic_increasing:
        raise SystemExit("line_no không tăng dần.")

    if not df["ts_epoch"].is_monotonic_increasing:
        raise SystemExit(
            "ts_epoch không tăng dần theo line_no. "
            "Cần kiểm tra thứ tự dữ liệu trước khi chia."
        )

    if not df["gt_is_alert"].isin([0, 1]).all():
        raise SystemExit("gt_is_alert chỉ được chứa giá trị 0 hoặc 1.")

    # 1. Chia Learn / Test theo timestamp đã căn chỉnh cửa sổ.
    split_rows = df.loc[
        df["line_no"] >= args.split_line,
        "ts_epoch",
    ]

    if split_rows.empty:
        raise SystemExit(
            "Không tìm thấy dòng Test. Kiểm tra lại --split-line."
        )

    split_line_ts = int(split_rows.min())

    # Đưa mốc chia về đầu cửa sổ. Toàn bộ cửa sổ ranh giới vào Test.
    split_ts = (split_line_ts // win_sec) * win_sec

    # K1: dành riêng buffer gap trước Test.
    train_val_end_ts = split_ts - buffer_gap_sec

    learn = df[
        df["ts_epoch"] < train_val_end_ts
    ].copy()

    gap = df[
        (df["ts_epoch"] >= train_val_end_ts)
        & (df["ts_epoch"] < split_ts)
    ].copy()

    test = df[
        df["ts_epoch"] >= split_ts
    ].copy()

    if learn.empty or test.empty:
        raise SystemExit(
            "Learn hoặc Test rỗng sau khi áp dụng buffer gap."
        )

    actual_gap = (
        int(test["ts_epoch"].min())
        - int(learn["ts_epoch"].max())
    )

    if actual_gap < buffer_gap_sec:
        raise SystemExit(
            f"Buffer gap không đạt yêu cầu: {actual_gap} giây."
        )

    # Feature schema chỉ được xác định từ Learn.
    components = sorted(
        learn["component"].dropna().unique()
    )

    print(f"  Mốc line_no yêu cầu : {args.split_line:,}")
    print(f"  Timestamp tại mốc   : {split_line_ts}")
    print(f"  Timestamp chia thực : {split_ts}")
    print(f"  Learn                : {len(learn):,} dòng")
    print(f"  Gap                  : {len(gap):,} dòng")
    print(f"  Test                 : {len(test):,} dòng")
    print(f"  Components từ Learn  : {len(components)}")

    # 2. Tạo windows độc lập cho Learn và Test.
    w_learn = build_windows(
        learn,
        win_sec,
        components,
    )

    w_test = build_windows(
        test,
        win_sec,
        components,
    )

    # Kiểm tra không có cửa sổ giao nhau giữa Learn, gap và Test.
    learn_windows = set(w_learn["ts_epoch"])
    test_windows = set(w_test["ts_epoch"])

    gap_windows = set()
    if not gap.empty:
        gap_windows = set(
            gap["ts_epoch"].sub(
                gap["ts_epoch"] % win_sec
            )
        )

    if gap_windows & learn_windows:
        raise SystemExit("Gap bị trùng cửa sổ với Learn.")

    if gap_windows & test_windows:
        raise SystemExit("Gap bị trùng cửa sổ với Test.")

    shared_windows = learn_windows & test_windows

    if shared_windows:
        raise SystemExit(
            f"Phát hiện {len(shared_windows)} cửa sổ giao nhau "
            "giữa Learn và Test."
        )

    # 3. Chia Learn thành Train / Validation theo thời gian.
    t0 = w_learn["ts_epoch"].min()
    t1 = w_learn["ts_epoch"].max()

    cut = t0 + (t1 - t0) * (1 - args.val_frac)

    w_learn["split"] = np.where(
        w_learn["ts_epoch"] < cut,
        "train",
        "val",
    )

    w_test["split"] = "test"

    # 4. Ghép dữ liệu và tạo nhãn cửa sổ.
    w = pd.concat(
        [w_learn, w_test],
        ignore_index=True,
    )

    w["y"] = (
        w["gt_alert_lines"] > 0
    ).astype("int8")

    w.insert(
        1,
        "ts_utc",
        pd.to_datetime(
            w["ts_epoch"],
            unit="s",
            utc=True,
        ).dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )

    front = [
        "ts_epoch",
        "ts_utc",
        "split",
        "y",
    ]

    w = w[
        front + [
            c for c in w.columns
            if c not in front
        ]
    ]

    w.to_csv(
        args.output,
        index=False,
    )

    # 5. Thống kê Train / Validation / Test.
    out = []
    p = out.append

    p("===== MVP BƯỚC 2: CỬA SỔ 5 PHÚT + ĐẶC TRƯNG BỘ A =====")
    p(f"Buffer gap yêu cầu: {args.buffer_gap_min} phút")
    p(f"Buffer gap yêu cầu (giây): {buffer_gap_sec}")
    p(f"Số dòng bị loại trong gap: {len(gap):,}")
    p(f"Đầu vào: {args.input} ({len(df):,} dòng)")
    p(f"Mốc line_no yêu cầu: {args.split_line:,}")
    p(f"Timestamp chia thực: {split_ts}")
    p(f"Độ dài cửa sổ: {args.window_min} phút")
    p(f"Số components lấy từ Learn: {len(components)}")
    p(f"Số đặc trưng (f_...): {sum(c.startswith('f_') for c in w.columns)}")
    p("Số cửa sổ giao nhau Learn/Test: 0")
    p("")

    p(
        f"{'phần':<6} {'từ':<20} {'đến':<20} "
        f"{'cửa sổ':>7} {'có log':>7} {'alert':>6} {'%alert':>7}"
    )

    types = {}

    for s in ["train", "val", "test"]:
        x = w[w["split"] == s]

        types[s] = types_of(x["gt_alert_types"])

        if x.empty:
            p(f"{s:<6} (không có dữ liệu)")
            continue

        p(
            f"{s:<6} "
            f"{x.ts_utc.min():<20} "
            f"{x.ts_utc.max():<20} "
            f"{len(x):>7,} "
            f"{(x.f_n_logs > 0).sum():>7,} "
            f"{x.y.sum():>6} "
            f"{x.y.mean():>7.2%}"
        )

    p("")

    for s in ["train", "val", "test"]:
        p(
            f"Loại alert trong {s:<5}: "
            f"{', '.join(sorted(types[s])) or '(không có)'}"
        )

    seen = types["train"] | types["val"]

    p("")
    p(
        "Loại CHỈ có trong test (chưa gặp khi học): "
        f"{', '.join(sorted(types['test'] - seen)) or '(không có)'}"
    )

    new_win = w[
        (w["split"] == "test")
        & (w["y"] == 1)
    ]

    if new_win.empty:
        only_new_count = 0
    else:
        only_new = new_win["gt_alert_types"].apply(
            lambda value: bool(
                set(filter(None, value.split("|"))) - seen
            )
        )
        only_new_count = int(only_new.sum())

    p(
        "Cửa sổ test có ít nhất một loại alert chưa gặp: "
        f"{only_new_count} / {len(new_win)} cửa sổ alert"
    )
    p("")
    p(f"Đã ghi: {args.output}")

    report_text = "\n".join(out)

    print("\n" + report_text)

    with open(
        args.report,
        "w",
        encoding="utf-8",
    ) as f:
        f.write(report_text + "\n")

    print(f"Đã lưu thống kê: {args.report}")


if __name__ == "__main__":
    main()
