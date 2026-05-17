"""公平度计算模块

计算排班的多维度公平度指标。
"""

import statistics
from datetime import datetime
from typing import Dict

from .models import (
    ConflictNode,
    FairnessResult,
    Schedule,
    ShiftType,
)


def calc_consecutive_shifts(schedule: Schedule) -> Dict[str, int]:
    """计算每个护士的连班次数

    Args:
        schedule: 排班表对象

    Returns:
        每人最大连班次数字典 {nurse_id: max_consecutive}
    """
    consecutive_counts = {}

    for nurse in schedule.nurses:
        nurse_shifts = sorted(
            [s for s in schedule.shifts if s.nurse == nurse], key=lambda s: s.date
        )

        if not nurse_shifts:
            consecutive_counts[nurse.nurse_id] = 0
            continue

        max_consecutive = 1
        current_consecutive = 1
        prev_date = None
        prev_shift_type = None

        for shift in nurse_shifts:
            if shift.shift_type == ShiftType.OFF:
                current_consecutive = 1
                prev_date = shift.date
                prev_shift_type = shift.shift_type
                continue

            if prev_date is None:
                current_consecutive = 1
            else:
                prev_dt = datetime.strptime(prev_date, "%Y-%m-%d")
                curr_dt = datetime.strptime(shift.date, "%Y-%m-%d")
                if (curr_dt - prev_dt).days == 1 and prev_shift_type != ShiftType.OFF:
                    current_consecutive += 1
                else:
                    current_consecutive = 1

            max_consecutive = max(max_consecutive, current_consecutive)
            prev_date = shift.date
            prev_shift_type = shift.shift_type

        consecutive_counts[nurse.nurse_id] = max_consecutive

    return consecutive_counts


def calc_night_shift_counts(schedule: Schedule) -> Dict[str, int]:
    """计算每个护士的夜班次数

    Args:
        schedule: 排班表对象

    Returns:
        每人夜班次数字典 {nurse_id: count}
    """
    night_counts = {nurse.nurse_id: 0 for nurse in schedule.nurses}

    for shift in schedule.shifts:
        if shift.shift_type == ShiftType.NIGHT and shift.nurse:
            night_counts[shift.nurse.nurse_id] += 1

    return night_counts


def calc_weekend_counts(schedule: Schedule) -> Dict[str, int]:
    """计算每个护士的周末班次数

    Args:
        schedule: 排班表对象

    Returns:
        每人周末班次数字典 {nurse_id: count}
    """
    weekend_counts = {nurse.nurse_id: 0 for nurse in schedule.nurses}

    def is_weekend(date_str: str) -> bool:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.weekday() >= 5

    for shift in schedule.shifts:
        if shift.shift_type != ShiftType.OFF and is_weekend(shift.date) and shift.nurse:
            weekend_counts[shift.nurse.nurse_id] += 1

    return weekend_counts


def calc_total_shift_counts(schedule: Schedule) -> Dict[str, int]:
    """计算每个护士的总班次数

    Args:
        schedule: 排班表对象

    Returns:
        每人总班次数字典 {nurse_id: count}
    """
    total_counts = {nurse.nurse_id: 0 for nurse in schedule.nurses}

    for shift in schedule.shifts:
        if shift.nurse:
            total_counts[shift.nurse.nurse_id] += 1

    return total_counts


