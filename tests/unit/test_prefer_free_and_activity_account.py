from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from aistudio_api.application.account_rotator import AccountRotator
from aistudio_api.infrastructure.gateway import model_defaults
from aistudio_api.infrastructure.utils import activity_log, attempt_context


class _FakeAccountStore:
    def __init__(self, accounts: list[SimpleNamespace]) -> None:
        self._accounts = accounts

    def list_accounts(self) -> list[SimpleNamespace]:
        return list(self._accounts)


def _acc(acc_id: str, tier: str, auth_user: str = "0") -> SimpleNamespace:
    return SimpleNamespace(
        id=acc_id,
        name=acc_id,
        email=f"{acc_id}@gmail.com",
        tier=tier,
        auth_user=auth_user,
        group="default",
        enabled=True,
    )


def _write_rotator_cfg(tmp_path: Path, extra_rotator: dict[str, object]) -> Path:
    cfg_path = tmp_path / "config.yaml"
    base = model_defaults._default_config()
    rot = dict(base["rotator"])  # type: ignore[arg-type]
    rot.update(extra_rotator)
    base["rotator"] = rot
    cfg_path.write_text(yaml.safe_dump(base, allow_unicode=True), encoding="utf-8")
    return cfg_path


def test_prefer_free_exhausts_all_free_for_4h_and_38_flash_before_paid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg_path = _write_rotator_cfg(
        tmp_path,
        {
            "prefer_free_mode": "hydrogen_flash",
            "prefer_free_models": ["hydrogen", "3.8-flash"],
            "remember_paid_account": True,
        },
    )
    monkeypatch.setenv("AISTUDIO_CONFIG_FILE", str(cfg_path))
    model_defaults.invalidate_config_cache()
    monkeypatch.setattr("aistudio_api.application.account_rotator.settings.persist_rotator", False)

    free1 = _acc("free_1", "Free", "0")
    free2 = _acc("free_2", "Free", "1")
    plus1 = _acc("plus_1", "Plus", "2")
    pro1 = _acc("pro_1", "Pro", "3")
    store = _FakeAccountStore([free1, free2, plus1, pro1])
    rotator = AccountRotator(store)  # type: ignore[arg-type]

    # Even if free_1 and free_2 are already heavily used (40/50 = 80%), 4h & 3.8-flash MUST still pick Free over 0%-used Pro!
    for _ in range(40):
        rotator.record_success("free_1", model="gemini-4-hydrogen")
        rotator.record_success("free_2", model="gemini-4-hydrogen")
        rotator.record_success("free_1", model="gemini-3.8-flash")
        rotator.record_success("free_2", model="gemini-3.8-flash")

    pick_4h = asyncio.run(
        rotator.get_next_account(model="gemini-4-hydrogen", current_account_id="pro_1")
    )
    assert pick_4h is not None and pick_4h.tier == "Free"

    pick_38 = asyncio.run(
        rotator.get_next_account(model="gemini-3.8-flash", current_account_id="pro_1")
    )
    assert pick_38 is not None and pick_38.tier == "Free"

    # Once ALL Free accounts hit 429 cooldown on 4h, seamlessly fall back to Plus -> Pro!
    rotator.record_rate_limited("free_1", model="gemini-4-hydrogen")
    rotator.record_rate_limited("free_2", model="gemini-4-hydrogen")
    assert not rotator.has_available_tier("Free", model="gemini-4-hydrogen")

    fallback_plus = asyncio.run(
        rotator.get_next_account(model="gemini-4-hydrogen", current_account_id="free_1")
    )
    assert fallback_plus is not None and fallback_plus.id == "plus_1"

    rotator.record_rate_limited("plus_1", model="gemini-4-hydrogen")
    fallback_pro = asyncio.run(
        rotator.get_next_account(model="gemini-4-hydrogen", current_account_id="plus_1")
    )
    assert fallback_pro is not None and fallback_pro.id == "pro_1"


