"""匣钵旁路原因枚举唯一真源：分类、规范行、归档册。"""
from __future__ import annotations

标准原因 = ("色差超限", "峰值不足", "裂纹")


def 归类(原因: str) -> tuple[str, bool]:
    """返回（真值, 是否命中标准枚举）。不做任何改绑/替代。"""
    真值 = str(原因 or "").strip()
    return 真值, 真值 in 标准原因


def 规范行(row: dict) -> dict:
    """列表卡片与详情共用同一口径：真值原样，串位单列。"""
    真值, 有效 = 归类(row.get("原因") or "")
    out = dict(row)
    out["原因"] = 真值
    out["原因真值"] = 真值
    out["枚举有效"] = 有效
    out["串位"] = not 有效
    out["归档册"] = "正确册" if 有效 else "反态影册"
    return out
