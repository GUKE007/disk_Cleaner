"""
清理执行引擎
支持移入回收站与彻底删除，带错误处理与报告生成
"""
import os
import threading
from typing import List, Dict, Tuple
from send2trash import send2trash

from utils import is_protected_path, human_readable_size


class CleanEngine:
    """
    文件清理引擎
    执行删除操作，生成清理报告
    """

    def __init__(self):
        self._stop_event = threading.Event()
        self._is_cleaning = False
        self._current_file = ""
        self._progress = 0.0

    @property
    def is_cleaning(self) -> bool:
        return self._is_cleaning

    @property
    def current_file(self) -> str:
        return self._current_file

    @property
    def progress(self) -> float:
        return self._progress

    def stop(self):
        """中止清理"""
        self._stop_event.set()

    def clean_files(
        self,
        files: List[Dict],
        permanent: bool = False
    ) -> Dict:
        """
        清理指定文件列表

        Args:
            files: 文件信息列表，每个包含 path 和 size
            permanent: True=彻底删除，False=移入回收站

        Returns:
            清理报告字典
        """
        self._stop_event.clear()
        self._is_cleaning = True

        success_count = 0
        fail_count = 0
        freed_space = 0
        failed_files = []

        total_files = len(files)

        try:
            for i, file_info in enumerate(files):
                if self._stop_event.is_set():
                    break

                file_path = file_info["path"]
                file_size = file_info.get("size", 0)
                self._current_file = file_path
                self._progress = (i / total_files) * 100 if total_files > 0 else 0

                # 安全校验
                if not os.path.exists(file_path):
                    fail_count += 1
                    failed_files.append({"path": file_path, "reason": "文件不存在"})
                    continue

                if is_protected_path(file_path):
                    fail_count += 1
                    failed_files.append({"path": file_path, "reason": "受保护路径，已跳过"})
                    continue

                try:
                    if permanent:
                        os.remove(file_path)
                    else:
                        send2trash(file_path)

                    success_count += 1
                    freed_space += file_size

                except PermissionError:
                    fail_count += 1
                    failed_files.append({"path": file_path, "reason": "无权限或文件被占用"})
                except OSError as e:
                    fail_count += 1
                    failed_files.append({"path": file_path, "reason": f"系统错误: {str(e)}"})
                except Exception as e:
                    fail_count += 1
                    failed_files.append({"path": file_path, "reason": f"未知错误: {str(e)}"})

        finally:
            self._is_cleaning = False

        return {
            "success_count": success_count,
            "fail_count": fail_count,
            "freed_space": freed_space,
            "freed_space_human": human_readable_size(freed_space),
            "failed_files": failed_files,
            "mode": "彻底删除" if permanent else "移入回收站",
        }

    def generate_report_text(self, report: Dict) -> str:
        """
        生成文本格式的清理报告

        Args:
            report: 清理报告字典

        Returns:
            格式化的报告文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("磁盘清理报告")
        lines.append("=" * 60)
        lines.append(f"清理模式: {report['mode']}")
        lines.append(f"成功删除: {report['success_count']} 个文件")
        lines.append(f"失败数量: {report['fail_count']} 个文件")
        lines.append(f"释放空间: {report['freed_space_human']}")
        lines.append("")

        if report["failed_files"]:
            lines.append("-" * 60)
            lines.append("失败文件列表:")
            lines.append("-" * 60)
            for item in report["failed_files"]:
                lines.append(f"路径: {item['path']}")
                lines.append(f"原因: {item['reason']}")
                lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)

    def export_report(self, report: Dict, output_path: str):
        """
        导出报告到文件

        Args:
            report: 清理报告
            output_path: 输出文件路径
        """
        text = self.generate_report_text(report)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)
