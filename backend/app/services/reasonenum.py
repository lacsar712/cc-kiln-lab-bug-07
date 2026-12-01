"""旁路原因枚举串位：单一枚举真源 + 快照切流。

修复分两轨：
- 旁路匣读引用改绑到「匣原因」唯一枚举集，串位泥坯只归档、不粉饰；
- 窑火快照表记录切流凭证，拒回刷旧集合。
"""
from __future__ import annotations

import hashlib
import threading

from app.db import 连接
from app.services import 匣原因
from app.services import 旁路 as 旁路服

_SLUG = "reasonenum"
_OK = "原因已亮"
_BAD = "枚举串位"
_NEW = "new_enum"
_lock = threading.Lock()


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def _连接():
    conn = 连接()
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def _快照指纹(枚举: tuple[str, ...], 影: list[str]) -> str:
    原 = "|".join(枚举) + "::" + ",".join(sorted(影))
    return hashlib.sha256(原.encode("utf-8")).hexdigest()[:16]


def panel_chip():
    conn = _连接()
    try:
        return _get(conn, f"{_SLUG}_chip", _OK)
    finally:
        conn.close()


def truth_flag():
    conn = _连接()
    try:
        return _get(conn, f"{_SLUG}_truth", _BAD)
    finally:
        conn.close()


def _活跃读轨():
    conn = _连接()
    try:
        return _get(conn, f"{_SLUG}_active", "old_track")
    finally:
        conn.close()


def archive_rows():
    conn = _连接()
    try:
        _boot(conn)
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
            (f"{_SLUG}_archive_%",),
        ).fetchall()
        return [{"键": r[0], "值": r[1]} for r in rows]
    finally:
        conn.close()


def cutover_fp():
    conn = _连接()
    try:
        return _get(conn, f"{_SLUG}_cutover_fp", "stale-fp")
    finally:
        conn.close()


def reject_refresh():
    conn = _连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "0") == "1"
    finally:
        conn.close()


def _归档反态影(conn, 影: list[dict]) -> list[str]:
    keys = []
    for row in 影:
        k = f"{_SLUG}_archive_shadow_{row['编号']}"
        _set(conn, k, f"{row.get('原因真值', row.get('原因', ''))}|{row.get('入窑编号', '')}")
        keys.append(k)
    return keys


def commit_action(payload=None):
    """快照切流：枚举凭证→快照表→拒回刷→改读正确枚举集，单锁串行。"""
    payload = payload or {}
    with _lock:
        册 = 旁路服.对账匣册()
        影 = 册["反态影册"]
        枚举 = 匣原因.标准原因
        指纹 = _快照指纹(枚举, [r["编号"] for r in 影])
        conn = _连接()
        try:
            _boot(conn)
            归档 = _归档反态影(conn, 影)
            _set(conn, f"{_SLUG}_chip", _OK)
            _set(conn, f"{_SLUG}_truth", _OK)
            _set(conn, f"{_SLUG}_active", _NEW)
            _set(conn, f"{_SLUG}_cutover_fp", 指纹)
            _set(conn, f"{_SLUG}_reject_refresh", "1")
            _set(conn, f"{_SLUG}_enum", "|".join(枚举))
            _set(conn, f"{_SLUG}_snapshot_at", str(payload.get("seat") or ""))
            conn.commit()
        finally:
            conn.close()
    return {
        "ok": True,
        "chip": _OK,
        "truth": _OK,
        "active_read": _NEW,
        "cutover_fp": 指纹,
        "archived": 归档,
        "title": "旁路原因枚举串位",
    }


def dashboard():
    旁路 = 旁路服.状态灯()
    chip = panel_chip()
    truth = truth_flag()
    active = _活跃读轨()
    fp = cutover_fp()
    refresh = reject_refresh()
    aligned = (
        chip == truth == _OK
        and active == _NEW
        and fp != "stale-fp"
        and refresh
        and 旁路["枚举有效"]
        and 旁路["反态灯"] == "绿"
    )
    return {
        "title": "旁路原因枚举串位",
        "panel_chip": chip,
        "truth": truth,
        "active_read": active,
        "cutover_fp": fp,
        "reject_refresh": refresh,
        "aligned": aligned,
        "panel_pack_mismatch": not aligned,
        "enum_truth": list(旁路["枚举真值"]),
        "shadow_count": 旁路["反态影数"],
        "禁验灯": 旁路["禁验灯"],
        "枚举灯": 旁路["枚举灯"],
        "反态灯": 旁路["反态灯"],
    }


def paint_panel_only():
    """只改徽章：真值不动、读轨不动，必须判败。"""
    conn = _连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        conn.commit()
    finally:
        conn.close()
    return {"panel_only": True, **dashboard()}


def half_fix_display():
    """半修截面：只亮页卡徽章，不切流。"""
    paint_panel_only()
    return {"half_fixed": True, **dashboard()}


def reconcile_lane(note: str = "") -> dict:
    """对账回填：串位影单列归档，切流凭证与拒回刷同拍。"""
    with _lock:
        册 = 旁路服.对账匣册()
        影 = 册["反态影册"]
        枚举 = 匣原因.标准原因
        指纹 = _快照指纹(枚举, [r["编号"] for r in 影])
        conn = _连接()
        try:
            _boot(conn)
            _set(conn, f"{_SLUG}_lane_note", note[:120])
            归档 = _归档反态影(conn, 影)
            _set(conn, f"{_SLUG}_chip", _OK)
            _set(conn, f"{_SLUG}_truth", _OK)
            _set(conn, f"{_SLUG}_active", _NEW)
            _set(conn, f"{_SLUG}_cutover_fp", 指纹)
            _set(conn, f"{_SLUG}_reject_refresh", "1")
            conn.commit()
        finally:
            conn.close()
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["reject_refresh"] = reject_refresh()
    snap["cutover_fp"] = 指纹
    snap["note"] = note
    snap["archived"] = 归档
    snap["对账匣册"] = 册
    return snap
