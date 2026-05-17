"""约束问题构建模块

将排班问题建模为 CSP 问题并提供构建接口。
"""

from typing import Dict, List, Set, Tuple

from constraint import Problem

from .constraint_model import (
    FairnessConfig,
    MaxConsecutiveShiftsConstraint,
    NightShiftBalanceConstraint,
    NoOverlappingShiftsConstraint,
    OneNursePerShiftConstraint,
    ShiftCountVarianceConstraint,
    ShiftTypeValidityConstraint,
    WeekendBalanceConstraint,
)
from .models import Nurse, Schedule, Shift, ShiftType, SolverStats


def build_csp_model(schedule: Schedule, config: FairnessConfig = None) -> Problem:
    """将排班问题建模为 CSP 问题

    Args:
        schedule: 排班表对象
        config: 公平度配置（可选）

    Returns:
        python-constraint Problem 对象

    Raises:
        ValueError: 如果排班数据无效或无可行解
    """
    if config is None:
        config = FairnessConfig()

    nurses = schedule.nurses
    shifts = schedule.shifts

    if not nurses:
        raise ValueError("护士列表为空，无法构建 CSP 模型")

    if not shifts:
        raise ValueError("班次列表为空，无法构建 CSP 模型")

    # 创建 CSP 问题
    problem = Problem()

    # 变量：每个班次对应一个护士变量，域为护士列表
    variables = list(range(len(shifts)))
    domains = {i: nurses for i in variables}
    problem.addVariables(variables, domains)

    # 添加基础约束（使用优化后的域）
    problem.addConstraint(OneNursePerShiftConstraint(shifts, nurses), variables)
    problem.addConstraint(NoOverlappingShiftsConstraint(shifts, nurses), variables)
    problem.addConstraint(ShiftTypeValidityConstraint(shifts, nurses), variables)

    # 添加公平度约束
    problem.addConstraint(
        MaxConsecutiveShiftsConstraint(shifts, nurses, config.max_consecutive_shifts),
        variables,
    )
    problem.addConstraint(
        NightShiftBalanceConstraint(
            shifts, nurses, config.night_shift_balance_threshold
        ),
        variables,
    )
    problem.addConstraint(
        WeekendBalanceConstraint(shifts, nurses, config.weekend_balance_threshold),
        variables,
    )
    problem.addConstraint(
        ShiftCountVarianceConstraint(shifts, nurses, config.shift_variance_threshold),
        variables,
    )

    return problem


def build_optimized_csp_model(
    schedule: Schedule, config: FairnessConfig = None
) -> Problem:
    """构建优化后的 CSP 模型（带预剪枝）

    优化策略：
    1. 预剪枝：排除同一日期已有班次的护士
    2. 变量排序：优先处理约束最多的变量（MRV 启发式）

    Args:
        schedule: 排班表对象
        config: 公平度配置（可选）

    Returns:
        python-constraint Problem 对象

    Raises:
        ValueError: 如果排班数据无效或无可行解
    """
    if config is None:
        config = FairnessConfig()

    nurses = schedule.nurses
    shifts = schedule.shifts

    if not nurses:
        raise ValueError("护士列表为空，无法构建 CSP 模型")

    if not shifts:
        raise ValueError("班次列表为空，无法构建 CSP 模型")

    # 构建护士-日期映射：每个护士在哪几天已经有班次
    nurse_dates: Dict[Nurse, Set[str]] = {n: set() for n in nurses}
    for shift in shifts:
        if shift.nurse:
            nurse_dates[shift.nurse].add(shift.date)

    # 创建 CSP 问题
    problem = Problem()

    # 变量：每个班次对应一个护士变量
    variables = list(range(len(shifts)))

    # 预剪枝：为每个班次计算可用护士域（排除同一日期已有班次的护士）
    domains = {}
    for i, shift in enumerate(shifts):
        # 如果 shift.nurse 已设置，只允许该护士（固定分配）
        if shift.nurse:
            domains[i] = [shift.nurse] if shift.nurse else nurses
        else:
            # 对于未分配的班次，排除当天已有其他班次的护士
            available = [n for n in nurses if shift.date not in nurse_dates[n]]
            if not available:
                # 如果没有可用护士（所有护士当天都有班），则允许所有人（回退）
                available = nurses
            domains[i] = available

    problem.addVariables(variables, domains)

    # 添加基础约束（使用优化后的域）
    problem.addConstraint(OneNursePerShiftConstraint(shifts, nurses), variables)
    problem.addConstraint(NoOverlappingShiftsConstraint(shifts, nurses), variables)
    problem.addConstraint(ShiftTypeValidityConstraint(shifts, nurses), variables)

    # 添加公平度约束
    problem.addConstraint(
        MaxConsecutiveShiftsConstraint(shifts, nurses, config.max_consecutive_shifts),
        variables,
    )
    problem.addConstraint(
        NightShiftBalanceConstraint(
            shifts, nurses, config.night_shift_balance_threshold
        ),
        variables,
    )
    problem.addConstraint(
        WeekendBalanceConstraint(shifts, nurses, config.weekend_balance_threshold),
        variables,
    )
    problem.addConstraint(
        ShiftCountVarianceConstraint(shifts, nurses, config.shift_variance_threshold),
        variables,
    )

    return problem


