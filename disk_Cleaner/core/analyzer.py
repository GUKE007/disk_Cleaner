"""
数据分析模块
生成图表所需的数据结构
"""
from typing import Dict, List, Tuple
from utils import SCAN_CATEGORIES, human_readable_size


class DataAnalyzer:
    """数据分析器，处理扫描结果生成可视化数据"""

    def __init__(self):
        pass

    def get_category_sizes(self, scan_results: Dict[str, List[Dict]]) -> List[Tuple[str, int]]:
        """
        获取各类别占用空间大小

        Args:
            scan_results: 扫描结果

        Returns:
            [(类别名称, 大小字节数), ...]
        """
        result = []
        for cat_key, files in scan_results.items():
            total_size = sum(f["size"] for f in files)
            cat_name = SCAN_CATEGORIES.get(cat_key, {}).get("name", cat_key)
            result.append((cat_name, total_size))

        # 按大小降序
        result.sort(key=lambda x: x[1], reverse=True)
        return result

    def get_top_large_files(
        self,
        scan_results: Dict[str, List[Dict]],
        top_n: int = 20
    ) -> List[Tuple[str, int]]:
        """
        获取 Top N 最大文件

        Args:
            scan_results: 扫描结果
            top_n: 返回数量

        Returns:
            [(文件名, 大小), ...]
        """
        all_files = []
        for files in scan_results.values():
            all_files.extend(files)

        all_files.sort(key=lambda x: x["size"], reverse=True)
        top_files = all_files[:top_n]

        result = []
        for f in top_files:
            # 只显示文件名，过长截断
            name = f["name"]
            if len(name) > 40:
                name = name[:37] + "..."
            result.append((name, f["size"]))

        return result

    def get_summary(self, scan_results: Dict[str, List[Dict]]) -> Dict:
        """
        获取汇总统计

        Args:
            scan_results: 扫描结果

        Returns:
            汇总信息字典
        """
        total_files = 0
        total_size = 0
        duplicate_count = 0
        duplicate_size = 0

        for cat_key, files in scan_results.items():
            total_files += len(files)
            total_size += sum(f["size"] for f in files)

            if cat_key == "duplicate_files":
                # 只计算非原始文件
                for f in files:
                    if not f.get("is_original", True):
                        duplicate_count += 1
                        duplicate_size += f["size"]

        return {
            "total_files": total_files,
            "total_size": total_size,
            "total_size_human": human_readable_size(total_size),
            "duplicate_count": duplicate_count,
            "duplicate_size": duplicate_size,
            "duplicate_size_human": human_readable_size(duplicate_size),
            "category_count": len(scan_results),
        }