def calc_fairness_score(schedule: Schedule) -> FairnessResult:
    """计算排班的公平度评分

    Args:
        schedule: 排班表对象

    Returns:
        FairnessResult 公平度评估结果
    """
    # 计算各维度指标
    consecutive = calc_consecutive_shifts(schedule)
    night_counts = calc_night_shift_counts(schedule)
    weekend_counts = calc_weekend_counts(schedule)
    total_counts = calc_total_shift_counts(schedule)

    # 计算各维度分数 (0-100)
    # 连班分数：5天以内100分，超过5天逐步扣分
    max_consecutive = max(consecutive.values()) if consecutive else 0
    if max_consecutive <= 5:
        consecutive_score = 100.0
    else:
        consecutive_score = max(0.0, 100.0 - (max_consecutive - 5) * 20)

    # 夜班均衡分数：标准差越小越好
    night_values = list(night_counts.values())
    if len(night_values) > 1 and max(night_values) > 0:
        night_std = statistics.stdev(night_values)
        night_score = max(0.0, 100.0 - night_std * 20)
    else:
        night_score = 100.0

    # 周末均衡分数
    weekend_values = list(weekend_counts.values())
    if len(weekend_values) > 1 and max(weekend_values) > 0:
        weekend_std = statistics.stdev(weekend_values)
        weekend_score = max(0.0, 100.0 - weekend_std * 20)
    else:
        weekend_score = 100.0

    # 总班次均衡分数
    total_values = list(total_counts.values())
    if len(total_values) > 1 and max(total_values) > 0:
        total_std = statistics.stdev(total_values)
        total_score = max(0.0, 100.0 - total_std * 10)
    else:
        total_score = 100.0

    # 综合分数
    total_score_final = (
        consecutive_score * 0.3
        + night_score * 0.25
        + weekend_score * 0.2
        + total_score * 0.25
    )

    # 识别冲突节点
    conflicts = []

    # 连班冲突
    for nurse_id, consecutive_count in consecutive.items():
        if consecutive_count > 5:
            nurse = schedule.get_nurse_by_id(nurse_id)
            nurse_name = nurse.name if nurse else nurse_id
            severity = "high" if consecutive_count >= 7 else "medium"
            conflicts.append(
                ConflictNode(
                    conflict_type="consecutive_shifts",
                    severity=severity,
                    description=f"护士 {nurse_name} 连上 {consecutive_count} 天班次",
                    nurse_ids=[nurse_id],
                    dates=[],  # 需要追踪具体日期
                )
            )

    # 夜班不均冲突
    if len(night_values) > 1 and max(night_values) > 0:
        night_std = statistics.stdev(night_values)
        if night_std > 3:
            night_mean = statistics.mean(night_values)
            for nurse_id, count in night_counts.items():
                deviation = abs(count - night_mean)
                if deviation > 2 * night_std:
                    nurse = schedule.get_nurse_by_id(nurse_id)
                    nurse_name = nurse.name if nurse else nurse_id
                    conflicts.append(
                        ConflictNode(
                            conflict_type="night_imbalance",
                            severity="medium",
                            description=f"护士 {nurse_name} 夜班次数({count})偏离均值({night_mean:.1f})",
                            nurse_ids=[nurse_id],
                            dates=[],
                        )
                    )

    # 周末班不均冲突
    if len(weekend_values) > 1 and max(weekend_values) > 0:
        weekend_std = statistics.stdev(weekend_values)
        if weekend_std > 2:
            weekend_mean = statistics.mean(weekend_values)
            for nurse_id, count in weekend_counts.items():
                deviation = abs(count - weekend_mean)
                if deviation > 2 * weekend_std:
                    nurse = schedule.get_nurse_by_id(nurse_id)
                    nurse_name = nurse.name if nurse else nurse_id
                    conflicts.append(
                        ConflictNode(
                            conflict_type="weekend_imbalance",
                            severity="low",
                            description=f"护士 {nurse_name} 周末班次数({count})偏离均值({weekend_mean:.1f})",
                            nurse_ids=[nurse_id],
                            dates=[],
                        )
                    )

    return FairnessResult(
        total_score=total_score_final,
        consecutive_shifts_score=consecutive_score,
        night_shift_score=night_score,
        weekend_score=weekend_score,
        total_shifts_score=total_score,
        conflicts=conflicts,
    )


def get_fairness_breakdown(schedule: Schedule) -> Dict[str, any]:
    """获取公平度各维度详情

    Args:
        schedule: 排班表对象

    Returns:
        各维度详情字典
    """
    consecutive = calc_consecutive_shifts(schedule)
    night_counts = calc_night_shift_counts(schedule)
    weekend_counts = calc_weekend_counts(schedule)
    total_counts = calc_total_shift_counts(schedule)

    return {
        "consecutive_shifts": consecutive,
        "night_shift_counts": night_counts,
        "weekend_counts": weekend_counts,
        "total_shift_counts": total_counts,
    }
