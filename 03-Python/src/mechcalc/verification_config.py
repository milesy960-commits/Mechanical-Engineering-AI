"""Arithmetic comparison policy, not a dimensional manufacturing tolerance."""

# Project policy: 0.1% covers the rounding of Example 10-1 (MD11 p.223,
# 108.3 N·m, and the 9549/9550 conversion convention). This is NOT the
# textbook's ±5% target transmission-ratio design allowance (CD6 p.16).
DEFAULT_RELATIVE_TOLERANCE_PERCENT = 0.1
TOLERANCE_SOURCE = (
    "项目数值复算策略：0.1%，依据《机械设计》第十一版例题10-1 p.223 "
    "显示精度及《机械设计课程设计》第6版 p.17 式(2-13)的9550换算；"
    "不是教材规定的制造公差或设计目标误差"
)
