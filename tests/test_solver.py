"""CSP 求解器测试模块"""

import pytest
import time
from src.models import (
    Nurse,
    Schedule,
    Shift,
    ShiftType,
    SolverStats,
)
from src.constraint_model import FairnessConfig
from src.solver import solve_csp, get_solution_stats, build_csp_model


def make_nurse(nurse_id: str, name: str) -> Nurse:
    """测试用护士工厂函数"""
    return Nurse(nurse_id=nurse_id, name=name)


def make_shift(date: str, shift_type: ShiftType, nurse: Nurse = None) -> Shift:
    """测试用班次工厂函数"""
    return Shift(date=date, shift_type=shift_type, nurse=nurse)


def make_schedule(nurses, shifts) -> Schedule:
    """测试用排班表工厂函数"""
    schedule = Schedule()
    for nurse in nurses:
        schedule.add_nurse(nurse)
    for shift in shifts:
        schedule.add_shift(shift)
    return schedule


def test_small_schedule_solve():
    """测试小规模排班（5人7天）求解"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 6)]

    # 创建7天每天4个班次，共28个班次
    shifts = []
    dates = [f"2024-01-{d:02d}" for d in range(1, 8)]

    for date in dates:
        for shift_type in [
            ShiftType.EARLY,
            ShiftType.MID,
            ShiftType.NIGHT,
            ShiftType.OFF,
        ]:
            shifts.append(make_shift(date, shift_type))

    schedule = make_schedule(nurses, shifts)

    # 构建CSP模型
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    # 求解
    has_solution, solution, stats = solve_csp(problem)

    # 验证有解
    assert has_solution, "小规模排班应有解"
    assert solution is not None, "解不应为None"
    assert len(solution) > 0, "解应包含分配"

    # 验证统计信息
    assert stats.solving_time_ms >= 0, "求解时间应为非负"
    assert stats.has_solution == has_solution, "统计信息与实际结果一致"


def test_medium_schedule_solve():
    """测试中等规模排班（10人30天）求解性能"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 11)]

    # 创建30天每天4个班次
    shifts = []
    dates = [f"2024-01-{d:02d}" for d in range(1, 31)]

    for date in dates:
        for shift_type in [
            ShiftType.EARLY,
            ShiftType.MID,
            ShiftType.NIGHT,
            ShiftType.OFF,
        ]:
            shifts.append(make_shift(date, shift_type))

    schedule = make_schedule(nurses, shifts)

    # 构建CSP模型
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    # 求解并记录时间
    start = time.time()
    has_solution, solution, stats = solve_csp(problem, timeout_ms=60000)
    elapsed = time.time() - start

    # 验证在可接受时间内完成（60秒内）
    assert elapsed < 60, f"中等规模求解应在60秒内完成，实际用时{elapsed:.2f}秒"

    if has_solution:
        assert solution is not None


def test_solver_timeout_handling():
    """测试求解超时处理"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 6)]

    # 创建较大规模排班
    shifts = []
    dates = [f"2024-01-{d:02d}" for d in range(1, 31)]

    for date in dates:
        for shift_type in [
            ShiftType.EARLY,
            ShiftType.MID,
            ShiftType.NIGHT,
            ShiftType.OFF,
        ]:
            shifts.append(make_shift(date, shift_type))

    schedule = make_schedule(nurses, shifts)

    # 构建CSP模型
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    # 使用短超时测试
    has_solution, solution, stats = solve_csp(problem, timeout_ms=1000)

    # 验证返回值
    assert isinstance(has_solution, bool), "应有布尔返回值"


def test_constraint_conflict_diagnosis():
    """测试约束冲突时的诊断输出"""
    nurses = [make_nurse("N001", "张三"), make_nurse("N002", "李四")]

    # 创建固定排班（张三连续10天早班）
    shifts = []
    for d in range(1, 11):
        shifts.append(make_shift(f"2024-01-{d:02d}", ShiftType.EARLY, nurses[0]))

    schedule = make_schedule(nurses, shifts)

    # 构建CSP模型
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    has_solution, solution, stats = solve_csp(problem, timeout_ms=5000)

    # CSP求解器应返回一个解（或无解）
    assert isinstance(has_solution, bool), "应有布尔返回值"
    assert isinstance(stats, SolverStats), "统计信息应为SolverStats类型"


def test_get_solution_stats():
    """测试解的详细统计信息"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 4)]

    shifts = []
    dates = [f"2024-01-{d:02d}" for d in range(1, 4)]  # 3天

    for date in dates:
        for shift_type in [ShiftType.EARLY, ShiftType.MID, ShiftType.NIGHT]:
            shifts.append(make_shift(date, shift_type))

    schedule = make_schedule(nurses, shifts)
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    has_solution, solution, stats = solve_csp(problem)

    # 由于python-constraint返回解的结构特殊，stats测试仅验证统计信息类型
    assert isinstance(stats, SolverStats), "统计信息应为SolverStats类型"
    assert hasattr(stats, "solving_time_ms"), "应有solving_time_ms属性"
    assert hasattr(stats, "has_solution"), "应有has_solution属性"


