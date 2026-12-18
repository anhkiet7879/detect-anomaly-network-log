"""
h8_if_evidence_report.py — [H8] Kiểm tra bằng chứng (top-3 đặc trưng) của Isolation Forest trên BGL thật.

Quy trình (kịch bản holdout_70_30 trong config/experiment.yaml, cấu hình IF từ detection.yaml):
  1. Splitter chia Train/Test theo thời gian, Train đã lọc sạch alert.
  2. Fit IsolationForestModel trên Train; to_alerts() trên Test -> AlertRecord kèm evidence.
  3. validate_evidence() cho MỌI alert (hợp đồng K8).
  4. Thống kê đặc trưng đứng đầu (top-1) và tần suất xuất hiện trong top-3, tách đúng (y=1) / báo nhầm (y=0).
  5. Lưu vài alert mẫu: IF bắt mà Rule_FATAL bỏ sót, và báo nhầm, để kỹ sư đọc thử.
Nhãn y / gt_alert_types chỉ dùng để chấm và chọn ví dụ, KHÔNG nằm trong evidence.

Chạy (từ gốc repo):  python scripts/h8_if_evidence_report.py [--scenario holdout_70_30]
Đầu ra:              reports/h8/h8_summary.md, h8_top_features_freq.csv, h8_alert_examples.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.alert.alert_factory import AlertFactory  # noqa: E402
from src.alert.evidence import validate_evidence  # noqa: E402
from src.evaluation.runner import RuleFatalDetector  # noqa: E402
from src.evaluation.splitter import TimeSeriesDataSplitter  # noqa: E402
from src.models.isolation_forest import IsolationForestModel, load_feature_list  # noqa: E402

EXP_CFG = os.path.join(ROOT, "config", "experiment.yaml")
DET_CFG = os.path.join(ROOT, "config", "detection.yaml")
OUT_DIR = os.path.join(ROOT, "reports", "h8")
N_EXAMPLES = 3


def _example(rec: dict, y: int, gt_types: str, rule_flag: int) -> dict:
    det = rec["evidence"]["detector_detail"]
    return {
        "ts_utc": rec["ts_utc"],
        "score": round(rec["score"], 4),
        "threshold": round(rec["threshold"], 4),
        "severity": rec["severity"],
        "label_y_for_review_only": int(y),
        "gt_alert_types_for_review_only": gt_types,
        "rule_fatal_flagged": int(rule_flag),
        "top_features": det.get("top_features", []),
        "constant_break_features": det.get("constant_break_features", []),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="holdout_70_30")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(EXP_CFG, encoding="utf-8"))
    feats = load_feature_list(EXP_CFG)
    df = pd.read_parquet(os.path.join(ROOT, cfg["data"]["features_path"]))
    eps_path = os.path.join(ROOT, cfg["data"]["episodes_path"])
    eps = pd.read_csv(eps_path) if os.path.exists(eps_path) else None
    splitter = TimeSeriesDataSplitter.from_yaml(EXP_CFG, episodes_df=eps)
    fold = next(iter(splitter.split_by_scenario(df, args.scenario, cfg["scenarios"][args.scenario])))
    tr, te = fold.train_df, fold.test_df.reset_index(drop=True)

    model = IsolationForestModel.from_config(feats).fit(tr)
    alerts = model.to_alerts(te, factory=AlertFactory(detection_config_path=DET_CFG))
    y_pred, _ = model.predict(te)
    rule = RuleFatalDetector("f_sev_FATAL").fit(tr).predict(te)[0]
    flagged_pos = np.flatnonzero(y_pred == 1)
    assert len(flagged_pos) == len(alerts)

    constant_in_train = sorted(c for c, (_, s) in model.train_stats_.items() if s < 1e-6)

    n_invalid, rows, ex_rule_missed, ex_fp = 0, [], [], []
    top1 = {0: Counter(), 1: Counter()}
    top3 = {0: Counter(), 1: Counter()}
    cb = {0: Counter(), 1: Counter()}
    for pos, a in zip(flagged_pos, alerts):
        rec = a.to_dict()
        ok, errs = validate_evidence(rec["evidence"])
        if not ok:
            n_invalid += 1
            print("Evidence không hợp lệ:", rec["ts_utc"], errs)
        y = int(te.at[pos, "y"])
        det = rec["evidence"]["detector_detail"]
        tops = det.get("top_features", [])
        if tops:
            top1[y][tops[0]["name"]] += 1
        for f in tops:
            top3[y][f["name"]] += 1
        for f in det.get("constant_break_features", []):
            cb[y][f["name"]] += 1
        gt = str(te.at[pos, "gt_alert_types"]) if "gt_alert_types" in te.columns else ""
        if y == 1 and rule[pos] == 0 and len(ex_rule_missed) < N_EXAMPLES:
            ex_rule_missed.append(_example(rec, y, gt, rule[pos]))
        if y == 0 and len(ex_fp) < N_EXAMPLES:
            ex_fp.append(_example(rec, y, gt, rule[pos]))

    n_tp = int(((y_pred == 1) & (te["y"].to_numpy() == 1)).sum())
    n_fp = len(alerts) - n_tp
    only_if = (y_pred == 1) & (rule == 0)
    n_only_if_tp = int((only_if & (te["y"].to_numpy() == 1)).sum())
    n_only_if_fp = int((only_if & (te["y"].to_numpy() == 0)).sum())
    for f in feats:
        rows.append({"feature": f,
                     "top1_TP": top1[1][f], "top1_FP": top1[0][f],
                     "in_top3_TP": top3[1][f], "in_top3_FP": top3[0][f],
                     "constant_break_TP": cb[1][f], "constant_break_FP": cb[0][f],
                     "train_mean_log1p": round(model.train_stats_[f][0], 4),
                     "train_std_log1p": round(model.train_stats_[f][1], 4)})
    freq = pd.DataFrame(rows).sort_values(["top1_TP", "in_top3_TP"], ascending=False)

    os.makedirs(OUT_DIR, exist_ok=True)
    freq.to_csv(os.path.join(OUT_DIR, "h8_top_features_freq.csv"), index=False)
    with open(os.path.join(OUT_DIR, "h8_alert_examples.json"), "w", encoding="utf-8") as f:
        json.dump({"if_caught_rule_missed": ex_rule_missed, "false_positives": ex_fp}, f, ensure_ascii=False, indent=2)

    def fmt(c: Counter) -> str:
        return ", ".join(f"{k} ({v})" for k, v in c.most_common(5)) or "—"

    with open(os.path.join(OUT_DIR, "h8_summary.md"), "w", encoding="utf-8") as f:
        f.write("# H8 — Bằng chứng top-3 đặc trưng cho alert Isolation Forest (BGL)\n\n")
        f.write(f"Kịch bản `{args.scenario}` (fold {fold.fold_idx}). IF cấu hình detection.yaml: "
                f"score_quantile={model.score_quantile}, n_estimators={model.n_estimators}, phiên bản `{model.version}`. "
                f"Ngưỡng = {model.threshold_:.4f}.\n\n")
        f.write(f"- Train sạch: {len(tr)} cửa sổ (IF học trên {model.n_train_}, bỏ {model.n_train_skipped_empty_} rỗng). "
                f"Test: {len(te)} cửa sổ.\n")
        f.write(f"- Alert IF trên Test: **{len(alerts)}** (đúng {n_tp}, báo nhầm {n_fp}). "
                f"Evidence không hợp lệ theo validate_evidence(): **{n_invalid}**.\n")
        f.write(f"- Alert IF mà Rule_FATAL không báo: {n_only_if_tp} đúng, {n_only_if_fp} báo nhầm.\n")
        f.write(f"- Đặc trưng hằng số trên Train (std log1p < 1e-6): {', '.join(constant_in_train) or 'không có'}. "
                "IF không thể tách theo đặc trưng hằng số, nên thay đổi ở các cột này KHÔNG làm tăng điểm IF; "
                "chúng chỉ xuất hiện trong `constant_break_features` để kỹ sư thấy.\n\n")
        f.write("## Đặc trưng đứng đầu (top-1)\n\n")
        f.write(f"- Alert đúng: {fmt(top1[1])}\n- Báo nhầm: {fmt(top1[0])}\n\n")
        f.write("## Xuất hiện trong top-3\n\n")
        f.write(f"- Alert đúng: {fmt(top3[1])}\n- Báo nhầm: {fmt(top3[0])}\n\n")
        f.write("## Cách đọc\n\n")
        f.write("`value` là giá trị gốc của cửa sổ; `train_mean`/`train_std` ở không gian log1p "
                "(expm1(train_mean) ≈ mức điển hình trên Train, ví dụ train_mean 0,69 ≈ 1 dòng). ")
        f.write("z tính trên log1p so với Train sạch, chỉ cho biết đặc trưng nào khác thường nhiều nhất; "
                "nó KHÔNG phải mức đóng góp của từng đặc trưng vào điểm IF. Ví dụ cụ thể (kèm nhãn chỉ để đối chiếu) "
                "ở `h8_alert_examples.json`.\n")

    print(open(os.path.join(OUT_DIR, "h8_summary.md"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
