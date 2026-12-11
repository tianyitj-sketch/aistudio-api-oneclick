"""Mihomo (Clash Meta) external-controller REST API bridge.

Allows the authenticated Web UI to inspect proxy groups, test latency,
and switch active nodes on a local/LAN Mihomo instance without exposing
Mihomo's controller port directly to the public internet.
"""

from __future__ import annotations

import ipaddress
import json
import os
import threading
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import httpx

from aistudio_api.config import resolve_data_dir
from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("mihomo")

_lock = threading.Lock()
_DEFAULT_TEST_URL = "https://www.gstatic.com/generate_204"


def _config_file() -> Path:
    override = os.getenv("AISTUDIO_MIHOMO_CONFIG_FILE", "").strip()
    if override:
        p = Path(override)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    return resolve_data_dir() / "mihomo_config.json"


def _infer_default_api_url() -> str:
    env_url = os.getenv("AISTUDIO_MIHOMO_API", "").strip()
    if env_url:
        return env_url.rstrip("/")
    proxy_env = (
        os.getenv("AISTUDIO_PROXY")
        or os.getenv("HTTPS_PROXY")
        or os.getenv("HTTP_PROXY")
        or ""
    ).strip()
    if proxy_env:
        try:
            parsed = urlparse(proxy_env if "://" in proxy_env else f"http://{proxy_env}")
            if parsed.hostname:
                return f"http://{parsed.hostname}:9090"
        except Exception:
            pass
    return "http://127.0.0.1:9090"


def _validate_api_url(url: str) -> str:
    clean = (url or "").strip().rstrip("/")
    if not clean:
        raise ValueError("Mihomo 控制地址不能为空")
    if "://" not in clean:
        clean = f"http://{clean}"
    parsed = urlparse(clean)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Mihomo 控制地址格式无效，例如 http://192.168.5.3:9090")
    host = parsed.hostname.strip().lower()
    # 阻断云厂商元数据网段，防止 SSRF
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast:
            raise ValueError("不允许访问链路本地或组播地址")
    except ValueError as exc:
        if "不允许" in str(exc):
            raise
    return clean


def load_config() -> dict[str, Any]:
    """Read Mihomo controller config from disk with env fallback."""
    path = _config_file()
    stored: dict[str, Any] = {}
    with _lock:
        if path.is_file():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    stored = raw
            except Exception as exc:
                logger.warning("读取 mihomo_config.json 失败: %s", exc)

    api_url = str(stored.get("api_url") or "").strip() or _infer_default_api_url()
    secret = str(
        stored.get("secret")
        if "secret" in stored
        else os.getenv("AISTUDIO_MIHOMO_SECRET", "")
    ).strip()
    test_url = str(stored.get("test_url") or "").strip() or _DEFAULT_TEST_URL
    configured = bool(stored.get("api_url") or os.getenv("AISTUDIO_MIHOMO_API"))
    return {
        "api_url": api_url.rstrip("/"),
        "secret": secret,
        "has_secret": bool(secret),
        "test_url": test_url,
        "configured": configured,
    }


def save_config(
    *,
    api_url: str,
    secret: str | None = None,
    test_url: str | None = None,
) -> dict[str, Any]:
    """Validate and persist Mihomo controller settings."""
    valid_url = _validate_api_url(api_url)
    current = load_config()
    new_secret = current["secret"] if secret is None else secret.strip()
    new_test_url = (test_url or "").strip() or current.get("test_url") or _DEFAULT_TEST_URL

    payload = {
        "api_url": valid_url,
        "secret": new_secret,
        "test_url": new_test_url,
    }
    path = _config_file()
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    return {
        "api_url": valid_url,
        "has_secret": bool(new_secret),
        "test_url": new_test_url,
        "configured": True,
    }


def _build_headers(secret: str) -> dict[str, str]:
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if secret:
        headers["Authorization"] = f"Bearer {secret}"
    return headers


def _create_direct_client(timeout: float = 8.0) -> httpx.AsyncClient:
    """Direct LAN client bypassing HTTP_PROXY / AISTUDIO_PROXY so requests never loop."""
    return httpx.AsyncClient(timeout=timeout, proxy=None, trust_env=False)


