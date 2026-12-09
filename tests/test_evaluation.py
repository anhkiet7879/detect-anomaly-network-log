import pandas as pd
import pytest

from src.evaluation.evaluation import (
    calculate_metrics,
    evaluate_predictions_csv,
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