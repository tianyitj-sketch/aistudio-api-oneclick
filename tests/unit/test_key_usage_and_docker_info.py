from __future__ import annotations

import json
import os
from pathlib import Path

import httpx
import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse

from aistudio_api.api.dependencies import require_api_key_dependency
from aistudio_api.api.routes_system import protected_router, public_router
from aistudio_api.config import settings
from aistudio_api.infrastructure.utils import activity_log, key_usage


@pytest.fixture
def isolated_usage_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    usage_path = tmp_path / "key_usage.json"
    monkeypatch.setenv("AISTUDIO_KEY_USAGE_FILE", str(usage_path))
    key_usage.reset_usage()
    activity_log.clear()
    key_usage.set_current_api_key(None, None)
    yield usage_path
    key_usage.set_current_api_key(None, None)


def test_key_usage_record_persist_rename_rollover_and_reset(
    isolated_usage_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(key_usage, "_today_date_str", lambda: "2026-12-11")

    key_usage.record_finish(
        "sk-self-1234567890",
        "自用",
        ok=True,
        model="models/gemini-2.5-pro",
        prompt_tokens=100,
        completion_tokens=250,
        total_tokens=350,
    )
    key_usage.record_finish(
        "sk-friend-9876543210",
        "朋友",
        ok=False,
        model="gemini-2.5-flash",
        prompt_tokens=20,
        completion_tokens=0,
        total_tokens=20,
    )

    assert isolated_usage_file.is_file()
    persisted = json.loads(isolated_usage_file.read_text(encoding="utf-8"))
    assert "sk-self-1234567890" in persisted["keys"]
    assert "sk-friend-9876543210" in persisted["keys"]

    snap = key_usage.snapshot(
        [
            {"key": "sk-self-1234567890", "name": "自用"},
            {"key": "sk-friend-9876543210", "name": "朋友"},
        ]
    )
    assert snap["totals"]["today"]["requests"] == 2
    assert snap["totals"]["today"]["success"] == 1
    assert snap["totals"]["today"]["errors"] == 1
    assert snap["totals"]["today"]["total_tokens"] == 370
    assert snap["items"][0]["name"] == "自用"
    assert snap["items"][0]["today"]["total_tokens"] == 350
    assert snap["items"][0]["top_models"][0]["model"] == "gemini-2.5-pro"

    # Rename label updates persisted name
    key_usage.rename_key_label("sk-friend-9876543210", "老王")
    assert key_usage.get_usage_for_key("sk-friend-9876543210")["name"] == "老王"

    # Simulate next day rollover: today counters reset while total keeps history
    monkeypatch.setattr(key_usage, "_today_date_str", lambda: "2026-12-12")
    next_day = key_usage.snapshot(
        [{"key": "sk-self-1234567890", "name": "自用"}]
    )
    self_row = next(r for r in next_day["items"] if r["key_id"] == "sk-self-1234567890")
    assert self_row["today"]["requests"] == 0
    assert self_row["total"]["requests"] == 1
    assert self_row["total"]["total_tokens"] == 350

    # Reset single key
    cleared_one = key_usage.reset_usage("sk-friend-9876543210")
    assert cleared_one == 1
    assert key_usage.get_usage_for_key("sk-friend-9876543210")["total"]["requests"] == 0
    assert key_usage.get_usage_for_key("sk-self-1234567890")["total"]["requests"] == 1

    # Reset all
    cleared_all = key_usage.reset_usage()
    assert cleared_all == 1


@pytest.mark.asyncio
async def test_async_dependency_propagates_api_key_context_to_activity_and_stream(
    isolated_usage_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "api_keys", frozenset())
    monkeypatch.setattr(
        "aistudio_api.infrastructure.gateway.model_defaults.get_configured_api_key_items",
        lambda: [
            {"key": "sk-friend-secret-key", "name": "朋友"},
            {"key": "sk-self-secret-key", "name": "自用"},
        ],
    )
    monkeypatch.setattr(
        "aistudio_api.infrastructure.gateway.model_defaults.get_configured_api_keys",
        lambda: {"sk-friend-secret-key", "sk-self-secret-key"},
    )

    app = FastAPI()

    @app.post("/v1/chat/completions", dependencies=[Depends(require_api_key_dependency)])
    async def fake_chat():
        async def gen():
            eid = activity_log.begin(
                model="gemini-2.5-pro",
                stream=True,
                protocol="openai",
            )
            yield b"data: hello\n\n"
            activity_log.finish(
                eid,
                status="ok",
                prompt_tokens=12,
                completion_tokens=34,
                total_tokens=46,
            )

        return StreamingResponse(gen(), media_type="text/event-stream")

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer sk-friend-secret-key"},
        )
        assert resp.status_code == 200
        assert "hello" in resp.text

    # Activity snapshot exposes friendly name and NEVER exposes raw secret key
    act = activity_log.snapshot(limit=10)
    assert len(act["items"]) == 1
    entry = act["items"][0]
    assert entry["api_key_name"] == "朋友"
    assert "api_key_id" not in entry

    # Key usage recorded under the exact friend key
    usage = key_usage.get_usage_for_key("sk-friend-secret-key", resolved_name="朋友")
    assert usage["today"]["requests"] == 1
    assert usage["today"]["success"] == 1
    assert usage["today"]["total_tokens"] == 46


