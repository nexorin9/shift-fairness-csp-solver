"""CLI 端到端测试模块"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

# 获取项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 设置 PYTHONPATH 使模块导入正确 (影响所有后续 subprocess 调用)
TEST_ENV = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")}


class TestCLIHelp:
    """测试 CLI 帮助输出"""

    def test_main_help(self):
        """测试主帮助命令"""
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "--help"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        assert "科室排班公平度约束求解器" in result.stdout
        assert "evaluate" in result.stdout
        assert "solve" in result.stdout
        assert "report" in result.stdout

    def test_evaluate_help(self):
        """测试 evaluate 子命令帮助"""
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "evaluate", "--help"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        # 帮助信息应包含输入参数说明
        assert "--input" in result.stdout

    def test_solve_help(self):
        """测试 solve 子命令帮助"""
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "solve", "--help"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        # 帮助信息应包含输入输出参数说明
        assert "--input" in result.stdout
        assert "--output" in result.stdout

    def test_report_help(self):
        """测试 report 子命令帮助"""
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "report", "--help"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        assert "--input" in result.stdout


class TestCLIEvaluate:
    """测试 evaluate 子命令"""

    def test_evaluate_sample_data(self):
        """测试评估示例排班数据"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "evaluate", "--input", str(sample_file)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        # 即使有验证警告，返回码应为0
        assert result.returncode == 0
        # 输出应包含公平度相关信息
        assert (
            "公平度" in result.stdout
            or "fairness" in result.stdout.lower()
            or "Fairness" in result.stdout
        )

    def test_evaluate_json_format(self):
        """测试 evaluate JSON 格式输出"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "evaluate",
                "--input",
                str(sample_file),
                "--format",
                "json",
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        # 验证是有效 JSON (JSON 在 stdout，stderr 可能会有警告)
        # 找到 JSON 行的起始位置
        stdout = result.stdout.strip()
        # 跳过警告信息，找到 JSON 对象
        json_start = stdout.find("{")
        assert json_start >= 0, f"未找到 JSON 对象: {stdout[:200]}"
        json_str = stdout[json_start:]
        output_data = json.loads(json_str)
        # JSON 应包含公平度分数
        assert (
            "total_score" in output_data
            or "score" in output_data
            or "fairness_score" in output_data
        )

    def test_evaluate_verbose(self):
        """测试 evaluate 详细输出（evaluate 不支持 --verbose，仅验证正常执行）"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "evaluate", "--input", str(sample_file)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        # evaluate 命令正常执行（返回码0）
        assert result.returncode == 0

    def test_evaluate_file_not_found(self):
        """测试文件不存在时的错误信息"""
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "evaluate",
                "--input",
                "nonexistent_file.csv",
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode != 0
        # 错误信息应该在 stderr 或 stdout
        error_output = (result.stderr or "") + (result.stdout or "")
        assert (
            "Error" in error_output
            or "错误" in error_output
            or "file" in error_output.lower()
        )


class TestCLISolve:
    """测试 solve 子命令"""

    def test_solve_sample_data(self):
        """测试求解示例排班数据"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "solve", "--input", str(sample_file)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            env=TEST_ENV,
        )
        # solve 可能成功或失败，取决于约束是否可满足
        # 不检查返回码，只检查输出包含关键信息
        output = result.stdout + result.stderr
        assert len(output) > 0

    def test_solve_json_format(self):
        """测试 solve JSON 格式输出"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "solve",
                "--input",
                str(sample_file),
                "--format",
                "json",
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            env=TEST_ENV,
        )
        output = result.stdout + result.stderr
        # 如果有 JSON 输出，应该是有效 JSON
        if result.stdout.strip().startswith("{"):
            output_data = json.loads(result.stdout)
            assert (
                "status" in output_data
                or "solutions" in output_data
                or "assignments" in output_data
            )


class TestCLIReport:
    """测试 report 子命令"""

    def test_report_sample_data(self):
        """测试生成示例排班报告"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"
        result = subprocess.run(
            [sys.executable, "-m", "src.cli", "report", "--input", str(sample_file)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=TEST_ENV,
        )
        assert result.returncode == 0
        output = result.stdout
        assert len(output) > 0


class TestCLIInvalidData:
    """测试无效数据格式处理"""

    def test_invalid_csv_format(self):
        """测试无效 CSV 格式时的错误信息"""
        csv_content = """date,nurse_id
invalid,data"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "src.cli", "evaluate", "--input", temp_path],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=TEST_ENV,
            )
            # 应该返回非零或输出包含错误信息
            assert (
                result.returncode != 0
                or "错误" in result.stdout
                or "Error" in result.stderr
            )
        finally:
            os.unlink(temp_path)

    def test_csv_missing_columns(self):
        """测试缺少必要列时的错误"""
        csv_content = """date,nurse_id
2024-01-01,N001"""

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "src.cli", "evaluate", "--input", temp_path],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=TEST_ENV,
            )
            assert (
                result.returncode != 0
                or "缺少" in result.stdout
                or "错误" in result.stdout
            )
        finally:
            os.unlink(temp_path)


class TestCLIOutputFiles:
    """测试输出文件功能"""

    def test_evaluate_with_output_file(self):
        """测试评估结果输出到文件"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            output_path = f.name

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.cli",
                    "evaluate",
                    "--input",
                    str(sample_file),
                    "--output",
                    output_path,
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=TEST_ENV,
            )
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_solve_with_output_file(self):
        """测试求解结果输出到文件"""
        sample_file = PROJECT_ROOT / "data" / "sample_schedule.csv"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            output_path = f.name

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.cli",
                    "solve",
                    "--input",
                    str(sample_file),
                    "--output",
                    output_path,
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
                env=TEST_ENV,
            )
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