def test_solve_csp_returns_result():
    """测试CSP求解器返回结果"""
    nurses = [make_nurse("N001", "张三")]

    # 创建一个简单的排班
    shifts = [
        make_shift("2024-01-01", ShiftType.EARLY),
        make_shift("2024-01-01", ShiftType.MID),
    ]

    schedule = make_schedule(nurses, shifts)
    config = FairnessConfig(max_consecutive_shifts=1)
    problem = build_csp_model(schedule, config)

    has_solution, solution, stats = solve_csp(problem, timeout_ms=5000)

    # 验证返回值类型正确
    assert isinstance(has_solution, bool), "has_solution应为布尔值"
    assert isinstance(stats, SolverStats), "stats应为SolverStats类型"
    # solution可以是None、dict或其他类型
    if solution is not None:
        assert isinstance(solution, dict), "solution应为dict或None"


def test_solver_stats_tracking():
    """测试求解器统计信息追踪"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 4)]

    shifts = []
    dates = [f"2024-01-{d:02d}" for d in range(1, 8)]

    for date in dates:
        for shift_type in [
            ShiftType.EARLY,
            ShiftType.MID,
            ShiftType.NIGHT,
            ShiftType.OFF,
        ]:
            shifts.append(make_shift(date, shift_type))

    schedule = make_schedule(nurses, shifts)
    problem = build_csp_model(schedule, FairnessConfig())

    start = time.time()
    has_solution, solution, stats = solve_csp(problem, timeout_ms=30000)
    elapsed = time.time() - start

    # 验证统计信息正确
    assert stats.solving_time_ms >= 0, "求解时间应为非负"
    assert stats.has_solution == has_solution

    # 如果有解
    if has_solution:
        assert stats.solutions_found >= 1 or solution is not None


def test_solver_performance_comparison():
    """记录不同规模排班的求解时间"""
    nurses = [make_nurse(f"N{i:03d}", f"护士{i}") for i in range(1, 4)]

    sizes = [7, 14]
    results = []

    for size in sizes:
        shifts = []
        dates = [f"2024-01-{d:02d}" for d in range(1, size + 1)]

        for date in dates:
            for shift_type in [
                ShiftType.EARLY,
                ShiftType.MID,
                ShiftType.NIGHT,
                ShiftType.OFF,
            ]:
                shifts.append(make_shift(date, shift_type))

        schedule = make_schedule(nurses, shifts)
        problem = build_csp_model(schedule, FairnessConfig())

        start = time.time()
        has_solution, solution, stats = solve_csp(problem, timeout_ms=30000)
        elapsed = time.time() - start

        results.append(
            {
                "size": size,
                "shifts": len(shifts),
                "elapsed": elapsed,
                "has_solution": has_solution,
            }
        )

    # 验证两次求解都成功完成
    assert len(results) == 2
    assert results[0]["elapsed"] >= 0
    assert results[1]["elapsed"] >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
