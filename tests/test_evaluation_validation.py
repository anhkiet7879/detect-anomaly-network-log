import pandas as pd
import pytest

from src.evaluation.evaluation import main, validate_fold_data


def test_validate_fold_data_rejects_empty_fold():
    df = pd.DataFrame([
        {
            "scenario": "baseline",
            "fold": 1,
            "detector": "IsolationForest",
            "TP": 10,
            "FP": 2,
            "FN": 3,
            "TN": 85,
        },
        {
            "scenario": "baseline",
            "fold": 2,
            "detector": "IsolationForest",
            "TP": 0,
            "FP": 0,
            "FN": 0,
            "TN": 0,
        },
    ])

    with pytest.raises(ValueError) as exc_info:
        validate_fold_data(df)

    message = str(exc_info.value)

    assert "scenario=baseline" in message
    assert "fold=2" in message
    assert "detector=IsolationForest" in message


def test_main_rejects_empty_fold_before_saving_summary(
    tmp_path, monkeypatch
):
    input_path = tmp_path / "evaluation_folds_raw.csv"
    output_path = tmp_path / "evaluation_summary.csv"

    df = pd.DataFrame([
        {
            "scenario": "baseline",
            "fold": 1,
            "detector": "IsolationForest",
            "TP": 10,
            "FP": 2,
            "FN": 3,
            "TN": 85,
        },
        {
            "scenario": "baseline",
            "fold": 2,
            "detector": "IsolationForest",
            "TP": 0,
            "FP": 0,
            "FN": 0,
            "TN": 0,
        },
    ])

    df.to_csv(input_path, index=False)

    monkeypatch.setattr(
        "sys.argv",
        [
            "evaluation.py",
            "--input",
            str(input_path),
            "--output",
            str(output_path),
        ],
    )

    with pytest.raises(ValueError, match="Fold rong"):
        main()

    assert not output_path.exists()