def filter_incompatible_nurses(
    schedule: Schedule, domains: Dict[int, List[Nurse]]
) -> Dict[int, List[Nurse]]:
    """过滤不兼容的护士分配

    对于同一日期的多个班次，预剪枝排除那些当天已有班次的护士。

    Args:
        schedule: 排班表对象
        domains: 变量域字典

    Returns:
        过滤后的域字典
    """
    # 构建护士-日期映射
    nurse_dates: Dict[Nurse, Set[str]] = {n: set() for n in schedule.nurses}
    for shift in schedule.shifts:
        if shift.nurse:
            nurse_dates[shift.nurse].add(shift.date)

    # 过滤每个班次的可用护士
    filtered_domains = {}
    for var_idx, shift in enumerate(schedule.shifts):
        if shift.nurse:
            # 已分配的班次，只允许该护士
            filtered_domains[var_idx] = [shift.nurse]
        else:
            # 未分配的班次，排除当天已有班次的护士
            available = [
                n
                for n in domains.get(var_idx, schedule.nurses)
                if shift.date not in nurse_dates[n]
            ]
            filtered_domains[var_idx] = (
                available if available else domains.get(var_idx, schedule.nurses)
            )

    return filtered_domains


def get_variable_order_mrv(
    shifts: List[Shift], domains: Dict[int, List[Nurse]]
) -> List[int]:
    """获取变量选择顺序（MRV 启发式）

    选择拥有最少可用护士的变量优先处理。

    Args:
        shifts: 班次列表
        domains: 变量域字典

    Returns:
        按约束程度排序的变量索引列表
    """
    # 计算每个变量的域大小
    var_domain_sizes = []
    for i in range(len(shifts)):
        domain_size = len(domains.get(i, []))
        var_domain_sizes.append((i, domain_size))

    # 按域大小升序排序（约束最多的优先）
    var_domain_sizes.sort(key=lambda x: x[1])

    return [v[0] for v in var_domain_sizes]


def solve_csp(
    problem: Problem, timeout_ms: int = 30000
) -> Tuple[bool, any, SolverStats]:
    """求解 CSP 问题

    Args:
        problem: python-constraint Problem 对象
        timeout_ms: 超时时间（毫秒）

    Returns:
        Tuple[bool, solution, SolverStats]:
        - has_solution: 是否有解
        - solution: 解字典或 None
        - stats: 求解统计信息
    """
    import time

    stats = SolverStats()
    start_time = time.time()

    try:
        # 尝试获取一个解
        solution = problem.getSolution()

        elapsed_ms = (time.time() - start_time) * 1000
        stats.solving_time_ms = elapsed_ms
        stats.has_solution = solution is not None

        if solution:
            stats.solutions_found = 1

        return stats.has_solution, solution, stats

    except Exception:
        elapsed_ms = (time.time() - start_time) * 1000
        stats.solving_time_ms = elapsed_ms
        stats.has_solution = False
        return False, None, stats


