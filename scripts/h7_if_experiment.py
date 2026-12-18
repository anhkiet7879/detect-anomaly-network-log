"""
h7_if_experiment.py — [H7] Chọn tham số và đánh giá Isolation Forest trên BGL (Bộ A, cửa sổ 5 phút).

Quy trình cho MỖI fold do splitter (K1) sinh ra — chống rò rỉ:
  1. Chọn tham số (tuning) CHỈ trong khoảng Train của fold:
     80% đầu khoảng Train  -> sub-train (lọc sạch y==1 HOẶC cột gt_* báo alert, giống clean_train_only)
     buffer_gap            -> bỏ
     phần còn lại          -> validation (GIỮ alert để đo F1)
     Lưới: n_estimators x score_quantile. Chọn F1 cao nhất trên validation (hòa -> quantile cao hơn, ít báo nhầm).
  2. Fit lại trên toàn bộ Train sạch của fold với tham số đã chọn, chấm trên Test (không nhìn Test lúc chọn).
  3. So sánh cùng fold với Rule_FATAL, Baseline_ZScore (runner) và IF cấu hình mặc định (detection.yaml).
  4. Đo thêm theo đợt sự cố (episode): đợt trong Test có >= 1 cửa sổ bị gắn cờ chạm vào thì tính "bắt được".
  5. Phân tích bổ trợ: IF bắt được cửa sổ alert nào mà Rule_FATAL bỏ sót (theo loại alert BGL).

Chạy (từ gốc repo):  python scripts/h7_if_experiment.py
Tuỳ chọn:            --scenarios holdout_70_30 rolling_cv
                     --save-model  (lưu IF_default = cấu hình chốt detection.yaml vào models/bgl/, fold holdout_70_30)
                     --save-tuned  (lưu thêm IF_tuned để tham khảo vào models/bgl_tuned/, KHÔNG dùng cho pipeline)
Đầu ra:              reports/h7/*.csv + reports/h7/h7_summary.md
Lưu ý: nhãn y chỉ dùng để chấm điểm, KHÔNG BAO GIỜ là đặc trưng.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.evaluation.runner import RuleFatalDetector, ZScoreBaselineDetector  # noqa: E402
from src.evaluation.splitter import TimeSeriesDataSplitter  # noqa: E402
from src.models.isolation_forest import IsolationForestModel, load_feature_list  # noqa: E402

EXP_CFG = os.path.join(ROOT, "config", "experiment.yaml")
OUT_DIR = os.path.join(ROOT, "reports", "h7")
WIN = 300
GRID_N_EST = [100, 200]
GRID_Q = [0.90, 0.925, 0.95, 0.975, 0.99, 0.995]
TUNE_SUBTRAIN_RATIO = 0.8
TUNE_MIN_NONEMPTY = 50  # = min_train_rows mặc định của IsolationForestModel


def metrics(y: np.ndarray, p: np.ndarray) -> Dict[str, float]:
    tp = int(((p == 1) & (y == 1)).sum()); fp = int(((p == 1) & (y == 0)).sum())
    fn = int(((p == 0) & (y == 1)).sum()); tn = int(((p == 0) & (y == 0)).sum())
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "Precision": pr, "Recall": rc, "F1": f1, "FPR": fpr}


def episode_recall(ts: np.ndarray, p: np.ndarray, eps: Optional[pd.DataFrame], t0: float, t1: float) -> Tuple[int, int]:
    """(số đợt bắt được, số đợt trong Test). Đợt chạm Test: start trong [t0, t1 + WIN)."""
    if eps is None or len(ts) == 0:
        return 0, 0
    e = eps[(eps["start_ts"] >= t0) & (eps["start_ts"] < t1 + WIN)]
    flagged = np.sort(ts[p == 1].astype(float))
    hit = 0
    for s, en in zip(e["start_ts"].to_numpy(float), e["end_ts"].to_numpy(float)):
        # cửa sổ [w, w+WIN) giao [s, en]  <=>  w <= en và w + WIN > s
        i = np.searchsorted(flagged, s - WIN, side="right")
        if i < len(flagged) and flagged[i] <= en:
            hit += 1
    return hit, len(e)


def clean_mask(df: pd.DataFrame) -> np.ndarray:
    """True = cửa sổ sạch. Đồng bộ clean_train_only của splitter: loại nếu y == 1 HOẶC
    bất kỳ cột nhãn gốc nào báo alert (gt_is_alert == 1, gt_alert_lines > 0). NaN nhãn -> coi là bẩn."""
    bad = np.zeros(len(df), dtype=bool)
    for col in ("y", "gt_is_alert", "gt_alert_lines"):
        if col in df.columns:
            v = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)
            bad |= ~np.isfinite(v) | (v > 0)
    return ~bad


def tune(raw_train: pd.DataFrame, feats: List[str], gap_sec: float, seed: int) -> Tuple[Dict, List[Dict]]:
    ts = raw_train["ts_epoch"].to_numpy(float)
    t0, t1 = ts.min(), ts.max()
    cut = t0 + TUNE_SUBTRAIN_RATIO * (t1 - t0)
    sub = raw_train[(ts <= cut) & clean_mask(raw_train)]
    val = raw_train[ts >= cut + gap_sec]
    rows: List[Dict] = []
    best = {"n_estimators": 100, "score_quantile": 0.99, "F1_val": -1.0, "tuned": False}
    # Fold ngắn: không đủ cửa sổ có log để học -> giữ tham số mặc định thay vì crash
    if val["y"].sum() == 0 or int((sub["f_n_logs"] > 0).sum()) < TUNE_MIN_NONEMPTY:
        return best, rows
    yv = val["y"].to_numpy(int)
    for n_est in GRID_N_EST:
        m = IsolationForestModel(feats, n_estimators=n_est, random_state=seed).fit(sub)
        sub_scores = m.score(sub[sub["f_n_logs"] > 0])
        val_scores = m.score(val)
        empty = val["f_n_logs"].to_numpy() <= 0
        for q in GRID_Q:
            thr = float(np.quantile(sub_scores, q))
            p = ((val_scores > thr) & ~empty).astype(int)  # cùng tie policy với IsolationForestModel.predict
            mm = metrics(yv, p)
            rows.append({"n_estimators": n_est, "score_quantile": q, **{f"{k}_val": v for k, v in mm.items()}})
            key = (mm["F1"], q)
            if key > (best["F1_val"], best["score_quantile"]):
                best = {"n_estimators": n_est, "score_quantile": q, "F1_val": mm["F1"], "tuned": True}
    return best, rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="*", default=None)
    ap.add_argument("--save-model", action="store_true",
                    help="Lưu IF_default (cấu hình chốt detection.yaml) vào models/bgl/")
    ap.add_argument("--save-tuned", action="store_true",
                    help="Lưu IF_tuned vào models/bgl_tuned/ (chỉ tham khảo)")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(EXP_CFG, encoding="utf-8"))
    feats = load_feature_list(EXP_CFG)
    df = pd.read_parquet(os.path.join(ROOT, cfg["data"]["features_path"]))
    eps_path = os.path.join(ROOT, cfg["data"]["episodes_path"])
    eps = pd.read_csv(eps_path) if os.path.exists(eps_path) else None
    splitter = TimeSeriesDataSplitter.from_yaml(EXP_CFG, episodes_df=eps)
    gap = splitter.buffer_gap_seconds
    seed = int(cfg.get("experiment", {}).get("random_seed", 42))
    scenarios = args.scenarios or list(cfg["scenarios"].keys())
    os.makedirs(OUT_DIR, exist_ok=True)

    fold_rows, tune_rows, overlap_rows = [], [], []
    missed_by_rule = Counter()
    t_start = time.time()
    for sc in scenarios:
        for fold in splitter.split_by_scenario(df, sc, cfg["scenarios"][sc]):
            tr, te = fold.train_df, fold.test_df
            raw_tr = df[(df["ts_epoch"] >= fold.train_start_ts) & (df["ts_epoch"] <= fold.train_end_ts)]
            y = te["y"].to_numpy(int); ts = te["ts_epoch"].to_numpy(float)
            t0, t1 = float(ts.min()), float(ts.max())
            base = {"scenario": sc, "fold": fold.fold_idx, "train_windows": len(tr),
                    "test_windows": len(te), "test_empty": int((te["f_n_logs"] <= 0).sum()), "test_pos": int(y.sum())}

            best, rows = tune(raw_tr, feats, gap, seed)
            for r in rows:
                tune_rows.append({"scenario": sc, "fold": fold.fold_idx, **r})

            preds: Dict[str, np.ndarray] = {}
            preds["Rule_FATAL"] = RuleFatalDetector("f_sev_FATAL").fit(tr).predict(te)[0]
            preds["Baseline_ZScore"] = ZScoreBaselineDetector("f_n_logs", 3.0).fit(tr).predict(te)[0]
            if_def = IsolationForestModel.from_config(feats).fit(tr)
            preds["IF_default"] = if_def.predict(te)[0]
            if_tuned = IsolationForestModel.from_config(
                feats, n_estimators=best["n_estimators"], score_quantile=best["score_quantile"]).fit(tr)
            preds["IF_tuned"] = if_tuned.predict(te)[0]
            preds["Rule_FATAL_OR_IF_default"] = np.maximum(preds["Rule_FATAL"], preds["IF_default"])
            preds["Rule_FATAL_OR_IF_tuned"] = np.maximum(preds["Rule_FATAL"], preds["IF_tuned"])

            for name, p in preds.items():
                hit, n_ep = episode_recall(ts, p, eps, t0, t1)
                fold_rows.append({**base, "detector": name,
                                  "params": f"n={best['n_estimators']},q={best['score_quantile']}" if name == "IF_tuned" else "",
                                  **metrics(y, p), "episodes_hit": hit, "episodes_test": n_ep,
                                  "Episode_Recall": hit / n_ep if n_ep else np.nan})

            only_def = (preds["IF_default"] == 1) & (preds["Rule_FATAL"] == 0)
            only_if = (preds["IF_tuned"] == 1) & (preds["Rule_FATAL"] == 0)
            overlap_rows.append({**base,
                                 "IFdef_TP": int(((preds["IF_default"] == 1) & (y == 1)).sum()),
                                 "IFdef_TP_not_Rule": int((only_def & (y == 1)).sum()),
                                 "IFdef_FP_not_Rule": int((only_def & (y == 0)).sum()),
                                 "IF_TP": int(((preds["IF_tuned"] == 1) & (y == 1)).sum()),
                                 "IF_TP_not_Rule": int((only_if & (y == 1)).sum()),
                                 "IF_FP_not_Rule": int((only_if & (y == 0)).sum()),
                                 "Rule_FN": int(((preds["Rule_FATAL"] == 0) & (y == 1)).sum())})
            for types in te.loc[only_if & (y == 1), "gt_alert_types"].astype(str):
                for t in filter(None, [x.split(":")[0].strip() for x in types.replace(";", "|").replace(",", "|").split("|")]):
                    missed_by_rule[t] += 1

            if args.save_model and sc == "holdout_70_30":
                out = if_def.save(os.path.join(ROOT, "models", "bgl"))
                print("Đã lưu IF_default (cấu hình chốt):", out)
            if args.save_tuned and sc == "holdout_70_30":
                out = if_tuned.save(os.path.join(ROOT, "models", "bgl_tuned"))
                print("Đã lưu IF_tuned (tham khảo):", out)
            print(f"[{time.time()-t_start:6.1f}s] {sc} fold {fold.fold_idx}: chọn n={best['n_estimators']} q={best['score_quantile']} (F1 val {best['F1_val']:.3f})")

    folds = pd.DataFrame(fold_rows)
    folds.to_csv(os.path.join(OUT_DIR, "if_eval_folds.csv"), index=False)
    pd.DataFrame(tune_rows).to_csv(os.path.join(OUT_DIR, "if_tuning_validation.csv"), index=False)
    ov = pd.DataFrame(overlap_rows); ov.to_csv(os.path.join(OUT_DIR, "if_vs_rule_overlap.csv"), index=False)
    agg = (folds.groupby(["scenario", "detector"], sort=False)
           [["Precision", "Recall", "F1", "FPR", "Episode_Recall", "FP"]].agg(["mean", "std"]).round(3))
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    agg = agg.reset_index(); agg.to_csv(os.path.join(OUT_DIR, "if_summary.csv"), index=False)

    with open(os.path.join(OUT_DIR, "h7_summary.md"), "w", encoding="utf-8") as f:
        f.write("# H7 — Isolation Forest trên BGL (Bộ A, cửa sổ 5 phút)\n\n")
        f.write(f"Dữ liệu: `{cfg['data']['features_path']}` ({len(df)} cửa sổ, {int((df['f_n_logs']<=0).sum())} rỗng, "
                f"{int(df['y'].sum())} cửa sổ alert). Đặc trưng: {len(feats)} cột Bộ A. Seed {seed}.\n\n")
        f.write("Chọn tham số trên validation cắt từ cuối Train của từng fold; Test không dùng để chọn.\n\n")
        f.write("## Trung bình theo kịch bản (mean ± std qua fold)\n\n| Kịch bản | Detector | Precision | Recall | F1 | FPR | Episode recall | FP |\n|---|---|---|---|---|---|---|---|\n")
        for _, r in agg.iterrows():
            def ms(c):
                s = r[f"{c}_std"]
                return f"{r[f'{c}_mean']:.3f}" + ("" if pd.isna(s) else f" ± {s:.3f}")
            f.write(f"| {r['scenario']} | {r['detector']} | {ms('Precision')} | {ms('Recall')} | {ms('F1')} | {ms('FPR')} | {ms('Episode_Recall')} | {r['FP_mean']:.0f} |\n")
        f.write("Gắn cờ khi điểm > ngưỡng (bất đẳng thức chặt). `Rule_FATAL_OR_IF_default` dùng cấu hình chốt (q = 0,99); "
                "`Rule_FATAL_OR_IF_tuned` dùng tham số chọn trên validation (chỉ tham khảo).\n")
        f.write("\n## IF bổ sung cho Rule_FATAL\n\n")
        f.write(f"IF_default (q = 0,99, cấu hình chốt): bắt {int(ov['IFdef_TP'].sum())} cửa sổ alert, trong đó "
                f"{int(ov['IFdef_TP_not_Rule'].sum())} cửa sổ Rule_FATAL bỏ sót; {int(ov['IFdef_FP_not_Rule'].sum())} "
                "cửa sổ báo nhầm mà Rule không báo.\n\n")
        f.write("IF_tuned: ")
        f.write(f"tổng qua mọi fold IF bắt {int(ov['IF_TP'].sum())} cửa sổ alert, trong đó {int(ov['IF_TP_not_Rule'].sum())} "
                f"cửa sổ Rule_FATAL bỏ sót (Rule bỏ sót tổng {int(ov['Rule_FN'].sum())}); đổi lại {int(ov['IF_FP_not_Rule'].sum())} "
                "cửa sổ báo nhầm mà Rule không báo.\n\n")
        if missed_by_rule:
            f.write("Loại alert trong các cửa sổ IF_tuned bắt mà Rule bỏ sót: " +
                    ", ".join(f"{k} ({v})" for k, v in missed_by_rule.most_common(10)) + "\n")
        f.write("\n## Quyết định cấu hình (chốt 15/12/2026)\n\n"
                "Giữ `score_quantile: 0.99` trong `config/detection.yaml` (tương ứng IF_default). "
                "Nhãn BGL được gắn bằng regex trên message và phần lớn dòng alert mang severity FATAL/FAILURE, "
                "nên Rule_FATAL gần như trùng định nghĩa nhãn; IF không giám sát không được kỳ vọng vượt luật này. "
                "Với q = 0,99, IF là tín hiệu phụ ít báo nhầm cho bất thường không có FATAL. "
                "IF_tuned chỉ để tham khảo: q chọn trên validation dao động giữa các fold và thường rơi vào mép dưới lưới.\n")
    print(f"\nXong sau {time.time()-t_start:.0f}s. Kết quả trong {OUT_DIR}")
    print(agg[["scenario", "detector", "Precision_mean", "Recall_mean", "F1_mean", "Episode_Recall_mean", "FP_mean"]].to_string(index=False))


if __name__ == "__main__":
    main()
