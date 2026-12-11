"""Per-API-Key usage statistics tracker with atomic JSON persistence.

Tracks both daily (resetting by configured quota timezone date) and cumulative
request counts & token usage per configured API Key, plus admin/anonymous traffic.
"""

from __future__ import annotations

import json
import os
import threading
import time
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from aistudio_api.config import resolve_data_dir
from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("key_usage")

ADMIN_KEY_ID = "__admin__"
ANONYMOUS_KEY_ID = "__anonymous__"

_current_key_id: ContextVar[str | None] = ContextVar("aistudio_api_key_id", default=None)
_current_key_name: ContextVar[str | None] = ContextVar("aistudio_api_key_name", default=None)

_lock = threading.Lock()
_loaded = False
_store_path: Path | None = None
_data: dict[str, dict[str, Any]] = {}


def set_current_api_key(key_id: str | None, key_name: str | None) -> None:
    """Bind the authenticated API Key identity to the current async request context."""
    _current_key_id.set(key_id)
    _current_key_name.set(key_name)


def get_current_api_key() -> tuple[str | None, str | None]:
    """Return ``(key_id, key_name)`` bound to the current request context."""
    return _current_key_id.get(), _current_key_name.get()


def _resolve_usage_file() -> Path:
    override = os.getenv("AISTUDIO_KEY_USAGE_FILE", "").strip()
    if override:
        p = Path(override)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    return resolve_data_dir() / "key_usage.json"


def _today_date_str() -> str:
    tz_name = "Asia/Shanghai"
    try:
        from aistudio_api.infrastructure.gateway.model_defaults import (
            get_configured_quota_reset,
        )

        cfg = get_configured_quota_reset()
        tz_name = str(cfg.get("timezone") or "Asia/Shanghai")
    except Exception:
        pass
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Shanghai")
    return datetime.now(tz).strftime("%Y-%m-%d")


def _now_text() -> str:
    try:
        from aistudio_api.infrastructure.gateway.model_defaults import (
            get_configured_quota_reset,
        )

        tz_name = str(get_configured_quota_reset().get("timezone") or "Asia/Shanghai")
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Shanghai")
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")


def _empty_counters() -> dict[str, int]:
    return {
        "requests": 0,
        "success": 0,
        "errors": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
    }


def _empty_bucket(key_id: str, name: str, today: str) -> dict[str, Any]:
    return {
        "key_id": key_id,
        "name": name,
        "today_date": today,
        "today": _empty_counters(),
        "total": _empty_counters(),
        "last_used_at": None,
        "last_used_text": None,
        "models": {},
    }


def _ensure_loaded_locked() -> None:
    global _loaded, _store_path, _data
    target = _resolve_usage_file()
    if _loaded and _store_path == target:
        return
    _store_path = target
    _data = {}
    if target.is_file():
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                keys_map = raw.get("keys") if isinstance(raw.get("keys"), dict) else raw
                if isinstance(keys_map, dict):
                    for k, v in keys_map.items():
                        if isinstance(k, str) and isinstance(v, dict):
                            _data[k] = v
        except Exception as exc:
            logger.warning("读取 key_usage.json 失败，已重新初始化: %s", exc)
    _loaded = True


def _save_locked() -> None:
    if _store_path is None:
        return
    try:
        _store_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "keys": _data}
        tmp = _store_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(_store_path)
    except Exception as exc:
        logger.debug("保存 key_usage.json 失败: %s", exc)


def _roll_day_locked(bucket: dict[str, Any], today: str) -> None:
    if bucket.get("today_date") != today:
        bucket["today_date"] = today
        bucket["today"] = _empty_counters()


def _normalize_bucket_view(bucket: dict[str, Any], today: str, resolved_name: str | None = None) -> dict[str, Any]:
    today_counters = (
        dict(bucket.get("today") or _empty_counters())
        if bucket.get("today_date") == today
        else _empty_counters()
    )
    total_counters = dict(bucket.get("total") or _empty_counters())
    models_raw = bucket.get("models") if isinstance(bucket.get("models"), dict) else {}
    top_models = sorted(
        (
            {
                "model": m,
                "requests": int(v.get("requests", 0) or 0),
                "total_tokens": int(v.get("total_tokens", 0) or 0),
            }
            for m, v in models_raw.items()
            if isinstance(v, dict)
        ),
        key=lambda x: (x["requests"], x["total_tokens"]),
        reverse=True,
    )[:10]
    return {
        "key_id": str(bucket.get("key_id") or ""),
        "name": resolved_name or str(bucket.get("name") or "API Key"),
        "today_date": today,
        "today": {k: int(today_counters.get(k, 0) or 0) for k in _empty_counters()},
        "total": {k: int(total_counters.get(k, 0) or 0) for k in _empty_counters()},
        "last_used_at": bucket.get("last_used_at"),
        "last_used_text": bucket.get("last_used_text"),
        "top_models": top_models,
    }


