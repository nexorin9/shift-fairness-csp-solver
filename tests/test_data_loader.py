"""数据加载模块测试"""

import os
import tempfile
from pathlib import Path

import pytest

from src.data_loader import (
    DataLoadError,
    read_schedule_file,
    read_schedule,
    read_schedule_csv,
    validate_schedule,
    ValidationError,
)
from src.models import Schedule, Nurse, Shift, ShiftType


class TestReadScheduleCSV:
    """测试 CSV 文件读取"""

    def test_read_valid_csv(self):
        """测试正确 CSV 文件读取"""
        # 创建临时 CSV 文件
        csv_content = """date,nurse_id,nurse_name,shift_type
2024-01-01,N001,张三,early
2024-01-01,N002,李四,mid
2024-01-02,N001,张三,mid
2024-01-02,N002,李四,night"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            schedule = read_schedule_csv(temp_path)
            assert len(schedule.nurses) == 2
            assert len(schedule.shifts) == 4
            nurse_ids = [n.nurse_id for n in schedule.nurses]
            assert "N001" in nurse_ids
            assert "N002" in nurse_ids
        finally:
            os.unlink(temp_path)

    def test_csv_file_not_found(self):
        """测试文件不存在异常"""
        with pytest.raises(DataLoadError, match="CSV 文件读取失败"):
            read_schedule_csv("nonexistent_file.csv")

    def test_csv_missing_columns(self):
        """测试缺少列的数据格式错误"""
        csv_content = """date,nurse_id,nurse_name
2024-01-01,N001,张三"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError, match="缺少必要的列"):
                read_schedule_csv(temp_path)
        finally:
            os.unlink(temp_path)

    def test_csv_invalid_date_format(self):
        """测试无效日期格式"""
        csv_content = """date,nurse_id,nurse_name,shift_type
invalid-date,N001,张三,early"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError, match="无法解析日期"):
                read_schedule_csv(temp_path)
        finally:
            os.unlink(temp_path)

    def test_csv_invalid_shift_type(self):
        """测试无效班次类型"""
        csv_content = """date,nurse_id,nurse_name,shift_type
2024-01-01,N001,张三,invalid_shift"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError, match="班次类型错误"):
                read_schedule_csv(temp_path)
        finally:
            os.unlink(temp_path)


class TestReadScheduleFile:
    """测试自动文件格式检测"""

    def test_auto_detect_csv(self):
        """测试自动识别 CSV 格式"""
        csv_content = """date,nurse_id,nurse_name,shift_type
2024-01-01,N001,张三,early"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            df = read_schedule_file(temp_path)
            assert len(df) == 1
            assert "date" in df.columns
        finally:
            os.unlink(temp_path)

    def test_unsupported_file_format(self):
        """测试不支持的文件格式"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("dummy content")
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError, match="不支持的文件格式"):
                read_schedule_file(temp_path)
        finally:
            os.unlink(temp_path)


class TestValidateSchedule:
    """测试排班数据验证"""

    def test_validate_empty_nurses(self):
        """测试空护士列表"""
        schedule = Schedule()
        errors = validate_schedule(schedule)
        assert len(errors) == 1
        assert errors[0].error_type == "empty_nurses"

    def test_validate_discontinuous_dates(self):
        """测试日期不连续"""
        schedule = Schedule()
        nurse = Nurse(nurse_id="N001", name="张三")
        schedule.add_nurse(nurse)

        # 添加不连续的日期
        shift1 = Shift(date="2024-01-01", shift_type=ShiftType.EARLY, nurse=nurse)
        shift2 = Shift(
            date="2024-01-03", shift_type=ShiftType.EARLY, nurse=nurse
        )  # 跳过 01-02
        schedule.add_shift(shift1)
        schedule.add_shift(shift2)

        errors = validate_schedule(schedule)
        assert any(e.error_type == "discontinuous_dates" for e in errors)

    def test_validate_duplicate_shift(self):
        """测试同一班次多个护士"""
        schedule = Schedule()
        nurse1 = Nurse(nurse_id="N001", name="张三")
        nurse2 = Nurse(nurse_id="N002", name="李四")
        schedule.add_nurse(nurse1)
        schedule.add_nurse(nurse2)

        # 两个护士同一班次
        shift1 = Shift(date="2024-01-01", shift_type=ShiftType.EARLY, nurse=nurse1)
        shift2 = Shift(date="2024-01-01", shift_type=ShiftType.EARLY, nurse=nurse2)
        schedule.add_shift(shift1)
        schedule.add_shift(shift2)

        errors = validate_schedule(schedule)
        assert any(e.error_type == "duplicate_shift" for e in errors)

    def test_validate_nurse_duplicate_shift(self):
        """测试护士重复安排同一班次"""
        schedule = Schedule()
        nurse = Nurse(nurse_id="N001", name="张三")
        schedule.add_nurse(nurse)

        # 同一护士同一日期被安排两次
        shift1 = Shift(date="2024-01-01", shift_type=ShiftType.EARLY, nurse=nurse)
        shift2 = Shift(
            date="2024-01-01", shift_type=ShiftType.MID, nurse=nurse
        )  # 不同班次，应该没问题
        schedule.add_shift(shift1)
        schedule.add_shift(shift2)

        errors = validate_schedule(schedule)
        # 同一护士不同班次不算冲突
        assert not any(e.error_type == "nurse_duplicate_shift" for e in errors)

    def test_validate_valid_schedule(self):
        """测试有效排班数据"""
        schedule = Schedule()
        nurse = Nurse(nurse_id="N001", name="张三")
        schedule.add_nurse(nurse)

        shift1 = Shift(date="2024-01-01", shift_type=ShiftType.EARLY, nurse=nurse)
        shift2 = Shift(date="2024-01-01", shift_type=ShiftType.MID, nurse=nurse)
        schedule.add_shift(shift1)
        schedule.add_shift(shift2)

        errors = validate_schedule(schedule)
        assert len(errors) == 0


class TestEmptyShiftHandling:
    """测试空班次处理"""

    def test_empty_shift_type(self):
        """测试空班次类型"""
        csv_content = """date,nurse_id,nurse_name,shift_type
2024-01-01,N001,张三,"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError, match="班次类型错误"):
                read_schedule_csv(temp_path)
        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
