"""数据模型定义模块

定义排班数据的数据模型，包括护士、班次、日期等类定义。
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ShiftType(Enum):
    """班次类型枚举"""

    EARLY = "early"  # 早班
    MID = "mid"  # 中班
    NIGHT = "night"  # 夜班
    OFF = "off"  # 休息

    @classmethod
    def from_string(cls, value: str) -> "ShiftType":
        """从字符串解析班次类型"""
        mapping = {
            "early": cls.EARLY,
            "mid": cls.MID,
            "night": cls.NIGHT,
            "off": cls.OFF,
            "e": cls.EARLY,
            "m": cls.MID,
            "n": cls.NIGHT,
            "o": cls.OFF,
        }
        normalized = value.strip().lower()
        if normalized in mapping:
            return mapping[normalized]
        raise ValueError(f"未知的班次类型: {value}")


@dataclass
class Nurse:
    """护士数据模型"""

    nurse_id: str
    name: str
    department: Optional[str] = None
    shift_preferences: dict = field(default_factory=dict)

    def __hash__(self):
        return hash(self.nurse_id)

    def __eq__(self, other):
        if not isinstance(other, Nurse):
            return False
        return self.nurse_id == other.nurse_id


@dataclass
class Shift:
    """班次数据模型"""

    date: str  # 格式: YYYY-MM-DD
    shift_type: ShiftType
    nurse: Optional[Nurse] = None

    def __hash__(self):
        return hash((self.date, self.shift_type))

    def __eq__(self, other):
        if not isinstance(other, Shift):
            return False
        return self.date == other.date and self.shift_type == other.shift_type


@dataclass
class Schedule:
    """排班表数据模型"""

    nurses: list[Nurse] = field(default_factory=list)
    shifts: list[Shift] = field(default_factory=list)
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    def add_nurse(self, nurse: Nurse) -> None:
        """添加护士"""
        if nurse not in self.nurses:
            self.nurses.append(nurse)

    def add_shift(self, shift: Shift) -> None:
        """添加班次"""
        self.shifts.append(shift)

    def get_nurse_by_id(self, nurse_id: str) -> Optional[Nurse]:
        """根据ID获取护士"""
        for nurse in self.nurses:
            if nurse.nurse_id == nurse_id:
                return nurse
        return None

    def get_shifts_by_date(self, date: str) -> list[Shift]:
        """获取指定日期的所有班次"""
        return [s for s in self.shifts if s.date == date]

    def get_shifts_by_nurse(self, nurse: Nurse) -> list[Shift]:
        """获取指定护士的所有班次"""
        return [s for s in self.shifts if s.nurse == nurse]

    def get_shifts_by_type(self, shift_type: ShiftType) -> list[Shift]:
        """获取指定类型的所有班次"""
        return [s for s in self.shifts if s.shift_type == shift_type]


@dataclass
class ConflictNode:
    """冲突节点数据模型"""

    conflict_type: (
        str  # 类型: consecutive_shifts, night_imbalance, weekend_imbalance, etc.
    )
    severity: str  # 严重程度: high, medium, low
    description: str  # 描述
    nurse_ids: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)

    def __hash__(self):
        return hash((self.conflict_type, tuple(self.nurse_ids), tuple(self.dates)))


@dataclass
class FairnessResult:
    """公平度评估结果"""

    total_score: float = 0.0  # 0-100, 100为最公平
    consecutive_shifts_score: float = 0.0
    night_shift_score: float = 0.0
    weekend_score: float = 0.0
    total_shifts_score: float = 0.0
    conflicts: list[ConflictNode] = field(default_factory=list)

    def get_top_conflicts(self, n: int = 3) -> list[ConflictNode]:
        """获取最严重的n个冲突"""
        severity_order = {"high": 0, "medium": 1, "low": 2}
        sorted_conflicts = sorted(
            self.conflicts, key=lambda c: severity_order.get(c.severity, 3)
        )
        return sorted_conflicts[:n]


@dataclass
class SolverStats:
    """求解器统计信息"""

    solving_time_ms: float = 0.0
    iterations: int = 0
    solutions_found: int = 0
    timeout: bool = False
    has_solution: bool = False
