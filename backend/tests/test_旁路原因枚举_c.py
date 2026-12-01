"""测试丙：两路争窑时，双席标记不得互盖串位枚举。"""
from __future__ import annotations

import threading

from app.services import reasonenum
from app.services import reasonenum_dualwrite as 双写


def _并发(目标, 数=4):
    错误: list[Exception] = []
    栅栏 = threading.Barrier(数)

    def 跑(i):
        try:
            栅栏.wait()
            目标(i)
        except Exception as exc:  # noqa: BLE001
            错误.append(exc)

    线程 = [threading.Thread(target=跑, args=(i,)) for i in range(数)]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join()
    return 错误


def test_并发切流后看板一致():
    错误 = _并发(lambda i: reasonenum.commit_action({"seat": f"席-{i}"}))
    assert 错误 == []
    看板 = reasonenum.dashboard()
    assert 看板["aligned"] is True
    assert 看板["truth"] == 看板["panel_chip"] == "原因已亮"
    assert 看板["active_read"] == "new_enum"
    assert 看板["cutover_fp"] != "stale-fp"
    assert 看板["reject_refresh"] is True
    assert 看板["panel_pack_mismatch"] is False


def test_双席标记互不覆盖():
    双写.mark_seat("甲", "色差超限")
    双写.mark_seat("乙", "峰值不足")
    记 = 双写.seat_marks()
    assert 记["甲"] == "色差超限"
    assert 记["乙"] == "峰值不足"
    assert 记["甲"] != 记["乙"]

    看板 = 双写.dual_board()
    assert 看板["enum_ok"] is True
    assert 看板["dual_chip"] == 看板["panel_chip"]
