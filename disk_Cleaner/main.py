"""
可视化深度磁盘清理工具
程序入口
"""
import sys
import os

# 确保工作目录正确
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui import DiskCleanerApp


def main():
    """主函数"""
    app = DiskCleanerApp()
    app.mainloop()


if __name__ == "__main__":
    main()