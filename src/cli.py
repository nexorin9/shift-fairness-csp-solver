"""CLI 命令行入口模块

提供命令行接口，支持 evaluate、solve、report 子命令。
"""

import argparse
import json
import sys
from pathlib import Path

from .data_loader import DataLoadError, read_schedule, validate_schedule
from .fairness import calc_fairness_score
from .logger import setup_logging, log_fairness_calculation, log_conflict_detected
from .reporter import (
    display_adjustment_suggestions,
    generate_adjustment_suggestions,
    generate_fairness_report,
    generate_solution_report,
    to_json,
)
from .solver import build_csp_model, solve_csp
from .constraint_model import FairnessConfig


def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(
        description="科室排班公平度约束求解器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s evaluate --input data/sample_schedule.csv
  %(prog)s solve --input data/sample_schedule.csv --output optimized.csv
  %(prog)s evaluate --input data/sample_schedule.csv --format json
        """,
    )

    parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")
    parser.add_argument(
        "--log-level",
        "-l",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)",
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # evaluate 子命令
    eval_parser = subparsers.add_parser("evaluate", help="评估排班公平度")
    eval_parser.add_argument(
        "--input", "-i", required=True, help="输入排班文件路径 (CSV/Excel)"
    )
    eval_parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)",
    )
    eval_parser.add_argument("--config", "-c", help="公平度配置文件路径 (YAML)")

    # solve 子命令
    solve_parser = subparsers.add_parser("solve", help="求解优化排班")
    solve_parser.add_argument(
        "--input", "-i", required=True, help="输入排班文件路径 (CSV/Excel)"
    )
    solve_parser.add_argument("--output", "-o", help="输出文件路径 (可选)")
    solve_parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)",
    )
    solve_parser.add_argument(
        "--verbose", "-v", action="store_true", help="显示详细信息"
    )
    solve_parser.add_argument("--config", "-c", help="公平度配置文件路径 (YAML)")

    # report 子命令
    report_parser = subparsers.add_parser("report", help="生成综合报告")
    report_parser.add_argument(
        "--input", "-i", required=True, help="输入排班文件路径 (CSV/Excel)"
    )
    report_parser.add_argument("--output", "-o", help="输出文件路径 (可选)")

    args = parser.parse_args()

    # 初始化日志系统
    setup_logging(log_file="logs/solver.log", level=args.log_level)

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "evaluate":
            return handle_evaluate(args)
        elif args.command == "solve":
            return handle_solve(args)
        elif args.command == "report":
            return handle_report(args)
    except DataLoadError as e:
        print(f"[red]数据加载错误: {e}[/red]", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[red]错误: {e}[/red]", file=sys.stderr)
        if getattr(args, "verbose", False):
            raise
        return 1

    return 0


def handle_evaluate(args):
    """处理 evaluate 子命令"""
    from .reporter import batch_evaluate, generate_batch_report

    # 检查是否是批量模式（输入为目录）
    input_path = Path(args.input)
    if input_path.is_dir():
        # 批量模式：处理目录内所有 CSV/XLSX 文件
        csv_files = list(input_path.glob("*.csv"))
        xlsx_files = list(input_path.glob("*.xlsx")) + list(input_path.glob("*.xls"))
        all_files = [str(f) for f in csv_files + xlsx_files]

        if not all_files:
            print(f"[yellow]目录中未找到 CSV 或 Excel 文件: {args.input}[/yellow]")
            return 1

        print(f"[cyan]批量评估模式: 发现 {len(all_files)} 个文件[/cyan]")
        batch_results = batch_evaluate(all_files)
        generate_batch_report(batch_results)
        return 0

    # 单文件模式
    schedule = read_schedule(args.input)

    # 验证数据
    errors = validate_schedule(schedule)
    if errors:
        print("[yellow]警告: 排班数据存在以下问题:[/yellow]")
        for err in errors:
            print(f"  • {err.message} ({err.location})")

    # 计算公平度
    fairness_result = calc_fairness_score(schedule)

    # 记录公平度计算结果
    breakdown = {
        "consecutive_shifts": fairness_result.consecutive_shifts_score,
        "night_shifts": fairness_result.night_shift_score,
        "weekend_balance": fairness_result.weekend_score,
        "total_shifts": fairness_result.total_shifts_score,
    }
    log_fairness_calculation(fairness_result.total_score, breakdown)

    # 记录检测到的冲突
    for conflict in fairness_result.conflicts:
        log_conflict_detected(
            conflict.conflict_type, conflict.severity, conflict.nurse_ids
        )

    if args.format == "json":
        output = to_json(fairness_result)
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        generate_fairness_report(fairness_result)
        suggestions = generate_adjustment_suggestions(schedule, fairness_result)
        display_adjustment_suggestions(suggestions)

    return 0


def handle_solve(args):
    """处理 solve 子命令"""
    # 读取排班数据
    schedule = read_schedule(args.input)

    # 验证数据
    errors = validate_schedule(schedule)
    if errors:
        print("[yellow]警告: 排班数据存在以下问题:[/yellow]")
        for err in errors:
            print(f"  • {err.message} ({err.location})")

    # 构建 CSP 模型
    config = FairnessConfig()
    problem = build_csp_model(schedule, config)

    # 求解
    has_solution, solution, stats = solve_csp(problem)

    if has_solution:
        print("[green]✅ 求解成功[/green]")
        if args.format == "text":
            generate_solution_report(solution, stats, schedule)
        else:
            output = {
                "status": "success",
                "solving_time_ms": stats.solving_time_ms,
                "solutions_found": stats.solutions_found,
                "assignments": {str(k): v.nurse_id for k, v in solution.items() if v},
            }
            print(json.dumps(output, ensure_ascii=False, indent=2))

        # 输出优化建议
        fairness_result = calc_fairness_score(schedule)
        suggestions = generate_adjustment_suggestions(schedule, fairness_result)
        display_adjustment_suggestions(suggestions)
    else:
        print("[red]❌ 求解失败：未找到可行解[/red]")
        return 1

    return 0


def handle_report(args):
    """处理 report 子命令"""
    # 读取排班数据
    schedule = read_schedule(args.input)

    # 计算公平度
    fairness_result = calc_fairness_score(schedule)

    # 生成综合报告
    print("\n")
    generate_fairness_report(fairness_result)
    suggestions = generate_adjustment_suggestions(schedule, fairness_result)
    display_adjustment_suggestions(suggestions)

    return 0


if __name__ == "__main__":
    sys.exit(main())
