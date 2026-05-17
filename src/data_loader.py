"""数据加载模块

支持从 Excel 和 CSV 文件读取排班数据。
"""

from dataclasses import dataclass

from datetime import datetime
from pathlib import Path

import pandas as pd

from .models import Nurse, Schedule, Shift, ShiftType


class DataLoadError(Exception):
    """数据加载错误"""

    pass


def _sanitize_string(s: str) -> str:
    """清理字符串中的特殊字符

    Args:
        s: 输入字符串

    Returns:
        清理后的字符串
    """
    # 移除可能导致问题的控制字符，保留中文、英文、数字和常用标点
    import re

    # 保留中文、英文、数字、空格、常用标点
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)


def _parse_date(date_str: str) -> str:
    """解析日期字符串为标准格式 YYYY-MM-DD

    Args:
        date_str: 日期字符串

    Returns:
        标准格式日期字符串 YYYY-MM-DD

    Raises:
        DataLoadError: 日期格式无法解析
    """
    date_str = date_str.strip()

    # 尝试多种日期格式
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y%m%d",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    raise DataLoadError(f"无法解析日期: {date_str}")


def _load_csv(path: str) -> pd.DataFrame:
    """从 CSV 文件加载数据

    Args:
        path: 文件路径

    Returns:
        pandas DataFrame

    Raises:
        DataLoadError: 文件读取失败
    """
    try:
        df = pd.read_csv(path)
        return df
    except Exception as e:
        raise DataLoadError(f"CSV 文件读取失败: {path}, 错误: {e}")


def _load_excel(path: str) -> pd.DataFrame:
    """从 Excel 文件加载数据

    Args:
        path: 文件路径

    Returns:
        pandas DataFrame

    Raises:
        DataLoadError: 文件读取失败
    """
    try:
        # 尝试读取 schedule sheet
        df = pd.read_excel(path, sheet_name="schedule")
        return df
    except Exception:
        # 尝试读取第一个 sheet
        try:
            df = pd.read_excel(path, sheet_name=0)
            return df
        except Exception as e:
            raise DataLoadError(f"Excel 文件读取失败: {path}, 错误: {e}")


