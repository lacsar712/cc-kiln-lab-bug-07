"""旁路原因枚举串位切流：快照正确序，拒回刷旧枚举。"""
from __future__ import annotations

from app.services import reasonenum as core


def board():
    d = core.dashboard()
    d["cutover_fp"] = core.cutover_fp()
    d["reject_refresh"] = core.reject_refresh()
    return d


def append_cutover(ref_id: int, note: str = "") -> dict:
    core.reconcile_lane(note or f"cutover-{ref_id}")
    d = board()
    d["ref_id"] = ref_id
    d["panel_pack_mismatch"] = not d["aligned"]
    return d


def stale_refresh_guard() -> dict:
    """旧集合回刷必须被拒：纪元对不上即拒。"""
    fp = core.cutover_fp()
    refresh = core.reject_refresh()
    return {
        "reject_refresh": refresh,
        "stale": fp == "stale-fp",
        "fp": fp,
        "chip": core.panel_chip(),
    }