def record_finish(
    key_id: str | None,
    key_name: str | None,
    *,
    ok: bool,
    model: str | None = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    total_tokens: int = 0,
) -> None:
    """Record a completed API request into the corresponding API Key usage bucket."""
    effective_id = (key_id or "").strip() or ANONYMOUS_KEY_ID
    if effective_id == ANONYMOUS_KEY_ID:
        effective_name = "免密访问"
    elif effective_id == ADMIN_KEY_ID:
        effective_name = "管理密码"
    else:
        effective_name = (key_name or "").strip() or "API Key"

    p_tok = max(0, int(prompt_tokens or 0))
    c_tok = max(0, int(completion_tokens or 0))
    t_tok = max(0, int(total_tokens or (p_tok + c_tok)))
    today = _today_date_str()
    now_ts = time.time()
    now_txt = _now_text()
    clean_model = (model or "").removeprefix("models/").strip()

    with _lock:
        _ensure_loaded_locked()
        bucket = _data.get(effective_id)
        if bucket is None:
            bucket = _empty_bucket(effective_id, effective_name, today)
            _data[effective_id] = bucket
        bucket["name"] = effective_name
        _roll_day_locked(bucket, today)

        for scope in ("today", "total"):
            c = bucket.setdefault(scope, _empty_counters())
            c["requests"] = int(c.get("requests", 0) or 0) + 1
            if ok:
                c["success"] = int(c.get("success", 0) or 0) + 1
            else:
                c["errors"] = int(c.get("errors", 0) or 0) + 1
            c["prompt_tokens"] = int(c.get("prompt_tokens", 0) or 0) + p_tok
            c["completion_tokens"] = int(c.get("completion_tokens", 0) or 0) + c_tok
            c["total_tokens"] = int(c.get("total_tokens", 0) or 0) + t_tok

        bucket["last_used_at"] = now_ts
        bucket["last_used_text"] = now_txt

        if clean_model:
            models_map = bucket.setdefault("models", {})
            if isinstance(models_map, dict):
                m_entry = models_map.setdefault(
                    clean_model, {"requests": 0, "total_tokens": 0}
                )
                m_entry["requests"] = int(m_entry.get("requests", 0) or 0) + 1
                m_entry["total_tokens"] = int(m_entry.get("total_tokens", 0) or 0) + t_tok

        _save_locked()


def get_usage_for_key(key_id: str, resolved_name: str | None = None) -> dict[str, Any]:
    """Return normalized usage stats for a single API key."""
    today = _today_date_str()
    with _lock:
        _ensure_loaded_locked()
        bucket = _data.get(key_id)
        if bucket is None:
            bucket = _empty_bucket(key_id, resolved_name or "API Key", today)
        return _normalize_bucket_view(bucket, today, resolved_name=resolved_name)


def snapshot(configured_items: list[dict[str, str]] | None = None) -> dict[str, Any]:
    """Return full usage summary across all configured keys plus any historical/admin buckets."""
    today = _today_date_str()
    configured_map: dict[str, str] = {}
    ordered_keys: list[str] = []
    for item in configured_items or []:
        kv = str(item.get("key") or "").strip()
        if kv:
            configured_map[kv] = str(item.get("name") or "API Key").strip() or "API Key"
            ordered_keys.append(kv)

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()

    with _lock:
        _ensure_loaded_locked()
        for kv in ordered_keys:
            seen.add(kv)
            bucket = _data.get(kv) or _empty_bucket(kv, configured_map[kv], today)
            view = _normalize_bucket_view(bucket, today, resolved_name=configured_map[kv])
            view["configured"] = True
            view["key_preview"] = (
                f"{kv[:8]}...{kv[-4:]}" if len(kv) > 12 else "••••"
            )
            rows.append(view)

        for kv, bucket in _data.items():
            if kv in seen:
                continue
            label = (
                "管理密码"
                if kv == ADMIN_KEY_ID
                else "免密访问"
                if kv == ANONYMOUS_KEY_ID
                else str(bucket.get("name") or "已删除密钥")
            )
            view = _normalize_bucket_view(bucket, today, resolved_name=label)
            view["configured"] = False
            view["key_preview"] = (
                "admin"
                if kv == ADMIN_KEY_ID
                else "anonymous"
                if kv == ANONYMOUS_KEY_ID
                else (f"{kv[:8]}...{kv[-4:]}" if len(kv) > 12 else "deleted")
            )
            rows.append(view)

    totals_today = _empty_counters()
    totals_all = _empty_counters()
    for r in rows:
        for k in totals_today:
            totals_today[k] += int(r["today"].get(k, 0) or 0)
            totals_all[k] += int(r["total"].get(k, 0) or 0)

    return {
        "today_date": today,
        "items": rows,
        "totals": {
            "today": totals_today,
            "total": totals_all,
        },
    }


def reset_usage(key_id: str | None = None) -> int:
    """Clear usage stats for one key or all keys. Returns count of cleared entries."""
    with _lock:
        _ensure_loaded_locked()
        if key_id:
            existed = 1 if _data.pop(key_id, None) is not None else 0
            if existed:
                _save_locked()
            return existed
        count = len(_data)
        _data.clear()
        _save_locked()
        return count


def rename_key_label(key_id: str, new_name: str) -> None:
    """Update cached label when a configured key is renamed."""
    with _lock:
        _ensure_loaded_locked()
        bucket = _data.get(key_id)
        if bucket is not None:
            bucket["name"] = new_name
            _save_locked()


__all__ = [
    "ADMIN_KEY_ID",
    "ANONYMOUS_KEY_ID",
    "get_current_api_key",
    "get_usage_for_key",
    "record_finish",
    "rename_key_label",
    "reset_usage",
    "set_current_api_key",
    "snapshot",
]
