import json
import sys

import pandas as pd
import pytest

from src.evaluation.evaluation import (
    calculate_metrics,
    evaluate_baseline_predictions_csv,
    evaluate_predictions_csv,
    main,
    save_results,
    summarize_folds,
)

# =========================================================
# TEST 1: KIEM TRA METRIC VOI DU LIEU DA BIET TRUOC
# =========================================================

def test_calculate_metrics_known_answer():
    """
    Confusion Matrix:
        TP = 2
        FP = 1
        FN = 1
        TN = 6

    Expected:
        Precision = 0.6667
        Recall    = 0.6667
        F1        = 0.6667
        MCC       = 0.5238
    """

    y_true = [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    y_pred = [1, 1, 0, 1, 0, 0, 0, 0, 0, 0]

    result = calculate_metrics(y_true, y_pred)

    assert result["TP"] == 2
    assert result["FP"] == 1
    assert result["FN"] == 1
    assert result["TN"] == 6

    assert result["Precision"] == pytest.approx(0.6667, abs=0.0001)
    assert result["Recall"] == pytest.approx(0.6667, abs=0.0001)
    assert result["F1"] == pytest.approx(0.6667, abs=0.0001)
    assert result["MCC"] == pytest.approx(0.5238, abs=0.0001)


# =========================================================
# TEST 2: DETECTOR KHONG DU DOAN BAT THUONG
# =========================================================

def test_calculate_metrics_no_positive_predictions():
    """
    Detector du doan tat ca la binh thuong.
    Precision, Recall va F1 phai bang 0.
    Khong duoc xay ra ZeroDivisionError.
    """

    y_true = [0, 1, 0, 1]
    y_pred = [0, 0, 0, 0]

    result = calculate_metrics(y_true, y_pred)

    assert result["TP"] == 0
    assert result["FP"] == 0
    assert result["FN"] == 2
    assert result["TN"] == 2

    assert result["Precision"] == 0.0
    assert result["Recall"] == 0.0
    assert result["F1"] == 0.0
    assert result["MCC"] == 0.0


# =========================================================
# TEST 3: CSV THIEU COT BAT BUOC
# =========================================================

def test_evaluate_predictions_csv_missing_column(tmp_path):
    """
    CSV thieu cot y_pred phai bao loi ValueError.
    """

    csv_path = tmp_path / "missing_column.csv"

    df = pd.DataFrame({
        "y_true": [0, 1, 0, 1]
    })

    df.to_csv(csv_path, index=False)

    with pytest.raises(ValueError, match="CSV phai co cot"):
        evaluate_predictions_csv(csv_path)


def test_summarize_folds_single_fold_std_is_na(tmp_path):
    csv_path = tmp_path / "folds.csv"

    df = pd.DataFrame([
        {
            "scenario": "holdout",
            "fold": 0,
            "detector": "Rule_FATAL",
            "TP": 2, "FP": 1, "FN": 1, "TN": 6,
        }
    ])
    df.to_csv(csv_path, index=False)

    result = summarize_folds(csv_path)

    row = result.iloc[0]
    assert row["folds"] == 1
    assert pd.isna(row["F1_std"])
    assert row["F1 (Mean±Std)"].endswith("± n/a")


def test_summarize_folds_includes_overall(tmp_path):
    csv_path = tmp_path / "folds.csv"

    df = pd.DataFrame([
        {
            "scenario": "holdout",
            "fold": 0,
            "detector": "Rule_FATAL",
            "TP": 2, "FP": 1, "FN": 1, "TN": 6,
        },
        {
            "scenario": "cv",
            "fold": 0,
            "detector": "Rule_FATAL",
            "TP": 1, "FP": 1, "FN": 1, "TN": 7,
        },
        {
            "scenario": "cv",
            "fold": 1,
            "detector": "Rule_FATAL",
            "TP": 3, "FP": 1, "FN": 1, "TN": 5,
        },
    ])
    df.to_csv(csv_path, index=False)

    result = summarize_folds(csv_path)

    overall = result[result["scenario"] == "Overall"]

    assert len(overall) == 1
    assert overall.iloc[0]["folds"] == 3
    assert overall.iloc[0]["F1_mean"] == pytest.approx(
        (2 / 3 + 0.5 + 0.75) / 3
    )
    assert pd.notna(overall.iloc[0]["F1_std"])
# =========================================================
# TEST: PHAT HIEN FOLD RONG
# =========================================================

def test_summarize_folds_rejects_empty_fold(tmp_path):
    csv_path = tmp_path / "empty_fold.csv"

    df = pd.DataFrame([
        {
            "scenario": "cv",
            "fold": 2,
            "detector": "Rule_FATAL",
            "TP": 0,
            "FP": 0,
            "FN": 0,
            "TN": 0,
        }
    ])

    df.to_csv(csv_path, index=False)

    with pytest.raises(ValueError) as exc_info:
        summarize_folds(csv_path)

    error_message = str(exc_info.value)

    assert "scenario=cv" in error_message
    assert "fold=2" in error_message
    assert "detector=Rule_FATAL" in error_message
    assert "Fold rong" in error_message


# =========================================================
# TEST: BASELINE PREDICTIONS CSV, SAVE_RESULTS VA CLI
# =========================================================

def test_evaluate_baseline_predictions_csv_groups_by_scenario_fold_detector(tmp_path):
    input_csv = tmp_path / "baseline_predictions.csv"
    output_csv = tmp_path / "baseline_summary.csv"

    df = pd.DataFrame([
        {"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1, "score": 3.0},
        {"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000300, "y_true": 0, "y_pred": 1, "score": 1.0},
        {"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000600, "y_true": 0, "y_pred": 0, "score": 0.0},
        {"scenario": "cv", "fold": 1, "detector": "Baseline_ZScore", "ts_epoch": 1700000900, "y_true": 1, "y_pred": 0, "score": 1.2},
        {"scenario": "cv", "fold": 1, "detector": "Baseline_ZScore", "ts_epoch": 1700001200, "y_true": 0, "y_pred": 0, "score": 0.1},
    ])
    df.to_csv(input_csv, index=False)

    result = evaluate_baseline_predictions_csv(input_csv, output_path=output_csv)

    assert len(result) == 2
    first = result.iloc[0]
    assert (first["scenario"], first["fold"], first["detector"], first["n_samples"]) == ("holdout", 0, "Rule_FATAL", 3)
    assert (first["TP"], first["FP"], first["FN"], first["TN"]) == (1, 1, 0, 1)
    assert first["Precision"] == pytest.approx(0.5)
    assert first["Recall"] == pytest.approx(1.0)

    second = result.iloc[1]
    assert (second["scenario"], second["fold"], second["detector"], second["n_samples"]) == ("cv", 1, "Baseline_ZScore", 2)
    assert (second["TP"], second["FP"], second["FN"], second["TN"]) == (0, 0, 1, 1)

    saved_df = pd.read_csv(output_csv)
    assert len(saved_df) == 2


@pytest.mark.parametrize(
    "rows, error_pattern",
    [
        (
            [{"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1}],
            "thiếu các cột",
        ),
        (
            [{"scenario": "   ", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1, "score": 1.0}],
            "không được để trống",
        ),
        (
            [{"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": True, "y_pred": 1, "score": 1.0}],
            "chỉ được chứa 0 hoặc 1",
        ),
        (
            [{"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1, "score": "inf"}],
            "hữu hạn",
        ),
        (
            [{"scenario": "holdout", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000.5, "y_true": 1, "y_pred": 1, "score": 1.0}],
            "số nguyên",
        ),
    ],
)
def test_evaluate_baseline_predictions_csv_rejects_invalid_inputs(tmp_path, rows, error_pattern):
    csv_path = tmp_path / "invalid_baseline.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False)

    with pytest.raises(ValueError, match=error_pattern):
        evaluate_baseline_predictions_csv(csv_path)


def test_save_results_dict_writes_csv_and_json_by_suffix(tmp_path):
    payload = {"TP": 2, "FP": 1, "FN": 1, "TN": 6, "F1": 0.6667}

    csv_path = tmp_path / "metrics.csv"
    save_results(payload, csv_path)
    loaded_csv = pd.read_csv(csv_path)
    assert len(loaded_csv) == 1
    assert int(loaded_csv.loc[0, "TP"]) == 2
    assert loaded_csv.loc[0, "F1"] == pytest.approx(0.6667)

    json_path = tmp_path / "metrics.json"
    save_results(payload, json_path)
    loaded_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert loaded_json == payload


def test_cli_main_baseline_partial_schema_and_single_csv(tmp_path, monkeypatch):
    # 1. Full 7-column baseline CSV routes to grouped baseline evaluation
    baseline_csv = tmp_path / "baseline.csv"
    baseline_out = tmp_path / "baseline_out.csv"
    pd.DataFrame([
        {"scenario": "s1", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1, "score": 2.0},
        {"scenario": "s1", "fold": 1, "detector": "Rule_FATAL", "ts_epoch": 1700000300, "y_true": 0, "y_pred": 0, "score": 0.0},
    ]).to_csv(baseline_csv, index=False)

    monkeypatch.setattr(sys, "argv", ["evaluation.py", "--input", str(baseline_csv), "--output", str(baseline_out)])
    main()
    out_df = pd.read_csv(baseline_out)
    assert list(out_df["fold"]) == [0, 1]

    # 2. Partial baseline CSV missing 'score' must fail instead of falling back to single-dataset mode
    partial_csv = tmp_path / "partial_baseline.csv"
    pd.DataFrame([
        {"scenario": "s1", "fold": 0, "detector": "Rule_FATAL", "ts_epoch": 1700000000, "y_true": 1, "y_pred": 1},
    ]).to_csv(partial_csv, index=False)

    monkeypatch.setattr(sys, "argv", ["evaluation.py", "--input", str(partial_csv), "--output", str(tmp_path / "unused.csv")])
    with pytest.raises(ValueError, match="score"):
        main()

    # 3. Legacy 2-column y_true/y_pred CSV still works and writes valid CSV (not JSON)
    single_csv = tmp_path / "single.csv"
    single_out = tmp_path / "single_out.csv"
    pd.DataFrame({"y_true": [1, 0], "y_pred": [1, 0]}).to_csv(single_csv, index=False)

    monkeypatch.setattr(sys, "argv", ["evaluation.py", "--input", str(single_csv), "--output", str(single_out)])
    main()
    single_df = pd.read_csv(single_out)
    assert len(single_df) == 1
    assert single_df.loc[0, "F1"] == pytest.approx(1.0)