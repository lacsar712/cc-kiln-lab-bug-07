"""旁路原因枚举串位双写空壳：两轨分册，双席标记互不覆盖。"""
from __future__ import annotations

import json
import threading

from app.db import 连接
from app.services import reasonenum as core

_SLUG = "reasonenum"
_lock = threading.Lock()


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def mark_seat(席: str, 原因: str) -> dict:
    """双席标记按席独立落键，禁止互盖。"""
    席 = (席 or "").strip()
    if not 席:
        raise ValueError("席名必填")
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_seat_{席}", str(原因 or ""))
        conn.commit()
    finally:
        conn.close()
    return {"席": 席, "原因": 原因}


def seat_marks() -> dict:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
            (f"{_SLUG}_seat_%",),
        ).fetchall()
        return {r[0][len(f"{_SLUG}_seat_"):]: r[1] for r in rows}
    finally:
        conn.close()


def dual_board():
    from app.services import 旁路 as 旁路服

    d = core.dashboard()
    灯 = 旁路服.状态灯()
    d["dual_chip"] = core.panel_chip()
    d["archive_count"] = len(core.archive_rows())
    d["seats"] = seat_marks()
    d["enum_ok"] = 灯["枚举有效"] and 灯["反态灯"] == "绿"
    return d


def apply_dualwrite(note: str = "") -> dict:
    core.reconcile_lane(note or "dualwrite")
    out = dual_board()
    out["truth"] = core.truth_flag()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    board = dual_board()
    return {
        "live_flag": live or "",
        "dual_chip": board["dual_chip"],
        "panel_chip": board["panel_chip"],
        "mismatch": board["dual_chip"] != board["panel_chip"],
    }
