"""CSP 约束建模模块

定义排班公平度问题中的各种约束条件。
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple

from constraint import Constraint as CSPConstraint

from .models import Nurse, Shift, ShiftType


class Constraint:
    """约束基类"""

    name: str = "base"

    def get_description(self) -> str:
        """获取约束描述"""
        return self.name


class OneNursePerShiftConstraint(CSPConstraint):
    """每个班次仅一个护士约束"""

    def __init__(self, shifts: List[Shift], nurses: List[Nurse]):
        self.shifts = shifts
        self.nurses = nurses
        self.vardomains: Dict[int, List[Nurse]] = {}

        # 构建变量域名：每个班次可以是任意护士
        for i, shift in enumerate(shifts):
            self.vardomains[i] = nurses

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.vardomains[variable]

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查是否满足每个班次只有一个护士"""
        assigned_nurses = set(assignment.values())
        return len(assigned_nurses) == len(assignment)


class NoOverlappingShiftsConstraint(CSPConstraint):
    """护士同一时间不能多班约束"""

    def __init__(self, shifts: List[Shift], nurses: List[Nurse]):
        self.shifts = shifts
        self.nurses = nurses
        self.vardomains: Dict[int, List[Nurse]] = {}

        for i, shift in enumerate(shifts):
            self.vardomains[i] = nurses

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.vardomains[variable]

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查同一护士是否被分配到同一日期的多个班次"""
        date_nurse_map: Dict[str, set] = {}

        for var_idx, nurse in assignment.items():
            shift = self.shifts[var_idx]
            key = shift.date
            if key not in date_nurse_map:
                date_nurse_map[key] = set()
            if nurse in date_nurse_map[key]:
                return False
            date_nurse_map[key].add(nurse)

        return True


class ShiftTypeValidityConstraint(CSPConstraint):
    """班次类型有效性约束"""

    def __init__(self, shifts: List[Shift], nurses: List[Nurse]):
        self.shifts = shifts
        self.nurses = nurses

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.nurses

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """所有分配的护士都有效"""
        return all(nurse is not None for nurse in assignment.values())


class MaxConsecutiveShiftsConstraint(CSPConstraint):
    """连班次数上限约束"""

    def __init__(
        self, shifts: List[Shift], nurses: List[Nurse], max_consecutive: int = 5
    ):
        self.shifts = shifts
        self.nurses = nurses
        self.max_consecutive = max_consecutive

        # 构建日期排序的班次索引
        self.date_sorted_indices = sorted(
            range(len(shifts)), key=lambda i: shifts[i].date
        )

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.nurses

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查每个护士的连班次数是否超限"""
        # 按护士分组班次
        nurse_shifts: Dict[Nurse, List[Tuple[str, ShiftType]]] = {
            n: [] for n in self.nurses
        }

        for var_idx, nurse in assignment.items():
            if nurse is None:
                continue
            shift = self.shifts[var_idx]
            nurse_shifts[nurse].append((shift.date, shift.shift_type))

        # 按日期排序每个护士的班次
        for nurse in nurse_shifts:
            nurse_shifts[nurse].sort(key=lambda x: x[0])

        # 检查连班
        for nurse, shift_list in nurse_shifts.items():
            consecutive_count = 1
            prev_date = None
            prev_shift_type = None

            for date, shift_type in shift_list:
                if shift_type == ShiftType.OFF:
                    consecutive_count = 1
                    prev_date = date
                    prev_shift_type = shift_type
                    continue

                if prev_date is None:
                    consecutive_count = 1
                else:
                    # 检查是否连续（相邻日期）
                    from datetime import datetime

                    try:
                        prev_dt = datetime.strptime(prev_date, "%Y-%m-%d")
                        curr_dt = datetime.strptime(date, "%Y-%m-%d")
                        if (
                            curr_dt - prev_dt
                        ).days == 1 and prev_shift_type != ShiftType.OFF:
                            consecutive_count += 1
                        else:
                            consecutive_count = 1
                    except ValueError:
                        consecutive_count = 1

                if consecutive_count > self.max_consecutive:
                    return False

                prev_date = date
                prev_shift_type = shift_type

        return True


class NightShiftBalanceConstraint(CSPConstraint):
    """夜班频次均衡约束"""

    def __init__(
        self, shifts: List[Shift], nurses: List[Nurse], threshold: float = 3.0
    ):
        self.shifts = shifts
        self.nurses = nurses
        self.threshold = threshold

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.nurses

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查夜班分配的标准差是否在阈值内"""
        import statistics

        # 统计每人夜班数
        night_counts: Dict[Nurse, int] = {n: 0 for n in self.nurses}
        total_night = 0

        for var_idx, nurse in assignment.items():
            if nurse is None:
                continue
            shift = self.shifts[var_idx]
            if shift.shift_type == ShiftType.NIGHT:
                night_counts[nurse] += 1
                total_night += 1

        if total_night == 0:
            return True

        # 计算标准差
        counts = list(night_counts.values())
        if len(counts) > 1:
            std_dev = statistics.stdev(counts)
            return std_dev <= self.threshold
        return True


class WeekendBalanceConstraint(CSPConstraint):
    """周末班均衡约束"""

    def __init__(
        self, shifts: List[Shift], nurses: List[Nurse], threshold: float = 2.0
    ):
        self.shifts = shifts
        self.nurses = nurses
        self.threshold = threshold

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.nurses

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查周末班分配的标准差是否在阈值内"""
        import statistics
        from datetime import datetime

        def is_weekend(date_str: str) -> bool:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            return dt.weekday() >= 5  # 5=Saturday, 6=Sunday

        # 统计每人周末班数
        weekend_counts: Dict[Nurse, int] = {n: 0 for n in self.nurses}

        for var_idx, nurse in assignment.items():
            if nurse is None:
                continue
            shift = self.shifts[var_idx]
            if shift.shift_type != ShiftType.OFF and is_weekend(shift.date):
                weekend_counts[nurse] += 1

        # 计算标准差
        counts = list(weekend_counts.values())
        if len(counts) > 1 and max(counts) > 0:
            std_dev = statistics.stdev(counts)
            return std_dev <= self.threshold
        return True


class ShiftCountVarianceConstraint(CSPConstraint):
    """总班次方差约束"""

    def __init__(
        self, shifts: List[Shift], nurses: List[Nurse], threshold: float = 3.0
    ):
        self.shifts = shifts
        self.nurses = nurses
        self.threshold = threshold

    def get_variables(self) -> List[int]:
        return list(range(len(self.shifts)))

    def get_domain(self, variable: int) -> List[Nurse]:
        return self.nurses

    def is_satisfied(self, assignment: Dict[int, Nurse]) -> bool:
        """检查总班次数的标准差是否在阈值内"""
        import statistics

        # 统计每人总班次数
        shift_counts: Dict[Nurse, int] = {n: 0 for n in self.nurses}

        for var_idx, nurse in assignment.items():
            if nurse is None:
                continue
            shift_counts[nurse] += 1

        # 计算标准差
        counts = [c for c in shift_counts.values() if c > 0]
        if len(counts) > 1 and max(counts) > 0:
            std_dev = statistics.stdev(counts)
            return std_dev <= self.threshold
        return True


@dataclass
class FairnessConfig:
    """公平度配置"""

    max_consecutive_shifts: int = 5
    night_shift_balance_threshold: float = 3.0
    weekend_balance_threshold: float = 2.0
    shift_variance_threshold: float = 3.0
