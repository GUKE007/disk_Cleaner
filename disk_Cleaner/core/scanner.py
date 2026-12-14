"""
文件扫描引擎
支持多类别并行扫描，生成器模式，可中止
"""
import os
import threading
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple, Optional, Generator
from collections import defaultdict

from utils import (
    is_protected_path,
    scan_directory_generator,
    get_file_hash,
    is_file_older_than,
    LARGE_FILE_THRESHOLD,
    OLD_FILE_DAYS,
    human_readable_size,
)


class ScanEngine:
    """
    深度扫描引擎
    支持多类别扫描，后台线程运行，可中止
    """

    def __init__(self):
        self._stop_event = threading.Event()
        self._is_scanning = False
        self._current_path = ""
        self._progress = 0.0
        self._results: Dict[str, List[Dict]] = defaultdict(list)
        self._total_scanned = 0
        self._total_size = 0

    @property
    def is_scanning(self) -> bool:
        return self._is_scanning

    @property
    def current_path(self) -> str:
        return self._current_path

    @property
    def progress(self) -> float:
        return self._progress

    @property
    def results(self) -> Dict[str, List[Dict]]:
        return dict(self._results)

    @property
    def total_scanned(self) -> int:
        return self._total_scanned

    @property
    def total_size(self) -> int:
        return self._total_size

    def stop(self):
        """中止扫描"""
        self._stop_event.set()

    def reset(self):
        """重置扫描状态"""
        self._stop_event.clear()
        self._is_scanning = False
        self._current_path = ""
        self._progress = 0.0
        self._results.clear()
        self._total_scanned = 0
        self._total_size = 0

    def scan_drive(self, drive_letter: str, categories: List[str]) -> Dict[str, List[Dict]]:
        """
        扫描指定盘符的指定类别

        Args:
            drive_letter: 盘符，如 "C:\\"
            categories: 要扫描的类别列表

        Returns:
            扫描结果字典 {类别: [文件信息列表]}
        """
        self.reset()
        self._is_scanning = True

        try:
            # 构建扫描任务
            scan_tasks = self._build_scan_tasks(drive_letter, categories)

            total_tasks = len(scan_tasks)
            completed_tasks = 0

            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {}
                for category, paths in scan_tasks.items():
                    future = executor.submit(self._scan_category_task, category, paths)
                    futures[future] = category

                for future in as_completed(futures):
                    if self._stop_event.is_set():
                        break

                    category = futures[future]
                    try:
                        files = future.result()
                        self._results[category] = files
                        for f in files:
                            self._total_size += f["size"]
                    except Exception:
                        pass

                    completed_tasks += 1
                    self._progress = (completed_tasks / total_tasks) * 100

            # 处理重复文件（需要单独计算哈希）
            if "duplicate_files" in categories and not self._stop_event.is_set():
                self._scan_duplicate_files(drive_letter)

        finally:
            self._is_scanning = False

        return dict(self._results)

    def _build_scan_tasks(self, drive_letter: str, categories: List[str]) -> Dict[str, List[str]]:
        """
        构建各类别的扫描路径
        """
        tasks: Dict[str, List[str]] = {}
        user_profile = os.path.expanduser("~")
        local_appdata = os.environ.get("LOCALAPPDATA", os.path.join(user_profile, "AppData", "Local"))
        appdata = os.environ.get("APPDATA", os.path.join(user_profile, "AppData", "Roaming"))
        windir = os.environ.get("WINDIR", r"C:\Windows")

        if "temp_files" in categories:
            tasks["temp_files"] = [
                os.path.join(windir, "Temp"),
                os.path.join(local_appdata, "Temp"),
            ]

        if "user_cache" in categories:
            cache_dirs = []
            if os.path.exists(local_appdata):
                try:
                    with os.scandir(local_appdata) as entries:
                        for entry in entries:
                            if entry.is_dir() and "cache" in entry.name.lower():
                                cache_dirs.append(entry.path)
                except PermissionError:
                    pass
            tasks["user_cache"] = cache_dirs

        if "browser_cache" in categories:
            tasks["browser_cache"] = [
                os.path.join(local_appdata, "Google", "Chrome", "User Data", "Default", "Cache"),
                os.path.join(local_appdata, "Google", "Chrome", "User Data", "Default", "Code Cache"),
                os.path.join(local_appdata, "Microsoft", "Edge", "User Data", "Default", "Cache"),
                os.path.join(local_appdata, "Mozilla", "Firefox", "Profiles"),
            ]

        if "recycle_bin" in categories:
            tasks["recycle_bin"] = [os.path.join(drive_letter, "$Recycle.Bin")]

        if "windows_update" in categories:
            tasks["windows_update"] = [
                os.path.join(windir, "SoftwareDistribution", "Download"),
                os.path.join(windir, "WinSxS", "Temp"),
            ]

        if "crash_dumps" in categories:
            tasks["crash_dumps"] = [
                os.path.join(windir, "Minidump"),
                os.path.join(local_appdata, "CrashDumps"),
            ]

        if "thumbnails" in categories:
            tasks["thumbnails"] = [
                os.path.join(local_appdata, "Microsoft", "Windows", "Explorer"),
            ]

        if "large_files" in categories:
            tasks["large_files"] = [drive_letter]

        if "old_files" in categories:
            tasks["old_files"] = [
                os.path.join(local_appdata, "Temp"),
                os.path.join(windir, "Temp"),
            ]

        # 过滤不存在的路径
        filtered_tasks = {}
        for cat, paths in tasks.items():
            existing = [p for p in paths if os.path.exists(p)]
            if existing:
                filtered_tasks[cat] = existing

        return filtered_tasks

    def _scan_category_task(self, category: str, paths: List[str]) -> List[Dict]:
        """
        单个类别的扫描任务（在线程中运行）
        """
        files = []

        for root_path in paths:
            if self._stop_event.is_set():
                break

            for file_path, file_size in scan_directory_generator(root_path):
                if self._stop_event.is_set():
                    break

                self._current_path = file_path
                self._total_scanned += 1

                # 跳过受保护路径
                if is_protected_path(file_path):
                    continue

                # 大文件过滤
                if category == "large_files":
                    if file_size < LARGE_FILE_THRESHOLD:
                        continue

                # 旧文件过滤
                if category == "old_files":
                    if not is_file_older_than(file_path, OLD_FILE_DAYS):
                        continue

                # 缩略图缓存过滤
                if category == "thumbnails":
                    if not file_path.endswith(".db"):
                        continue

                # 崩溃转储过滤
                if category == "crash_dumps":
                    if not file_path.lower().endswith(".dmp"):
                        continue

                files.append({
                    "path": file_path,
                    "size": file_size,
                    "name": os.path.basename(file_path),
                })

        # 按大小降序排序
        files.sort(key=lambda x: x["size"], reverse=True)
        return files

    def _scan_duplicate_files(self, drive_letter: str):
        """
        扫描重复文件（按大小分组后计算MD5）
        """
        self._current_path = "正在分析重复文件..."

        # 先按大小分组
        size_groups: Dict[int, List[str]] = defaultdict(list)

        user_dir = os.path.expanduser("~")
        scan_roots = [
            os.path.join(user_dir, "Downloads"),
            os.path.join(user_dir, "Desktop"),
            os.path.join(user_dir, "Documents"),
        ]

        for root in scan_roots:
            if not os.path.exists(root):
                continue
            if self._stop_event.is_set():
                break

            for file_path, file_size in scan_directory_generator(root):
                if self._stop_event.is_set():
                    break

                self._current_path = f"扫描中: {file_path}"
                self._total_scanned += 1

                if is_protected_path(file_path):
                    continue

                # 只检查大于 1MB 的文件
                if file_size > 1024 * 1024:
                    size_groups[file_size].append(file_path)

        # 只保留有多个文件的分组
        duplicate_candidates = {size: paths for size, paths in size_groups.items() if len(paths) > 1}

        # 计算哈希
        hash_groups: Dict[str, List[Dict]] = defaultdict(list)
        total_candidates = sum(len(paths) for paths in duplicate_candidates.values())
        processed = 0

        for size, paths in duplicate_candidates.items():
            if self._stop_event.is_set():
                break

            for file_path in paths:
                if self._stop_event.is_set():
                    break

                self._current_path = f"校验中: {file_path}"
                file_hash = get_file_hash(file_path, "md5")

                if file_hash:
                    hash_groups[file_hash].append({
                        "path": file_path,
                        "size": size,
                        "name": os.path.basename(file_path),
                    })

                processed += 1

        # 只保留有重复的
        duplicates = []
        for file_hash, files in hash_groups.items():
            if len(files) > 1:
                # 保留第一个作为原始，其余标记为重复
                for i, f in enumerate(files):
                    f["hash"] = file_hash
                    f["is_original"] = (i == 0)
                    duplicates.append(f)

        self._results["duplicate_files"] = duplicates
        for f in duplicates:
            if not f.get("is_original", False):
                self._total_size += f["size"]
