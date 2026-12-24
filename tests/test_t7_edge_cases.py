import pandas as pd

from mvp_step3_models import unseen_alert_type_mask


def test_only_new_alert_windows_empty():
    """Test không có cửa sổ anomaly."""
    alert_types = pd.Series([], dtype="object")
    seen = {"APPREAD", "KERNMC"}

    only_new = unseen_alert_type_mask(alert_types, seen)

    assert len(only_new) == 0
    assert int(only_new.sum()) == 0


def test_only_new_alert_windows_all_seen():
    """Tất cả loại alert đều đã xuất hiện trong Learn."""
    alert_types = pd.Series([
        "APPREAD",
        "KERNMC",
        "APPREAD|KERNMC",
    ])
    seen = {"APPREAD", "KERNMC"}

    only_new = unseen_alert_type_mask(alert_types, seen)

    assert only_new.tolist() == [False, False, False]
    assert int(only_new.sum()) == 0


def test_only_new_alert_windows_contains_unseen():
    """Cửa sổ chứa ít nhất một loại alert chưa gặp."""
    alert_types = pd.Series([
        "APPREAD",
        "NEW_ALERT",
        "KERNMC|NEW_ALERT",
    ])
    seen = {"APPREAD", "KERNMC"}

    only_new = unseen_alert_type_mask(alert_types, seen)

    assert only_new.tolist() == [False, True, True]
    assert int(only_new.sum()) == 2