async def fetch_proxies() -> dict[str, Any]:
    """Fetch all proxy groups and nodes from Mihomo /proxies."""
    cfg = load_config()
    api_url = _validate_api_url(cfg["api_url"])
    headers = _build_headers(cfg["secret"])

    async with _create_direct_client(timeout=8.0) as client:
        resp = await client.get(f"{api_url}/proxies", headers=headers)
        if resp.status_code == 401:
            raise PermissionError("Mihomo 鉴权失败（401），请检查 Secret 密钥是否正确")
        resp.raise_for_status()
        data = resp.json()

    raw_proxies: dict[str, Any] = data.get("proxies") if isinstance(data, dict) else {}
    if not isinstance(raw_proxies, dict):
        raw_proxies = {}

    def _latest_delay(item: dict[str, Any]) -> int | None:
        hist = item.get("history")
        if isinstance(hist, list) and hist:
            last = hist[-1]
            if isinstance(last, dict):
                val = last.get("delay")
                if isinstance(val, (int, float)) and val > 0:
                    return int(val)
        return None

    groups: list[dict[str, Any]] = []
    nodes_map: dict[str, dict[str, Any]] = {}

    for name, info in raw_proxies.items():
        if not isinstance(info, dict):
            continue
        ptype = str(info.get("type") or "")
        all_list = info.get("all")
        delay = _latest_delay(info)
        nodes_map[name] = {
            "name": name,
            "type": ptype,
            "delay": delay,
            "alive": bool(info.get("alive", True)),
            "udp": bool(info.get("udp", False)),
        }
        if isinstance(all_list, list) and all_list:
            groups.append(
                {
                    "name": name,
                    "type": ptype,
                    "selectable": ptype.lower() in ("selector", "fallback"),
                    "now": str(info.get("now") or ""),
                    "all": [str(x) for x in all_list],
                    "hidden": bool(info.get("hidden", False)),
                    "icon": str(info.get("icon") or ""),
                }
            )

    # 优先把 Selector 可选策略组排前面，GLOBAL 放后面
    def _group_sort_key(g: dict[str, Any]) -> tuple[int, int, str]:
        is_global = 1 if g["name"].upper() == "GLOBAL" else 0
        is_selectable = 0 if g["selectable"] else 1
        return (is_selectable, is_global, g["name"].lower())

    groups.sort(key=_group_sort_key)

    return {
        "ok": True,
        "api_url": api_url,
        "groups": groups,
        "nodes": nodes_map,
    }


async def select_proxy(group_name: str, node_name: str) -> dict[str, Any]:
    """Switch active node in a Mihomo Selector group."""
    cfg = load_config()
    api_url = _validate_api_url(cfg["api_url"])
    headers = _build_headers(cfg["secret"])
    encoded_group = quote(group_name, safe="")

    async with _create_direct_client(timeout=8.0) as client:
        resp = await client.put(
            f"{api_url}/proxies/{encoded_group}",
            headers=headers,
            json={"name": node_name},
        )
        if resp.status_code == 401:
            raise PermissionError("Mihomo 鉴权失败（401），请检查 Secret 密钥")
        if resp.status_code not in (200, 204):
            detail = resp.text.strip()[:200] or f"HTTP {resp.status_code}"
            raise RuntimeError(f"切换节点失败: {detail}")

    return {"ok": True, "group": group_name, "now": node_name}


async def test_delay(
    *,
    group_name: str | None = None,
    node_name: str | None = None,
    timeout_ms: int = 5000,
) -> dict[str, Any]:
    """Measure latency for a single node or an entire Mihomo proxy group."""
    cfg = load_config()
    api_url = _validate_api_url(cfg["api_url"])
    headers = _build_headers(cfg["secret"])
    test_url = cfg.get("test_url") or _DEFAULT_TEST_URL
    clamped_timeout = max(1000, min(15000, int(timeout_ms or 5000)))

    async with _create_direct_client(timeout=(clamped_timeout / 1000.0) + 5.0) as client:
        if group_name:
            encoded = quote(group_name, safe="")
            resp = await client.get(
                f"{api_url}/group/{encoded}/delay",
                headers=headers,
                params={"timeout": clamped_timeout, "url": test_url},
            )
            if resp.status_code == 401:
                raise PermissionError("Mihomo 鉴权失败（401）")
            if resp.status_code == 200:
                delays = resp.json()
                return {
                    "ok": True,
                    "scope": "group",
                    "group": group_name,
                    "delays": delays if isinstance(delays, dict) else {},
                }
            # 部分旧内核不支持 /group/{name}/delay，回退提示
            raise RuntimeError(f"分组测速失败（HTTP {resp.status_code}）")

        if node_name:
            encoded = quote(node_name, safe="")
            resp = await client.get(
                f"{api_url}/proxies/{encoded}/delay",
                headers=headers,
                params={"timeout": clamped_timeout, "url": test_url},
            )
            if resp.status_code == 401:
                raise PermissionError("Mihomo 鉴权失败（401）")
            if resp.status_code == 200:
                body = resp.json()
                delay_val = body.get("delay") if isinstance(body, dict) else None
                return {
                    "ok": True,
                    "scope": "node",
                    "node": node_name,
                    "delay": int(delay_val) if isinstance(delay_val, (int, float)) else None,
                }
            return {
                "ok": False,
                "scope": "node",
                "node": node_name,
                "delay": None,
                "error": f"超时或不可达 (HTTP {resp.status_code})",
            }

    raise ValueError("必须指定 group_name 或 node_name")


__all__ = [
    "fetch_proxies",
    "load_config",
    "save_config",
    "select_proxy",
    "test_delay",
]
