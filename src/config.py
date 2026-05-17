"""配置系统模块

支持通过 YAML/JSON 配置文件定制公平度约束参数。
"""

import json
from pathlib import Path

import yaml


class ConfigLoadError(Exception):
    """配置加载错误"""

    pass


class FairnessConfig:
    """公平度配置"""

    def __init__(
        self,
        max_consecutive_shifts: int = 5,
        night_shift_balance_threshold: float = 3.0,
        weekend_balance_threshold: float = 2.0,
        shift_variance_threshold: float = 3.0,
    ):
        self.max_consecutive_shifts = max_consecutive_shifts
        self.night_shift_balance_threshold = night_shift_balance_threshold
        self.weekend_balance_threshold = weekend_balance_threshold
        self.shift_variance_threshold = shift_variance_threshold

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "max_consecutive_shifts": self.max_consecutive_shifts,
            "night_shift_balance_threshold": self.night_shift_balance_threshold,
            "weekend_balance_threshold": self.weekend_balance_threshold,
            "shift_variance_threshold": self.shift_variance_threshold,
        }

    def __repr__(self):
        return (
            f"FairnessConfig(max_consecutive_shifts={self.max_consecutive_shifts}, "
            f"night_shift_balance_threshold={self.night_shift_balance_threshold}, "
            f"weekend_balance_threshold={self.weekend_balance_threshold}, "
            f"shift_variance_threshold={self.shift_variance_threshold})"
        )


def load_config_from_yaml(path: str) -> FairnessConfig:
    """从 YAML 文件加载配置

    Args:
        path: YAML 文件路径

    Returns:
        FairnessConfig 对象

    Raises:
        ConfigLoadError: 配置加载失败
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if data is None:
            raise ConfigLoadError(f"配置文件为空: {path}")

        # 检查是否有预设科室配置
        if "surgery" in data:
            data = data["surgery"]
        elif "ward" in data:
            data = data["ward"]
        elif "outpatient" in data:
            data = data["outpatient"]

        return FairnessConfig(
            max_consecutive_shifts=data.get("max_consecutive_shifts", 5),
            night_shift_balance_threshold=data.get(
                "night_shift_balance_threshold", 3.0
            ),
            weekend_balance_threshold=data.get("weekend_balance_threshold", 2.0),
            shift_variance_threshold=data.get("shift_variance_threshold", 3.0),
        )
    except FileNotFoundError:
        raise ConfigLoadError(f"配置文件不存在: {path}")
    except yaml.YAMLError as e:
        raise ConfigLoadError(f"YAML 解析失败: {e}")
    except Exception as e:
        raise ConfigLoadError(f"配置加载失败: {e}")


def load_config_from_json(path: str) -> FairnessConfig:
    """从 JSON 文件加载配置

    Args:
        path: JSON 文件路径

    Returns:
        FairnessConfig 对象

    Raises:
        ConfigLoadError: 配置加载失败
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return FairnessConfig(
            max_consecutive_shifts=data.get("max_consecutive_shifts", 5),
            night_shift_balance_threshold=data.get(
                "night_shift_balance_threshold", 3.0
            ),
            weekend_balance_threshold=data.get("weekend_balance_threshold", 2.0),
            shift_variance_threshold=data.get("shift_variance_threshold", 3.0),
        )
    except FileNotFoundError:
        raise ConfigLoadError(f"配置文件不存在: {path}")
    except json.JSONDecodeError as e:
        raise ConfigLoadError(f"JSON 解析失败: {e}")
    except Exception as e:
        raise ConfigLoadError(f"配置加载失败: {e}")


def load_config(path: str) -> FairnessConfig:
    """自动检测文件格式并加载配置

    Args:
        path: 配置文件路径

    Returns:
        FairnessConfig 对象

    Raises:
        ConfigLoadError: 不支持的文件格式或加载失败
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix in [".yaml", ".yml"]:
        return load_config_from_yaml(path)
    elif suffix == ".json":
        return load_config_from_json(path)
    else:
        raise ConfigLoadError(
            f"不支持的配置文件格式: {suffix}，仅支持 .yaml/.yml 和 .json"
        )


def get_default_config() -> FairnessConfig:
    """获取默认配置

    Returns:
        FairnessConfig 对象
    """
    return FairnessConfig()


def merge_configs(default: FairnessConfig, user: FairnessConfig) -> FairnessConfig:
    """合并用户配置与默认配置

    用户配置中未设置的项使用默认值。

    Args:
        default: 默认配置
        user: 用户配置

    Returns:
        合并后的配置
    """
    return FairnessConfig(
        max_consecutive_shifts=user.max_consecutive_shifts,
        night_shift_balance_threshold=user.night_shift_balance_threshold,
        weekend_balance_threshold=user.weekend_balance_threshold,
        shift_variance_threshold=user.shift_variance_threshold,
    )
