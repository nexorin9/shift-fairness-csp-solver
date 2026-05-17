"""日志系统模块

提供结构化日志便于调试，支持多种日志级别和输出格式。
"""

import logging
import sys
from pathlib import Path
from typing import Optional

# 全局日志器实例
_logger: Optional[logging.Logger] = None
_log_level: int = logging.INFO


def setup_logging(
    log_file: Optional[str] = None, level: str = "INFO"
) -> logging.Logger:
    """配置日志系统

    Args:
        log_file: 日志文件路径，若为 None 则只输出到控制台
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)

    Returns:
        配置好的 Logger 实例
    """
    global _logger, _log_level

    # 转换日志级别字符串为 int
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
    }
    _log_level = level_map.get(level.upper(), logging.INFO)

    # 创建日志器
    _logger = logging.getLogger("shift_fairness")
    _logger.setLevel(_log_level)
    _logger.handlers.clear()

    # 格式化器
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(_log_level)
    console_handler.setFormatter(formatter)
    _logger.addHandler(console_handler)

    # 文件处理器（如果指定了日志文件）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(_log_level)
        file_handler.setFormatter(formatter)
        _logger.addHandler(file_handler)

    return _logger


def get_logger() -> logging.Logger:
    """获取全局日志器实例

    Returns:
        Logger 实例，若未初始化则返回默认日志器
    """
    global _logger
    if _logger is None:
        _logger = setup_logging(level="INFO")
    return _logger


def log_constraint_added(constraint_name: str, variable_count: int) -> None:
    """记录约束添加事件

    Args:
        constraint_name: 约束名称
        variable_count: 涉及的变量数量
    """
    logger = get_logger()
    logger.info(f"约束添加: {constraint_name}, 涉及 {variable_count} 个变量")


def log_solving_progress(
    current_iteration: int,
    total_variables: int,
    assigned_count: int,
    elapsed_time: float,
) -> None:
    """记录求解进度

    Args:
        current_iteration: 当前迭代次数
        total_variables: 总变量数
        assigned_count: 已分配变量数
        elapsed_time: 已用时间（秒）
    """
    logger = get_logger()
    logger.debug(
        f"求解进度: 迭代 {current_iteration}, "
        f"已分配 {assigned_count}/{total_variables} 变量, "
        f"耗时 {elapsed_time:.2f}s"
    )


def log_solution_found(
    solution_count: int, elapsed_time: float, total_constraints: int
) -> None:
    """记录找到解的事件

    Args:
        solution_count: 找到的解数量
        elapsed_time: 求解耗时（秒）
        total_constraints: 总约束数
    """
    logger = get_logger()
    logger.info(
        f"求解完成: 找到 {solution_count} 个可行解, "
        f"满足 {total_constraints} 个约束, 耗时 {elapsed_time:.2f}s"
    )


def log_no_solution(total_constraints: int, elapsed_time: float) -> None:
    """记录无解的情况

    Args:
        total_constraints: 总约束数
        elapsed_time: 求解耗时（秒）
    """
    logger = get_logger()
    logger.warning(
        f"无解: 在 {total_constraints} 个约束下无可行解, 耗时 {elapsed_time:.2f}s"
    )


def log_timeout_fallback(partial_solution: dict, unassigned_count: int) -> None:
    """记录超时降级事件

    Args:
        partial_solution: 部分解
        unassigned_count: 未分配变量数
    """
    logger = get_logger()
    logger.warning(
        f"超时降级: 获得部分解 ({len(partial_solution)} 个变量已分配), "
        f"仍有 {unassigned_count} 个变量未分配"
    )


def log_shift_processing(shift_id: str, date: str, available_nurses: list) -> None:
    """记录班次处理上下文（用于异常信息）

    Args:
        shift_id: 班次ID
        date: 日期
        available_nurses: 可用护士列表
    """
    logger = get_logger()
    logger.debug(f"班次处理: {shift_id} ({date}), 可用护士 {len(available_nurses)} 人")


def log_nurse_assignment(nurse_id: str, shift_id: str, date: str) -> None:
    """记录护士分配事件

    Args:
        nurse_id: 护士ID
        shift_id: 班次ID
        date: 日期
    """
    logger = get_logger()
    logger.debug(f"护士分配: {nurse_id} -> 班次 {shift_id} ({date})")


def log_error_with_context(error: Exception, context: dict) -> None:
    """记录异常信息，包含上下文

    Args:
        error: 异常对象
        context: 上下文信息字典
    """
    logger = get_logger()
    context_str = ", ".join(f"{k}={v}" for k, v in context.items())
    logger.error(f"异常: {type(error).__name__}: {error}, 上下文: {{{context_str}}}")


def log_fairness_calculation(fairness_score: float, breakdown: dict) -> None:
    """记录公平度计算结果

    Args:
        fairness_score: 公平度总分
        breakdown: 各维度分数字典
    """
    logger = get_logger()
    details = ", ".join(f"{k}={v:.1f}" for k, v in breakdown.items())
    logger.info(f"公平度评分: {fairness_score:.1f}/100 ({details})")


def log_conflict_detected(
    conflict_type: str, severity: str, involved_parties: list
) -> None:
    """记录冲突检测结果

    Args:
        conflict_type: 冲突类型
        severity: 严重程度
        involved_parties: 涉及的当事方
    """
    logger = get_logger()
    parties_str = ", ".join(str(p) for p in involved_parties)
    logger.warning(f"冲突检测: {conflict_type} [{severity}严重], 涉及: {parties_str}")