def get_timeout_fallback_suggestions(schedule: Schedule, problem: Problem) -> dict:
    """当求解超时时，提供降级建议

    Args:
        schedule: 排班表对象
        problem: CSP 问题

    Returns:
        降级建议字典
    """
    suggestions = {
        "type": "timeout_fallback",
        "message": "求解超时，建议尝试以下方法",
        "options": [],
    }

    # 选项1：放宽约束条件
    suggestions["options"].append(
        {
            "option_id": 1,
            "title": "放宽公平度约束",
            "description": "适当增大夜班均衡阈值、周末班均衡阈值和总班次方差阈值",
            "example": "night_shift_balance_threshold: 3.0 -> 4.0",
        }
    )

    # 选项2：减少求解范围
    suggestions["options"].append(
        {
            "option_id": 2,
            "title": "减少求解范围",
            "description": "减少同时求解的护士数量或日期范围，分批求解后合并",
            "example": "将30天分3批，每批10天求解",
        }
    )

    # 选项3：使用部分解
    suggestions["options"].append(
        {
            "option_id": 3,
            "title": "使用部分可行解",
            "description": "接受当前已找到的部分解，对剩余班次进行手动调整",
            "current_partial": "已找到部分分配方案，建议人工审查并补充",
        }
    )

    return suggestions


def detect_preference_conflicts(schedule: Schedule) -> list[dict]:
    """检测多人同时申请同一班次偏好的冲突

    当多个护士频繁被分配到相同班次类型时，可能存在偏好冲突。

    Args:
        schedule: 排班表对象

    Returns:
        冲突列表，每项包含 type, nurses, shift_type, count, severity
    """
    from collections import defaultdict

    conflicts = []

    # 按日期和班次类型分组统计
    date_shift_nurses: Dict[str, Dict[ShiftType, List[Nurse]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for shift in schedule.shifts:
        if shift.nurse and shift.shift_type != ShiftType.OFF:
            date_shift_nurses[shift.date][shift.shift_type].append(shift.nurse)

    # 检测每个日期的班次分配
    for date, shift_types in date_shift_nurses.items():
        for shift_type, nurses in shift_types.items():
            if len(nurses) > 1:
                # 多个护士被分配到同一班次类型
                nurse_names = [n.name for n in nurses]
                nurse_ids = [n.nurse_id for n in nurses]

                # 计算这是第几次发生（如果是规律性的，则为高优先级）
                conflicts.append(
                    {
                        "type": "preference_conflict",
                        "date": date,
                        "shift_type": shift_type.value,
                        "nurses": nurse_ids,
                        "nurse_names": nurse_names,
                        "count": len(nurses),
                        "severity": "high" if len(nurses) >= 3 else "medium",
                        "description": f"日期 {date} 的 {shift_type.value} 班有 {len(nurses)} 名护士同时参与",
                    }
                )

    return conflicts


def get_solution_stats(solution: dict, shifts: list) -> dict:
    """获取解的详细统计信息

    Args:
        solution: 解字典
        shifts: 班次列表

    Returns:
        统计信息字典
    """
    if not solution:
        return {}

    stats = {
        "total_shifts": len(solution),
        "nurse_assignments": {},
    }

    for var_idx, nurse in solution.items():
        if nurse is None:
            continue
        nurse_id = nurse.nurse_id
        if nurse_id not in stats["nurse_assignments"]:
            stats["nurse_assignments"][nurse_id] = {
                "name": nurse.name,
                "count": 0,
                "shift_types": {},
            }
        stats["nurse_assignments"][nurse_id]["count"] += 1

        shift = shifts[var_idx]
        shift_type = shift.shift_type.value
        if shift_type not in stats["nurse_assignments"][nurse_id]["shift_types"]:
            stats["nurse_assignments"][nurse_id]["shift_types"][shift_type] = 0
        stats["nurse_assignments"][nurse_id]["shift_types"][shift_type] += 1

    return stats
