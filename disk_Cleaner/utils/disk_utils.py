"""
磁盘信息工具
"""
import psutil
from typing import List, Dict


def get_all_drives() -> List[Dict]:
    """
    获取所有磁盘分区信息

    Returns:
        磁盘信息列表，每个字典包含 device, total, used, free, percent
    """
    drives = []
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            drives.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "fstype": partition.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
            })
        except (PermissionError, OSError):
            continue
    return drives


def get_drive_info(drive_letter: str) -> Dict:
    """
    获取单个盘符的使用信息

    Args:
        drive_letter: 盘符，如 "C:\\"

    Returns:
        磁盘信息字典
    """
    usage = psutil.disk_usage(drive_letter)
    return {
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
        "percent": usage.percent,
    }
