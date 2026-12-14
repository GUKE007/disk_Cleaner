"""
文件操作工具函数
"""
import os
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Generator, Tuple, List, Optional

from .constants import PROTECTED_PATHS, PROTECTED_FILE_PATTERNS


def human_readable_size(size_bytes: int) -> str:
    """
    将字节数转换为人类可读的大小字符串

    Args:
        size_bytes: 字节数

    Returns:
        格式化的大小字符串，如 "1.5 GB"
    """
    if size_bytes == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.2f} {units[i]}"


def is_protected_path(file_path: str) -> bool:
    """
    检查路径是否在保护白名单内

    Args:
        file_path: 待检查的文件路径

    Returns:
        True 表示受保护，不应删除
    """
    file_path = os.path.abspath(file_path).lower()
    file_name = os.path.basename(file_path).lower()

    # 检查文件名模式
    for pattern in PROTECTED_FILE_PATTERNS:
        if pattern.lower() in file_name:
            return True

    # 检查路径前缀
    for protected in PROTECTED_PATHS:
        protected_lower = protected.lower()
        if file_path.startswith(protected_lower) and file_path != protected_lower:
            return True
        if file_path == protected_lower:
            return True

    return False


def get_file_hash(file_path: str, algorithm: str = "md5", chunk_size: int = 8192) -> Optional[str]:
    """
    计算文件哈希值

    Args:
        file_path: 文件路径
        algorithm: 哈希算法，md5 或 sha1
        chunk_size: 分块读取大小

    Returns:
        哈希字符串，失败返回 None
    """
    try:
        hasher = hashlib.new(algorithm)
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    except (OSError, PermissionError):
        return None


def is_file_older_than(file_path: str, days: int) -> bool:
    """
    检查文件是否超过指定天数未访问

    Args:
        file_path: 文件路径
        days: 天数阈值

    Returns:
        True 表示文件超过指定天数
    """
    try:
        stat = os.stat(file_path)
        last_access = datetime.fromtimestamp(stat.st_atime)
        cutoff = datetime.now() - timedelta(days=days)
        return last_access < cutoff
    except (OSError, PermissionError):
        return False


def scan_directory_generator(root_path: str) -> Generator[Tuple[str, int], None, None]:
    """
    使用 os.scandir 递归扫描目录，生成器模式节省内存

    Args:
        root_path: 根目录路径

    Yields:
        (文件绝对路径, 文件大小字节数)
    """
    try:
        with os.scandir(root_path) as entries:
            for entry in entries:
                try:
                    if entry.is_file(follow_symlinks=False):
                        yield entry.path, entry.stat(follow_symlinks=False).st_size
                    elif entry.is_dir(follow_symlinks=False):
                        yield from scan_directory_generator(entry.path)
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        return


def get_subdirectories(root_path: str) -> List[Tuple[str, int]]:
    """
    获取一级子目录及其总大小

    Args:
        root_path: 根目录

    Returns:
        [(目录名, 大小字节数), ...]
    """
    result = []
    try:
        with os.scandir(root_path) as entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        dir_size = calculate_dir_size(entry.path)
                        result.append((entry.name, dir_size))
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        pass
    return result


def calculate_dir_size(dir_path: str) -> int:
    """
    计算目录总大小

    Args:
        dir_path: 目录路径

    Returns:
        总字节数
    """
    total = 0
    try:
        with os.scandir(dir_path) as entries:
            for entry in entries:
                try:
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                    elif entry.is_dir(follow_symlinks=False):
                        total += calculate_dir_size(entry.path)
                except (PermissionError, OSError):
                    continue
    except (PermissionError, OSError):
        pass
    return total
