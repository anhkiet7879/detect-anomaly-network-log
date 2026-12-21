"""Pipeline tích hợp Train/Inference BGL cho Task K11–K14."""

from src.pipeline.detector_bridge import (
    DetectionBatchResult,
    DetectorAlertPipeline,
    classify_if_alert_type,
)
from src.pipeline.model_bundle import BGLModelBundle

__all__ = [
    "BGLModelBundle",
    "DetectionBatchResult",
    "DetectorAlertPipeline",
    "classify_if_alert_type",
]
