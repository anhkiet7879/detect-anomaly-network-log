"""Resolve playbooks by ID for GET /alerts/{id} (H11).

The K9 loader (src/alert/playbook_loader.py) has been merged. This module
still loads playbooks lazily. If a playbook is missing or malformed, the API
returns the alert with a null playbook field.
"""

import logging
from functools import lru_cache
from typing import Any, Dict, Optional, Protocol

logger = logging.getLogger(__name__)


class PlaybookProvider(Protocol):
    def get(self, playbook_id: str) -> Optional[Dict[str, Any]]: ...


class NullPlaybookProvider:
    """Dùng khi chưa có bộ nạp playbook."""

    def get(self, playbook_id: str) -> Optional[Dict[str, Any]]:
        return None


class LoaderPlaybookProvider:
    """Bọc PlaybookLoader của K9."""

    def __init__(self, loader: Any):
        self.loader = loader

    def get(self, playbook_id: str) -> Optional[Dict[str, Any]]:
        playbook = self.loader.get_by_id(playbook_id)
        if playbook is None:
            return None
        data = playbook.to_dict()
        data.pop("file_path", None)  # không lộ đường dẫn máy chủ ra API
        return data


@lru_cache
def get_playbook_provider() -> PlaybookProvider:
    """Nạp playbook một lần cho cả tiến trình API."""
    try:
        from src.alert.playbook_loader import PlaybookLoader
    except ImportError:
        logger.warning("Chưa có src.alert.playbook_loader (K9); playbook sẽ là null")
        return NullPlaybookProvider()
    try:
        return LoaderPlaybookProvider(PlaybookLoader())
    except Exception:  # thư mục/định dạng playbook lỗi: không làm sập API
        logger.exception("Không nạp được playbook; playbook sẽ là null")
        return NullPlaybookProvider()
