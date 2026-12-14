"""
常量定义与系统保护白名单
"""
from pathlib import Path
import os

# 主题配色
COLOR_PRIMARY = "#2B2D42"
COLOR_ACCENT = "#4CC9F0"
COLOR_SECONDARY = "#8D99AE"
COLOR_BG = "#1A1B26"
COLOR_CARD = "#242538"
COLOR_DANGER = "#EF476F"
COLOR_SUCCESS = "#06D6A0"
COLOR_WARNING = "#FFD166"

# 窗口尺寸
MIN_WINDOW_WIDTH = 1100
MIN_WINDOW_HEIGHT = 700

# 系统保护白名单（绝对禁止删除）
PROTECTED_PATHS = [
    r"C:\Windows",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\ProgramData",
    str(Path.home() / "Documents"),
    str(Path.home() / "Desktop"),
    str(Path.home() / "Downloads"),
    str(Path.home() / "Pictures"),
    str(Path.home() / "Videos"),
    str(Path.home() / "Music"),
    str(Path.home() / "AppData" / "Roaming"),
]

# 受保护的文件名模式
PROTECTED_FILE_PATTERNS = [
    "pagefile.sys",
    "hiberfil.sys",
    "swapfile.sys",
    ".git",
    "System Volume Information",
    "$Recycle.Bin",
    "Config.Msi",
]

# 扫描类别定义
SCAN_CATEGORIES = {
    "temp_files": {
        "name": "系统临时文件",
        "description": ".tmp .log 等临时文件与系统临时目录",
        "icon": "📄",
    },
    "user_cache": {
        "name": "用户缓存目录",
        "description": "AppData/Local 下各类软件缓存",
        "icon": "📦",
    },
    "browser_cache": {
        "name": "浏览器缓存",
        "description": "Chrome / Edge / Firefox 浏览器缓存",
        "icon": "🌐",
    },
    "recycle_bin": {
        "name": "回收站",
        "description": "系统回收站中的文件",
        "icon": "🗑️",
    },
    "windows_update": {
        "name": "Windows 更新残留",
        "description": "WinSxS 与更新安装包残留",
        "icon": "🔧",
    },
    "crash_dumps": {
        "name": "崩溃转储文件",
        "description": ".dmp 系统与程序崩溃转储",
        "icon": "💥",
    },
    "thumbnails": {
        "name": "缩略图缓存",
        "description": "系统缩略图缓存数据库",
        "icon": "🖼️",
    },
    "large_files": {
        "name": "大文件 (>100MB)",
        "description": "大于 100MB 的单个文件",
        "icon": "📊",
    },
    "duplicate_files": {
        "name": "重复文件",
        "description": "内容完全相同的重复文件",
        "icon": "📋",
    },
    "old_files": {
        "name": "旧文件 (>30天)",
        "description": "超过 30 天未访问的文件",
        "icon": "📅",
    },
}

# 大文件阈值（字节）
LARGE_FILE_THRESHOLD = 100 * 1024 * 1024  # 100 MB

# 旧文件天数阈值
OLD_FILE_DAYS = 30

# 配置文件路径
CONFIG_DIR = Path.home() / ".disk_cleaner"
SCAN_HISTORY_FILE = CONFIG_DIR / "scan_history.json"
WHITELIST_FILE = CONFIG_DIR / "whitelist.json"
SETTINGS_FILE = CONFIG_DIR / "settings.json"


def ensure_config_dir():
    """确保配置目录存在"""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
