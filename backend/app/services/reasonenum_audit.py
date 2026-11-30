"""旁路原因枚举串位审计汇总。"""
from __future__ import annotations

from app.services import reasonenum as core
from app.services import reasonenum_cutover as cut
from app.services import reasonenum_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
    }
