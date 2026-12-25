"""Rule reproducibility across fit, reload, configuration changes and legacy bundles."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from src.pipeline import BGLModelBundle, DetectorAlertPipeline

RULE = dict(fatal_min_count=2, new_template_min_lines=3, rare_template_burst_min=4, rare_template_train_max=5)
CHANGED = dict(fatal_min_count=1, new_template_min_lines=2, rare_template_burst_min=3, rare_template_train_max=6)


@pytest.fixture(scope="module")
def lines():
    return pd.DataFrame({
        "ts_epoch": [1131566400 + i * 300 for i in range(20)], "node": "R01",
        "component": "KERNEL", "severity_raw": "INFO", "message": "normal heartbeat",
    })


@pytest.fixture(scope="module")
def fitted(tmp_path_factory, lines):
    path = tmp_path_factory.mktemp("config") / "detection.yaml"
    path.write_bytes(yaml.safe_dump({"rule": RULE}).encode())
    return BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10), path.read_bytes()


@pytest.fixture
def saved(tmp_path, fitted):
    bundle, _ = fitted
    directory = tmp_path / "bundle"
    manifest = Path(bundle.save(directory)["bundle_manifest"])
    return directory, manifest, json.loads(manifest.read_text(encoding="utf-8"))


def thresholds(bridge):
    return bridge.fatal_min_count, bridge.rule_new_tpl.threshold, bridge.rule_rare_tpl.threshold


def test_round_trip_frozen_rules_and_explicit_override(saved, fitted, caplog, monkeypatch, tmp_path, lines):
    directory, _, data = saved
    original, raw = fitted
    digest = hashlib.sha256(raw).hexdigest()
    bundle = BGLModelBundle.load(directory)
    assert data["rule_thresholds"] == original.rule_thresholds == bundle.rule_thresholds == RULE
    assert data["detection_config_sha256"] == original.detection_config_sha256 == bundle.detection_config_sha256 == digest
    path = tmp_path / "detection.yaml"
    path.write_bytes(raw)
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    assert thresholds(DetectorAlertPipeline(bundle)) == (2, 3, 4)
    assert not caplog.records
    path.write_text(yaml.safe_dump({"rule": CHANGED}), encoding="utf-8")
    frozen = DetectorAlertPipeline(bundle)
    assert thresholds(frozen) == (2, 3, 4)
    assert any(r.levelname == "WARNING" and "rule_thresholds" in r.message for r in caplog.records)
    caplog.clear()
    override = DetectorAlertPipeline(bundle, detection_config_path=path)
    assert thresholds(override) == (1, 2, 3)
    assert any(r.levelname == "WARNING" and "SHA-256" in r.message for r in caplog.records)
    assert "rare_template_train_max" in caplog.text
    windows = bundle.extract_windows(lines.iloc[:1].assign(severity_raw="FATAL"))
    assert frozen.detect(windows).counts_by_detector["Rule_FATAL"] == 0
    assert override.detect(windows).counts_by_detector["Rule_FATAL"] == 1
    assert bundle.rule_thresholds == RULE and bundle.rare_max == 5


def test_legacy_bundle_reads_yaml_and_can_be_resaved(saved, tmp_path, monkeypatch, lines):
    directory, manifest, data = saved
    del data["rule_thresholds"], data["detection_config_sha256"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    assert bundle.rule_thresholds is bundle.detection_config_sha256 is None
    config = tmp_path / "detection.yaml"
    config.write_text(yaml.safe_dump({"rule": CHANGED}), encoding="utf-8")
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(config))
    bridge = DetectorAlertPipeline(bundle)
    assert thresholds(bridge) == (1, 2, 3)
    assert bridge.detect(bundle.extract_windows(lines)).counts_by_detector["Rule_FATAL"] == 0
    bundle.save(directory)
    assert BGLModelBundle.load(directory).rule_thresholds is None


def test_minimal_config_defaults_and_exact_integer_thresholds(tmp_path, lines):
    path = tmp_path / "minimal.yaml"
    path.write_text("alert_engine: {window_duration_sec: 300}", encoding="utf-8")
    bundle = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    assert bundle.rule_thresholds == dict(fatal_min_count=1, new_template_min_lines=1,
                                          rare_template_burst_min=10, rare_template_train_max=10)
    path.write_text(yaml.safe_dump({"rule": {"fatal_min_count": 2**54}}), encoding="utf-8")
    exact = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    assert exact.rule_thresholds["fatal_min_count"] == 2**54


@pytest.mark.parametrize("key,value", [
    ("fatal_min_count", True), ("new_template_min_lines", 0), ("rare_template_burst_min", 2**53 + 1),
    ("rare_template_train_max", 10**400),
])
def test_reject_bad_threshold_at_fit(key, value, tmp_path, lines):
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump({"rule": {key: value}}), encoding="utf-8")
    with pytest.raises(ValueError, match=key):
        BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)


def test_reject_invalid_manifest_metadata(saved):
    directory, manifest, data = saved
    for key, values in {
        "rule_thresholds": [None, [], {}, dict(RULE, fatal_min_count=False), dict(RULE, new_template_min_lines=1.0),
                            dict(RULE, rare_template_burst_min=2**53 + 1), dict(RULE, rare_template_train_max=6)],
        "detection_config_sha256": [None, 42, "x" * 64, "a" * 63, "a" * 65],
    }.items():
        for value in values:
            manifest.write_text(json.dumps({**data, key: value}), encoding="utf-8")
            with pytest.raises(ValueError, match=key):
                BGLModelBundle.load(directory)
    data["detection_config_sha256"] = " " + "AB" * 32 + "\n"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert BGLModelBundle.load(directory).detection_config_sha256 == "ab" * 32


def test_constructor_rejects_numpy_duration(fitted):
    bundle, _ = fitted
    with pytest.raises(ValueError, match="fatal_min_count"):
        BGLModelBundle(
            extractor=bundle.extractor, zscore_detector=bundle.zscore_detector, if_model=bundle.if_model,
            components=bundle.components, train_counts=bundle.train_counts, win_sec=bundle.win_sec,
            rare_max=bundle.rare_max, rule_thresholds=dict(RULE, fatal_min_count=np.timedelta64(1, "s")),
        )


@pytest.mark.parametrize("engine,expected", [({}, 15), ({"dedup_window_minutes": 20}, 20),
                                             ({"dedup_window_minutes": 0}, 0)])
def test_dedup_window_round_trip(engine, expected, tmp_path, lines):
    path = tmp_path / "detection.yaml"
    path.write_text(yaml.safe_dump({"alert_engine": engine, "rule": RULE}), encoding="utf-8")
    bundle = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    directory = tmp_path / "bundle"
    manifest = Path(bundle.save(directory)["bundle_manifest"])
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert data["dedup_window_minutes"] == bundle.dedup_window_minutes == expected
    loaded = BGLModelBundle.load(directory)
    assert loaded.dedup_window_minutes == expected
    bridge = DetectorAlertPipeline(loaded, detection_config_path=path, strict_config=True)
    assert bridge.deduplicator.window_mins == expected


@pytest.mark.parametrize("value", [True, -1, 1.5, "15"])
def test_invalid_dedup_window_at_fit(value, tmp_path, lines):
    path = tmp_path / "detection.yaml"
    path.write_text(yaml.safe_dump({"alert_engine": {"dedup_window_minutes": value}}), encoding="utf-8")
    with pytest.raises(ValueError, match="alert_engine.dedup_window_minutes"):
        BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)


@pytest.mark.parametrize("value", [None, False, 1.5, -1, "15"])
def test_invalid_dedup_window_in_manifest(value, saved):
    directory, manifest, data = saved
    data["dedup_window_minutes"] = value
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="dedup_window_minutes"):
        BGLModelBundle.load(directory)


def test_default_dedup_drift_preserves_fatal_incident(tmp_path, lines, monkeypatch, caplog):
    path = tmp_path / "detection.yaml"
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    config = {"rule": dict(RULE, fatal_min_count=1), "alert_engine": {"dedup_window_minutes": 15}}
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    bundle = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    config["alert_engine"]["dedup_window_minutes"] = 0
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    windows = bundle.extract_windows(lines.iloc[:2].assign(severity_raw="FATAL"))
    frozen = DetectorAlertPipeline(bundle)
    assert frozen.deduplicator.window_mins == 15
    assert any(r.levelname == "WARNING" and "SHA-256" in r.message and "rule_thresholds" in r.message
               for r in caplog.records)
    result = frozen.detect(windows)
    assert result.counts_by_detector["Rule_FATAL"] == 2
    assert len([a for a in result.deduped_alerts if a.detector == "Rule_FATAL"]) == 1
    override = DetectorAlertPipeline(bundle, detection_config_path=path)
    assert override.deduplicator.window_mins == 0
    assert len([a for a in override.detect(windows).deduped_alerts if a.detector == "Rule_FATAL"]) == 2


def test_intermediate_bundle_validates_yaml_dedup(saved, tmp_path, monkeypatch):
    directory, manifest, data = saved
    del data["dedup_window_minutes"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    assert bundle.dedup_window_minutes is None
    path = tmp_path / "detection.yaml"
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    path.write_text("alert_engine: {dedup_window_minutes: 7}", encoding="utf-8")
    bridge = DetectorAlertPipeline(bundle)
    assert thresholds(bridge) == (2, 3, 4)
    assert bridge.deduplicator.window_mins == 7
    path.write_text("alert_engine: {dedup_window_minutes: false}", encoding="utf-8")
    with pytest.raises(ValueError, match="dedup_window_minutes"):
        DetectorAlertPipeline(bundle)
    resaved = Path(bundle.save(directory)["bundle_manifest"])
    assert "dedup_window_minutes" not in json.loads(resaved.read_text(encoding="utf-8"))


@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("change", ["rule", "dedup", "crlf"])
def test_strict_rejects_config_drift(explicit, change, fitted, monkeypatch, tmp_path):
    from src.pipeline import ConfigDriftError

    bundle, raw = fitted
    path = tmp_path / "detection.yaml"
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    if change == "rule":
        raw = yaml.safe_dump({"rule": CHANGED}).encode()
    elif change == "dedup":
        raw += b"alert_engine: {dedup_window_minutes: 0}\n"
    else:
        raw = raw.replace(b"\n", b"\r\n")
    path.write_bytes(raw)
    with pytest.raises(ConfigDriftError, match="SHA-256") as caught:
        DetectorAlertPipeline(bundle, detection_config_path=path if explicit else None, strict_config=True)
    assert isinstance(caught.value, ValueError)


@pytest.mark.parametrize("key", ["rule_thresholds", "dedup_window_minutes", "detection_config_sha256"])
def test_strict_rejects_missing_freeze_metadata(key, saved, fitted, tmp_path):
    from src.pipeline import ConfigDriftError

    directory, manifest, data = saved
    del data[key]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    assert getattr(bundle, key) is None
    path = tmp_path / "detection.yaml"
    path.write_bytes(fitted[1])
    with pytest.raises(ConfigDriftError, match=key):
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)


@pytest.mark.parametrize("invalid", [1, "true"])
def test_detector_rejects_non_bool_strict_config(invalid, fitted):
    with pytest.raises(ValueError, match="strict_config must be a bool"):
        DetectorAlertPipeline(fitted[0], strict_config=invalid)


@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("strict", [False, True])
def test_single_detection_config_read(explicit, strict, fitted, tmp_path, monkeypatch, lines):
    from unittest.mock import patch

    bundle, raw = fitted
    path = tmp_path / "detection.yaml"
    path.write_bytes(raw)
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    windows = bundle.extract_windows(lines.iloc[:2].assign(severity_raw="FATAL"))
    with patch("builtins.open", wraps=open) as spy:
        bridge = DetectorAlertPipeline(bundle, detection_config_path=path if explicit else None, strict_config=strict)
        assert thresholds(bridge) == (2, 3, 4)
        assert bridge.detect(windows).counts_by_detector["Rule_FATAL"] == 0
    assert [Path(c.args[0]) for c in spy.call_args_list if str(c.args[0]).endswith("detection.yaml")] == [path]


@pytest.mark.parametrize("section,value", [("alert_engine", []), ("versions", False),
                                           ("alert_engine", {"dedup_window_minutes": "15"})])
def test_override_rejects_invalid_sections(section, value, fitted, tmp_path):
    path = tmp_path / "detection.yaml"
    path.write_text(yaml.safe_dump({"rule": RULE, section: value}), encoding="utf-8")
    with pytest.raises(ValueError, match=section):
        DetectorAlertPipeline(fitted[0], detection_config_path=path)


def test_override_versions_prefer_bundle_and_fill_missing_keys(fitted, tmp_path):
    bundle, _ = fitted
    path = tmp_path / "detection.yaml"
    versions = {"if_version": "override", "rule_version": "custom"}
    path.write_text(yaml.safe_dump({"rule": RULE, "versions": versions}), encoding="utf-8")
    bridge = DetectorAlertPipeline(bundle, detection_config_path=path)
    assert bridge.factory.detector_versions == {**versions, **bundle.versions}


@pytest.mark.parametrize("config,reason", [
    ({"alert_engine": {"dedup_window_minutes": 7}}, "thiếu mục cấu hình 'rule'"),
    ({"rule": {"rare_template_burst_min": 4}}, r"missing rule\.new_template_min_lines"),
    ({"rule": {"new_template_min_lines": 3}}, r"missing rule\.rare_template_burst_min"),
])
def test_strict_rejects_incomplete_fitted_rule(config, reason, tmp_path, lines, monkeypatch):
    from src.pipeline import ConfigDriftError

    path = tmp_path / "detection.yaml"
    path.write_bytes(yaml.safe_dump(config).encode())
    bundle = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    assert bundle.detection_config_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    frozen = dict(bundle.rule_thresholds)
    monkeypatch.setattr("src.pipeline.detector_bridge.DEFAULT_DETECTION_CONFIG", str(path))
    with pytest.raises(ConfigDriftError, match=reason) as caught:
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)
    assert isinstance(caught.value, ValueError)
    with pytest.raises(ConfigDriftError, match=reason):
        DetectorAlertPipeline(bundle, strict_config=True)

    bridge = DetectorAlertPipeline(bundle, strict_config=False)
    assert thresholds(bridge) == (frozen["fatal_min_count"], frozen["new_template_min_lines"],
                                  frozen["rare_template_burst_min"])
    assert bundle.rule_thresholds == frozen


@pytest.mark.parametrize("key,value,reason", [
    ("rule_thresholds", dict(RULE, fatal_min_count=3), "rule thresholds"),
    ("dedup_window_minutes", 0, "dedup_window_minutes"),
])
def test_strict_rejects_tampered_manifest_with_matching_hash(key, value, reason, saved, fitted, tmp_path):
    from src.pipeline import ConfigDriftError

    directory, manifest, data = saved
    data[key] = value
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    path = tmp_path / "detection.yaml"
    path.write_bytes(fitted[1])
    assert bundle.detection_config_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ConfigDriftError, match=reason):
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)


@pytest.mark.parametrize("section,value,reason", [
    ("rule", [], "rule"),
    ("rule", dict(RULE, fatal_min_count=True), "fatal_min_count"),
    ("rule", dict(RULE, rare_template_train_max=0), "rare_template_train_max"),
    ("alert_engine", [], "alert_engine"),
    ("alert_engine", {"dedup_window_minutes": False}, "dedup_window_minutes"),
])
def test_strict_rejects_invalid_values_with_matching_hash(section, value, reason, saved, tmp_path):
    from src.pipeline import ConfigDriftError

    directory, manifest, data = saved
    path = tmp_path / "detection.yaml"
    path.write_bytes(yaml.safe_dump({"rule": RULE, section: value}).encode())
    data["detection_config_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    with pytest.raises(ConfigDriftError, match=reason):
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)


def test_strict_parses_once_and_applies_optional_defaults(tmp_path, lines):
    from unittest.mock import patch

    path = tmp_path / "detection.yaml"
    raw = b"rule: {new_template_min_lines: 3, rare_template_burst_min: 4}\nalert_engine: null\n"
    path.write_bytes(raw)
    bundle = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    with patch("src.pipeline.detector_bridge.yaml", wraps=yaml) as parser:
        bridge = DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)
    parser.load.assert_called_once()
    assert parser.load.call_args.args == (raw,)
    assert thresholds(bridge) == (1, 3, 4)
    assert bridge.deduplicator.window_mins == 15


@pytest.fixture(scope="module")
def fitted_with_versions(tmp_path_factory, lines):
    path = tmp_path_factory.mktemp("versions") / "detection.yaml"
    versions = {"rule_version": 2, "if_version": "custom_if"}
    path.write_bytes(yaml.safe_dump({"rule": RULE, "versions": versions}).encode())
    return BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10), path


def test_strict_explicit_versions_parse_once(fitted_with_versions):
    from unittest.mock import patch

    bundle, path = fitted_with_versions
    with patch("src.pipeline.detector_bridge.yaml", wraps=yaml) as parser:
        bridge = DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)
    parser.load.assert_called_once()
    assert parser.load.call_args.args == (path.read_bytes(),)
    assert bridge.factory.detector_versions == {"rule_version": "2", "if_version": "custom_if"}


@pytest.mark.parametrize("explicit,key", [
    (True, "rule_version"), (True, "if_version"), (True, "extra"), (True, None),
    (False, "if_version"), (False, None),
])
def test_strict_manifest_versions_drift(explicit, key, fitted_with_versions, fitted, tmp_path):
    from src.pipeline import ConfigDriftError

    if explicit:
        original, path = fitted_with_versions
    else:
        original, raw = fitted
        path = tmp_path / "detection.yaml"
        path.write_bytes(raw)
        assert original.versions == {"if_version": "if_bgl_v1.0"}
    directory = tmp_path / "bundle"
    manifest = Path(original.save(directory)["bundle_manifest"])
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if key is None:
        del data["versions"]
    else:
        data["versions"][key] = "changed"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    assert bundle.detection_config_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ConfigDriftError, match="versions differ from bundle metadata") as caught:
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)
    assert isinstance(caught.value, ValueError)


@pytest.mark.parametrize("duration,tampered", [(300, 600), (600, 300)])
def test_strict_manifest_window_drift(duration, tampered, fitted, lines, tmp_path):
    from src.pipeline import ConfigDriftError

    path = tmp_path / "detection.yaml"
    if duration == 300:
        original, raw = fitted
        path.write_bytes(raw)
    else:
        config = {"rule": RULE, "alert_engine": {"window_duration_sec": duration}}
        path.write_bytes(yaml.safe_dump(config).encode())
        original = BGLModelBundle.fit_from_clean_train(lines, detection_config=path, min_train_rows=10)
    directory = tmp_path / "bundle"
    saved_paths = original.save(directory)
    matching = BGLModelBundle.load(directory)
    assert matching.win_sec == duration
    DetectorAlertPipeline(matching, detection_config_path=path, strict_config=True)

    for name in ("bundle_manifest", "manifest"):
        manifest = Path(saved_paths[name])
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["window_sec"] = tampered
        if name == "manifest":
            data["params"]["window_sec"] = tampered
        manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    assert bundle.win_sec == bundle.if_model.window_sec == tampered
    assert bundle.detection_config_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ConfigDriftError, match="window_duration_sec differs from bundle metadata"):
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)


@pytest.mark.parametrize("config,reason", [
    ([], "detection config mapping"),
    ({"rule": RULE, "versions": []}, "versions mapping"),
    ({"rule": RULE, "alert_engine": {"window_duration_sec": 0}}, "window_duration_sec"),
    ({"rule": RULE, "alert_engine": {"window_duration_sec": False}}, "window_duration_sec"),
    ({"rule": RULE, "alert_engine": {"window_duration_sec": "300"}}, "window_duration_sec"),
])
def test_strict_invalid_metadata_with_matching_hash(config, reason, saved, tmp_path):
    from src.pipeline import ConfigDriftError

    directory, manifest, data = saved
    path = tmp_path / "detection.yaml"
    path.write_bytes(yaml.safe_dump(config).encode())
    data["detection_config_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(data), encoding="utf-8")
    bundle = BGLModelBundle.load(directory)
    with pytest.raises(ConfigDriftError, match=reason):
        DetectorAlertPipeline(bundle, detection_config_path=path, strict_config=True)


def test_strict_missing_window_sec(fitted, tmp_path):
    from types import SimpleNamespace

    from src.pipeline.detector_bridge import ConfigDriftError, _resolve_detection_config

    bundle, raw = fitted
    path = tmp_path / "detection.yaml"
    path.write_bytes(raw)
    stub = SimpleNamespace(
        rule_thresholds=bundle.rule_thresholds, dedup_window_minutes=bundle.dedup_window_minutes,
        detection_config_sha256=bundle.detection_config_sha256, versions=bundle.versions,
    )
    with pytest.raises(ConfigDriftError, match="window_sec"):
        _resolve_detection_config(stub, detection_config_path=path, strict_config=True)
