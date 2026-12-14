"""
配置持久化管理
"""
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from .constants import (
    SCAN_HISTORY_FILE,
    WHITELIST_FILE,
    SETTINGS_FILE,
    ensure_config_dir,
)


class ConfigManager:
    """配置管理器，处理 JSON 持久化"""

    def __init__(self):
        ensure_config_dir()
        self._init_defaults()

    def _init_defaults(self):
        """初始化默认配置文件"""
        if not WHITELIST_FILE.exists():
            self.save_whitelist([])

        if not SCAN_HISTORY_FILE.exists():
            self.save_scan_history([])

        if not SETTINGS_FILE.exists():
            self.save_settings({
                "disclaimer_accepted": False,
                "default_delete_mode": "recycle",
                "large_file_threshold_mb": 100,
                "old_file_days": 30,
                "theme": "dark",
            })

    def save_scan_history(self, history: List[Dict]):
        """保存扫描历史"""
        with open(SCAN_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    def load_scan_history(self) -> List[Dict]:
        """加载扫描历史"""
        try:
            with open(SCAN_HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def add_scan_record(self, record: Dict):
        """添加一条扫描记录"""
        history = self.load_scan_history()
        record["timestamp"] = datetime.now().isoformat()
        history.insert(0, record)
        history = history[:20]
        self.save_scan_history(history)

    def save_whitelist(self, whitelist: List[str]):
        """保存用户白名单"""
        with open(WHITELIST_FILE, "w", encoding="utf-8") as f:
            json.dump(whitelist, f, ensure_ascii=False, indent=2)

    def load_whitelist(self) -> List[str]:
        """加载用户白名单"""
        try:
            with open(WHITELIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def add_whitelist_path(self, path: str):
        """添加白名单路径"""
        whitelist = self.load_whitelist()
        if path not in whitelist:
            whitelist.append(path)
            self.save_whitelist(whitelist)

    def remove_whitelist_path(self, path: str):
        """移除白名单路径"""
        whitelist = self.load_whitelist()
        if path in whitelist:
            whitelist.remove(path)
            self.save_whitelist(whitelist)

    def save_settings(self, settings: Dict[str, Any]):
        """保存设置"""
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

    def load_settings(self) -> Dict[str, Any]:
        """加载设置"""
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    def update_setting(self, key: str, value: Any):
        """更新单个设置项"""
        settings = self.load_settings()
        settings[key] = value
        self.save_settings(settings)


# 全局单例
config_manager = ConfigManager()
