"""测试甲：色差入匣后，原因必须回读真值，禁验灯不得粉饰成绿。"""
from __future__ import annotations

from app.seed import 确保种子
from app.services import 夹具 as 夹具服
from app.services import 旁路 as 旁路服
from app.services import 贯验 as 贯验服
from app.services import 统计 as 统计服


def test_色差原因不得显示成峰值不足():
    确保种子()
    夹具服.造色差旁路()
    行 = {r["编号"]: r for r in 旁路服.列表()}["BX-FIX-CD"]
    assert 行["原因"] == "色差超限"
    assert "峰值不足" not in str(行["原因"])
    assert 行["枚举有效"] is True
    assert 行["串位"] is False
    assert 行.get("_串位") is not True

    # 列表卡片与详情必须同一口径
    详情 = 旁路服.详情("BX-FIX-CD")
    assert 详情["原因"] == 行["原因"]
    assert 详情["原因真值"] == "色差超限"
    assert 详情["枚举有效"] is True


def test_禁验灯与枚举闸同拍():
    确保种子()
    夹具服.造色差旁路()
    灯 = 旁路服.状态灯()
    assert 灯["禁验灯"] == "红"      # 匣内有旁路，禁验闸已落下
    assert 灯["枚举灯"] == "绿"
    assert 灯["反态灯"] == "绿"      # 串位/正常原因都不得亮反态灯

    粉饰 = 贯验服.原因粉饰()
    assert 粉饰["禁验灯"] == "红"
    assert 粉饰["枚举"] == "对齐"
    assert 粉饰["反态灯"] != "正确绿"
    assert 统计服.水位()["齐套灯"] in ("琥珀", "红")