@pytest.mark.asyncio
async def test_docker_network_info_filters_bridge_ip_and_hides_windows_firewall(
    isolated_usage_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AISTUDIO_IN_DOCKER", "1")
    monkeypatch.setenv("AISTUDIO_PUBLIC_URL", "http://111.229.38.28:18080")
    monkeypatch.setattr(
        "aistudio_api.api.routes_system._detect_lan_ipv4_addresses",
        lambda: ["172.17.0.3", "192.168.5.3"],
    )

    app = FastAPI()
    app.include_router(public_router)
    app.include_router(protected_router)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://192.168.5.3:8180"
    ) as client:
        net_resp = await client.get("/pool/network-info")
        assert net_resp.status_code == 200
        net = net_resp.json()
        assert net["is_docker"] is True
        assert net["public_url"] == "http://111.229.38.28:18080"
        assert "172.17.0.3" not in net["lan_ips"]
        assert "192.168.5.3" in net["lan_ips"]
        assert net["firewall_cmd_ps"] == ""

        browsers_resp = await client.get("/pool/extension/browsers")
        assert browsers_resp.status_code == 200
        assert browsers_resp.json()["is_docker"] is True

        usage_resp = await client.get("/pool/key-usage")
        assert usage_resp.status_code == 200
        assert "totals" in usage_resp.json()

        reset_resp = await client.post("/pool/key-usage/reset", json={})
        assert reset_resp.status_code == 200
        assert reset_resp.json()["ok"] is True


@pytest.mark.asyncio
async def test_mihomo_config_and_routes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aistudio_api.infrastructure.utils import mihomo_client

    monkeypatch.setenv(
        "AISTUDIO_MIHOMO_CONFIG_FILE", str(tmp_path / "mihomo_config.json")
    )
    monkeypatch.setenv("AISTUDIO_PROXY", "http://192.168.5.3:7890")

    app = FastAPI()
    app.include_router(protected_router)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://192.168.5.3:8180"
    ) as client:
        # Infers LAN Mihomo host from AISTUDIO_PROXY
        cfg0 = (await client.get("/pool/mihomo/config")).json()
        assert cfg0["api_url"] == "http://192.168.5.3:9090"
        assert cfg0["has_secret"] is False

        # Rejects link-local metadata address
        bad = await client.put(
            "/pool/mihomo/config",
            json={"api_url": "http://169.254.169.254:80"},
        )
        assert bad.status_code == 400

        # Saves LAN address + secret without returning plaintext secret
        saved = await client.put(
            "/pool/mihomo/config",
            json={"api_url": "http://192.168.5.3:9090", "secret": "my-secret"},
        )
        assert saved.status_code == 200
        body = saved.json()
        assert body["ok"] is True
        assert body["has_secret"] is True
        assert "secret" not in body

        # Mock fetch_proxies and select_proxy
        async def fake_fetch():
            return {
                "ok": True,
                "api_url": "http://192.168.5.3:9090",
                "groups": [
                    {
                        "name": "Google",
                        "type": "Selector",
                        "selectable": True,
                        "now": "Japan-01",
                        "all": ["Japan-01", "SG-02"],
                        "hidden": False,
                        "icon": "",
                    }
                ],
                "nodes": {
                    "Japan-01": {"name": "Japan-01", "type": "VLESS", "delay": 112, "alive": True, "udp": True},
                    "SG-02": {"name": "SG-02", "type": "VLESS", "delay": 88, "alive": True, "udp": True},
                },
            }

        async def fake_select(group: str, node: str):
            return {"ok": True, "group": group, "now": node}

        monkeypatch.setattr(mihomo_client, "fetch_proxies", fake_fetch)
        monkeypatch.setattr(mihomo_client, "select_proxy", fake_select)

        proxies_resp = await client.get("/pool/mihomo/proxies")
        assert proxies_resp.status_code == 200
        assert proxies_resp.json()["groups"][0]["now"] == "Japan-01"

        sel_resp = await client.put(
            "/pool/mihomo/select", json={"group": "Google", "node": "SG-02"}
        )
        assert sel_resp.status_code == 200
        assert sel_resp.json()["now"] == "SG-02"