def test_remember_paid_account_returns_to_previous_paid_after_4h_switch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg_path = _write_rotator_cfg(
        tmp_path,
        {
            "prefer_free_mode": "hydrogen_flash",
            "remember_paid_account": True,
        },
    )
    monkeypatch.setenv("AISTUDIO_CONFIG_FILE", str(cfg_path))
    model_defaults.invalidate_config_cache()
    monkeypatch.setattr("aistudio_api.application.account_rotator.settings.persist_rotator", False)

    free1 = _acc("free_1", "Free", "0")
    pro1 = _acc("pro_1", "Pro", "1")
    pro2 = _acc("pro_2", "Pro", "2")
    store = _FakeAccountStore([free1, pro1, pro2])
    rotator = AccountRotator(store)  # type: ignore[arg-type]

    # User was previously using pro_2 (even with a couple requests already on it)
    rotator.record_success("pro_2", model="gemini-4-argon")
    rotator.record_success("pro_2", model="gemini-4-argon")
    rotator.remember_paid_account("pro_2", "Pro")

    # Active pointer moved to free_1 during a 4h call; now a 4a (argon) request arrives -> must return to pro_2!
    pick_paid = asyncio.run(
        rotator.get_next_account(
            model="gemini-4-argon",
            current_account_id="free_1",
            required_tiers=("Pro", "Ultra", "Ultra_20X"),
        )
    )
    assert pick_paid is not None and pick_paid.id == "pro_2"


def test_prefer_free_policy_modes_and_paid_model_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg_path = _write_rotator_cfg(tmp_path, {"prefer_free_mode": "off"})
    monkeypatch.setenv("AISTUDIO_CONFIG_FILE", str(cfg_path))
    model_defaults.invalidate_config_cache()
    assert not model_defaults.should_prefer_free_for_model("gemini-4-hydrogen")
    assert not model_defaults.should_prefer_free_for_model("gemini-3.8-flash")

    cfg_path = _write_rotator_cfg(tmp_path, {"prefer_free_mode": "hydrogen_flash"})
    monkeypatch.setenv("AISTUDIO_CONFIG_FILE", str(cfg_path))
    model_defaults.invalidate_config_cache()
    assert model_defaults.should_prefer_free_for_model("models/gemini-4-hydrogen")
    assert model_defaults.should_prefer_free_for_model("gemini-3.8-flash")
    assert not model_defaults.should_prefer_free_for_model("gemini-2.5-pro")
    assert not model_defaults.should_prefer_free_for_model("gemini-4-argon")

    cfg_path = _write_rotator_cfg(tmp_path, {"prefer_free_mode": "all_free"})
    monkeypatch.setenv("AISTUDIO_CONFIG_FILE", str(cfg_path))
    model_defaults.invalidate_config_cache()
    assert model_defaults.should_prefer_free_for_model("gemini-2.5-flash")
    # Paid models MUST never prefer Free even in all_free mode
    assert not model_defaults.should_prefer_free_for_model("gemini-4-argon")
    assert not model_defaults.should_prefer_free_for_model("gemini-4-carbon")


def test_activity_log_attributes_account_and_tier_when_begin_had_no_context() -> None:
    activity_log.clear()
    attempt_context.clear_attempt_account()

    # Simulate OpenAI fake-stream / sync / anti-truncation entering generate_complete before account selection
    entry_id = activity_log.begin(
        model="gemini-4-hydrogen",
        mode="假流式",
        protocol="openai",
        stream=True,
    )
    # Later ensure_active_account binds free_1 and syncs context
    attempt_context.set_attempt_account(
        account_id="free_1",
        email="free1@gmail.com",
        auth_user="3",
        tier="Free",
        model="gemini-4-hydrogen",
    )
    activity_log.update_current_account(
        account_id="free_1",
        account_email="free1@gmail.com",
        auth_user="3",
        account_tier="Free",
    )
    # Even if finish() is called without explicit account params (e.g. error path), it retains the real account + tier
    activity_log.finish(entry_id, status="ok", http_status=200, prompt_tokens=100, completion_tokens=50)

    snap = activity_log.snapshot(limit=5)
    assert snap["items"]
    item = snap["items"][0]
    assert item["account_id"] == "free_1"
    assert item["account_email"] == "free1@gmail.com"
    assert item["auth_user"] == "3"
    assert item["account_tier"] == "Free"
