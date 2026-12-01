"""裂窑旁路匣：色差/裂纹/峰值异常入匣，禁再贯验。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 入窑 as 入窑服
from app.services import 匣原因
from app.services import 窑规 as 窑规服


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute("SELECT * FROM 旁路匣 ORDER BY 入匣于 DESC").fetchall()
        return [匣原因.规范行(dict(r)) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 旁路匣 WHERE 编号=?", (编号,)).fetchone()
        return 匣原因.规范行(dict(row)) if row else None
    finally:
        conn.close()


def 入匣(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    入窑编号 = str(payload.get("入窑编号") or "").strip()
    原因 = str(payload.get("原因") or "").strip()
    备注 = str(payload.get("备注") or "")
    原因, 有效 = 匣原因.归类(原因)
    if not 编号 or not 入窑编号 or not 原因:
        raise ValueError("编号入窑原因必填")
    if not 有效:
        raise ValueError(f"原因须为标准枚举：{ '、'.join(匣原因.标准原因) }")
    批 = 入窑服.详情(入窑编号)
    if not 批:
        raise ValueError("入窑批不存在")
    if 批["状态"] in {"旁路", "已出"}:
        raise ValueError(f"入窑批状态不可再入匣：{批['状态']}")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 旁路匣 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("旁路编号已存在")
        现 = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO 旁路匣(编号,入窑编号,原因,入匣于,状态,备注) VALUES (?,?,?,?,?,?)",
            (编号, 入窑编号, 原因, 现, "待处置", 备注),
        )
        conn.execute("UPDATE 入窑批 SET 状态=? WHERE 编号=?", ("旁路", 入窑编号))
        conn.execute(
            "UPDATE 坯批 SET 状态=? WHERE 编号=?", ("旁路", 批["坯批编号"])
        )
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("旁路入匣", 编号, 原因, 现),
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 是否已旁路(入窑编号: str) -> bool:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 1 FROM 旁路匣 WHERE 入窑编号=? AND 状态!=?",
            (入窑编号, "已作废"),
        ).fetchone()
        return bool(row)
    finally:
        conn.close()


def 断言可贯验(入窑编号: str) -> None:
    if 窑规服.整值("旁路后禁贯验", 1) == 1 and 是否已旁路(入窑编号):
        raise ValueError("已入旁路匣，禁止出窑贯验")


def 禁验闸(入窑编号: str) -> dict:
    """禁验闸与原因枚举同口径：闸落则灯红，且读同一份枚举。"""
    已禁 = 窑规服.整值("旁路后禁贯验", 1) == 1 and 是否已旁路(入窑编号)
    return {
        "闸": "落下" if 已禁 else "放开",
        "禁验灯": "红" if 已禁 else "绿",
        "枚举": 匣原因.标准原因,
    }


def 反态影() -> list[dict]:
    """反态影：既入旁路匣又出了合格检的反态双标记，单列归档。"""
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 匣.编号 AS 匣编号, 匣.入窑编号, 匣.原因, 检.编号 AS 检编号, 检.结论 "
            "FROM 旁路匣 匣 JOIN 出窑检 检 ON 检.入窑编号 = 匣.入窑编号 "
            "WHERE 匣.状态 != '已作废' ORDER BY 匣.编号"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 状态灯() -> dict:
    """禁验灯跟主动匣真值，枚举灯只在唯一枚举真源判定；反态灯只认反态双标记。"""
    rows = [r for r in 列表() if r.get("状态") != "已作废"]
    串位 = [r for r in rows if r["串位"]]
    反态 = 反态影()
    return {
        "禁验灯": "红" if rows else "绿",
        "枚举灯": "红" if 串位 else "绿",
        "反态灯": "红" if 反态 else "绿",
        "串位数": len(串位),
        "反态影数": len(反态),
        "反态影": 反态,
        "枚举真值": 匣原因.标准原因,
        "枚举有效": not 串位,
    }


def 对账匣册() -> dict:
    """对账：正确册 / 反态影册 分册，禁把串位影标正确绿。"""
    rows = [r for r in 列表() if r.get("状态") != "已作废"]
    反态 = 反态影()
    影册 = [r for r in rows if not r["枚举有效"]]
    已列 = {r["编号"] for r in 影册}
    for r in 反态:
        if r["匣编号"] not in 已列:
            影册.append(
                {
                    "编号": r["匣编号"],
                    "原因": r["原因"],
                    "入窑编号": r["入窑编号"],
                    "来源": "反态双标记",
                }
            )
            已列.add(r["匣编号"])
    return {
        "正确册": [r for r in rows if r["枚举有效"]],
        "反态影册": 影册,
        "账实": "齐" if rows and not 影册 else ("无匣" if not rows else "有反态影"),
        "枚举真值": 匣原因.标准原因,
    }