def read_schedule_file(path: str) -> pd.DataFrame:
    """自动检测文件格式并加载

    Args:
        path: 文件路径

    Returns:
        pandas DataFrame

    Raises:
        DataLoadError: 不支持的文件格式或读取失败
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix == ".csv":
        return _load_csv(path)
    elif suffix in [".xlsx", ".xls"]:
        return _load_excel(path)
    else:
        raise DataLoadError(f"不支持的文件格式: {suffix}，仅支持 .csv 和 .xlsx")


def read_schedule(path: str) -> Schedule:
    """从文件读取排班数据构建 Schedule 对象

    Args:
        path: 文件路径

    Returns:
        Schedule 对象

    Raises:
        DataLoadError: 数据格式错误
    """
    df = read_schedule_file(path)

    # 检查必要的列
    required_columns = ["date", "nurse_id", "nurse_name", "shift_type"]
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise DataLoadError(f"缺少必要的列: {missing}")

    # 构建 Schedule
    schedule = Schedule()

    # 解析护士数据，处理缺失姓名和特殊字符
    nurse_map = {}
    for _, row in df.iterrows():
        nurse_id = (
            str(row["nurse_id"]).strip() if pd.notna(row["nurse_id"]) else "UNKNOWN"
        )

        # 处理护士姓名缺失
        nurse_name_raw = row["nurse_name"]
        if pd.isna(nurse_name_raw) or str(nurse_name_raw).strip() == "":
            # 姓名缺失时，使用占位符
            nurse_name = f"未知姓名-{nurse_id}"
        else:
            # 处理特殊字符，移除可能导致问题的字符
            nurse_name = _sanitize_string(str(nurse_name_raw).strip())

        department = row.get("department", None)
        if pd.notna(department):
            department = _sanitize_string(str(department).strip())

        if nurse_id not in nurse_map:
            nurse = Nurse(nurse_id=nurse_id, name=nurse_name, department=department)
            nurse_map[nurse_id] = nurse
            schedule.add_nurse(nurse)

    # 解析班次数据
    for _, row in df.iterrows():
        date_str = row["date"]
        try:
            date = _parse_date(str(date_str))
        except DataLoadError as e:
            raise DataLoadError(f"第 {df.index.get_loc(_)} 行日期解析失败: {e}")

        shift_type_str = str(row["shift_type"]).strip()
        try:
            shift_type = ShiftType.from_string(shift_type_str)
        except ValueError as e:
            raise DataLoadError(f"第 {df.index.get_loc(_)} 行班次类型错误: {e}")

        nurse_id = str(row["nurse_id"]).strip() if pd.notna(row["nurse_id"]) else None
        if nurse_id and nurse_id in nurse_map:
            nurse = nurse_map[nurse_id]
        else:
            nurse = None

        shift = Shift(date=date, shift_type=shift_type, nurse=nurse)
        schedule.add_shift(shift)

    # 设置日期范围
    if schedule.shifts:
        dates = [s.date for s in schedule.shifts]
        schedule.start_date = min(dates)
        schedule.end_date = max(dates)

    return schedule


def read_schedule_csv(path: str) -> Schedule:
    """从 CSV 文件读取排班数据（直接调用接口）

    Args:
        path: CSV 文件路径

    Returns:
        Schedule 对象
    """
    return read_schedule(path)


def read_schedule_excel(path: str) -> Schedule:
    """从 Excel 文件读取排班数据（直接调用接口）

    Args:
        path: Excel 文件路径

    Returns:
        Schedule 对象
    """
    return read_schedule(path)


@dataclass
class ValidationError:
    """验证错误"""

    error_type: str  # empty_nurses, discontinuous_dates, etc.
    location: str  # 错误位置
    message: str  # 错误描述


def validate_schedule(schedule: Schedule) -> list[ValidationError]:
    """验证排班数据的完整性

    Args:
        schedule: 排班表对象

    Returns:
        验证错误列表，空列表表示验证通过
    """
    errors = []

    # 1. 检查护士列表非空
    if not schedule.nurses:
        errors.append(
            ValidationError(
                error_type="empty_nurses", location="schedule", message="护士列表为空"
            )
        )
        return errors  # 后面的检查依赖护士列表

    # 2. 检查日期范围连续（如果有多于一天的排班），并提供假期建议
    if len(schedule.shifts) > 1:
        dates = sorted(set(s.date for s in schedule.shifts))
        gaps = []
        for i in range(1, len(dates)):
            prev = datetime.strptime(dates[i - 1], "%Y-%m-%d")
            curr = datetime.strptime(dates[i], "%Y-%m-%d")
            if (curr - prev).days > 1:
                gap_days = (curr - prev).days - 1
                gaps.append(f"{dates[i - 1]} 到 {dates[i]} 跳过了 {gap_days} 天")
                errors.append(
                    ValidationError(
                        error_type="discontinuous_dates",
                        location=f"between {dates[i - 1]} and {dates[i]}",
                        message=f"日期不连续: {dates[i - 1]} 到 {dates[i]} 跳过了 {gap_days} 天（可能是假期，请确认是否为故意断层）",
                    )
                )

    # 3. 检查每个班次有且仅有一个值班护士
    shift_key_map = {}  # (date, shift_type) -> nurse
    for shift in schedule.shifts:
        key = (shift.date, shift.shift_type)
        if key in shift_key_map:
            prev_nurse = shift_key_map[key]
            curr_nurse = shift.nurse.name if shift.nurse else "未知"
            errors.append(
                ValidationError(
                    error_type="duplicate_shift",
                    location=f"{shift.date} {shift.shift_type.value}",
                    message=f"同一班次有多个护士: 已有 {prev_nurse}，新增 {curr_nurse}",
                )
            )
        else:
            shift_key_map[key] = shift.nurse.name if shift.nurse else "未知"

    # 4. 检查护士不重复安排同一班次
    nurse_shift_map = {}  # (nurse_id, date, shift_type) -> shift
    for shift in schedule.shifts:
        if shift.nurse is None:
            continue
        key = (shift.nurse.nurse_id, shift.date, shift.shift_type)
        if key in nurse_shift_map:
            errors.append(
                ValidationError(
                    error_type="nurse_duplicate_shift",
                    location=f"{shift.nurse.name} @ {shift.date}",
                    message=f"护士 {shift.nurse.name} 被重复安排到同一班次类型",
                )
            )
        else:
            nurse_shift_map[key] = shift

    return errors
