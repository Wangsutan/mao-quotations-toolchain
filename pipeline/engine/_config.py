"""
配置管理模块

配置加载优先级：
1. ``quote_config.json`` — 用户自定义的运行时配置（.gitignore 排除，可安全修改）
2. ``config_default.json`` — 默认配置（跟踪在 git 中）
"""

import json
from pathlib import Path

CONFIG_DIR = Path(__file__).parent
DEFAULT_FILE = CONFIG_DIR / "config_default.json"
RUNTIME_FILE = CONFIG_DIR.parent / "quote_config.json"  # pipeline/quote_config.json


def _load_default() -> dict:
    """读取内置默认配置。"""
    with open(DEFAULT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_config() -> dict:
    """
    加载配置。

    优先读取 ``quote_config.json``（运行时），
    不存在时读取 ``config_default.json``（默认）并写一份到 ``quote_config.json``。
    """
    if RUNTIME_FILE.exists():
        try:
            with open(RUNTIME_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ 加载 quote_config.json 失败: {e}，回退到默认配置")

    config = _load_default()
    try:
        with open(RUNTIME_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        print(f"✅ 已创建运行时配置文件: {RUNTIME_FILE}")
    except OSError as e:
        print(f"⚠️  无法写入 {RUNTIME_FILE}: {e}")
    return config


def _get_section(config: dict, key: str) -> list:
    """安全获取配置中的某个 section，回退到默认值。"""
    default = _load_default()
    return config.get(key, default.get(key, []))


def get_standalone_patterns(config: dict) -> list:
    """获取独立语录模式列表。"""
    return _get_section(config, "standalone_patterns")


def get_special_title_patterns(config: dict) -> list:
    """获取特殊标题模式列表。"""
    return _get_section(config, "special_title_patterns")


def get_merge_patterns(config: dict) -> list:
    """获取合并模式列表。"""
    return _get_section(config, "merge_patterns")


def get_split_patterns(config: dict) -> list:
    """获取拆分模式列表。"""
    return _get_section(config, "split_by_line_patterns")


def get_exclude_patterns(config: dict) -> list:
    """获取排除规则列表。"""
    return _get_section(config, "exclude_patterns")
