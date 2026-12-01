"""测试乙：对账不得把串位影误标正确绿，反态影须单列归档。"""
from __future__ import annotations

from app.db import 连接
from app.seed import 确保种子
from app.services import 夹具 as 夹具服
from app.services import 旁路 as 旁路服
from app.services import 贯验 as 贯验服
from app.services import reasonenum
from app.services import reasonenum_audit


def _插遗留串位影():
    确保种子()
    夹具服.造色差旁路()
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 旁路匣(编号,入窑编号,原因,入匣于,状态,备注) "
            "VALUES (?,?,?,?,?,?)",
            ("BX-SHADOW", "IN-FIX-CD", "色差", "2026-01-01T00:00:00", "待处置", "遗留串位影"),
        )
        conn.commit()
    finally:
        conn.close()


def test_串位影单列归档且亮红():
    _插遗留串位影()
    灯 = 旁路服.状态灯()
    assert 灯["枚举灯"] == "红"
    assert 灯["反态灯"] == "绿"          # 枚举串位不得亮反态灯
    对账 = 旁路服.对账匣册()
    assert [r["编号"] for r in 对账["正确册"]] == ["BX-FIX-CD"]
    assert [r["编号"] for r in 对账["反态影册"]] == ["BX-SHADOW"]

    回填 = reasonenum.reconcile_lane("对账匣册")
    assert any(
        r["键"].startswith("reasonenum_archive_shadow_") for r in 回填["archive"]
    )
    assert 回填["aligned"] is False      # 未切流前不得标绿


def test_half_fix_仍判败():
    半修 = reasonenum.half_fix_display()
    assert 半修["aligned"] is False
    assert 半修["panel_pack_mismatch"] is True
    assert 半修["truth"] != 半修["panel_chip"]


def _插反态双标记():
    """遗留反态：同一入窑批既在旁路匣又有合格检（现行闸已拦，只有旧账会有）。"""
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 出窑检(编号,入窑编号,硬度,色差,结论,检于,备注) "
            "VALUES (?,?,?,?,?,?,?)",
            ("CK-FIX-CD", "IN-FIX-CD", 7.2, 1.0, "合格", "2026-01-01T00:00:00", "遗留反态"),
        )
        conn.commit()
    finally:
        conn.close()


def test_反态双标记亮红且单列归档():
    确保种子()
    夹具服.造色差旁路()
    _插反态双标记()
    灯 = 旁路服.状态灯()
    assert 灯["反态灯"] == "红"
    assert [r["匣编号"] for r in 灯["反态影"]] == ["BX-FIX-CD"]
    assert 灯["反态影"][0]["检编号"] == "CK-FIX-CD"

    # 原因枚举仍是真值，不因反态而串位
    行 = {r["编号"]: r for r in 旁路服.列表()}["BX-FIX-CD"]
    assert 行["原因"] == "色差超限"
    assert 行["枚举有效"] is True

    # 对账只把实际反态单列，且正确册不受影响
    对账 = 旁路服.对账匣册()
    assert [r["编号"] for r in 对账["正确册"]] == ["BX-FIX-CD"]
    assert [r["编号"] for r in 对账["反态影册"]] == ["BX-FIX-CD"]
    assert 对账["反态影册"][0]["来源"] == "反态双标记"

    # 反态在时，看板不得单靠枚举合入就标绿
    看板 = reasonenum.reconcile_lane("反态对账")
    assert 看板["枚举灯"] == "绿"
    assert 看板["反态灯"] == "红"
    assert 看板["aligned"] is False
