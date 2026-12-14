"""
主应用窗口
左侧导航栏 + 右侧页面切换
"""
import customtkinter as ctk
from tkinter import messagebox

from utils import (
    COLOR_PRIMARY,
    COLOR_BG,
    COLOR_ACCENT,
    COLOR_CARD,
    MIN_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    config_manager,
)

from .overview_page import OverviewPage
from .scan_page import ScanPage
from .analysis_page import AnalysisPage
from .clean_page import CleanPage
from .settings_page import SettingsPage


class DiskCleanerApp(ctk.CTk):
    """主应用窗口"""

    def __init__(self):
        super().__init__()

        # 窗口设置
        self.title("可视化深度磁盘清理工具")
        self.geometry(f"{MIN_WINDOW_WIDTH}x{MIN_WINDOW_HEIGHT}")
        self.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        # 设置主题
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self._scan_results = {}
        self._disclaimer_accepted = config_manager.load_settings().get(
            "disclaimer_accepted", False
        )

        self._build_ui()

        # 首次启动显示免责声明
        if not self._disclaimer_accepted:
            self.after(100, self._show_disclaimer)

    def _build_ui(self):
        """构建主界面"""
        # 主容器
        main_container = ctk.CTkFrame(self, fg_color=COLOR_BG)
        main_container.pack(fill="both", expand=True)

        # 左侧导航栏
        self.nav_frame = ctk.CTkFrame(
            main_container,
            fg_color=COLOR_PRIMARY,
            width=220,
            corner_radius=0,
        )
        self.nav_frame.pack(side="left", fill="y")
        self.nav_frame.pack_propagate(False)

        # Logo / 标题
        logo_label = ctk.CTkLabel(
            self.nav_frame,
            text="🧹 磁盘清理",
            font=ctk.CTkFont(size=21, weight="bold"),
            text_color="white",
        )
        logo_label.pack(pady=(30, 25))

        # 导航按钮
        self.nav_buttons = {}
        nav_items = [
            ("overview", "📊 磁盘总览"),
            ("scan", "🔍 深度扫描"),
            ("analysis", "📈 可视化分析"),
            ("clean", "🗑️ 清理执行"),
            ("settings", "⚙️ 设置"),
        ]

        for page_id, text in nav_items:
            btn = ctk.CTkButton(
                self.nav_frame,
                text=text,
                command=lambda pid=page_id: self._switch_page(pid),
                fg_color="transparent",
                text_color="#A0A3BD",
                hover_color="#3A3C55",
                anchor="w",
                height=48,
                corner_radius=10,
                font=ctk.CTkFont(size=15),
            )
            btn.pack(fill="x", padx=18, pady=4, ipadx=12)
            self.nav_buttons[page_id] = btn

        # 右侧内容区
        self.content_frame = ctk.CTkFrame(main_container, fg_color=COLOR_BG)
        self.content_frame.pack(side="right", fill="both", expand=True)

        # 初始化各页面
        self.pages = {}
        self.pages["overview"] = OverviewPage(self.content_frame)
        self.pages["scan"] = ScanPage(self.content_frame, on_scan_complete=self._on_scan_complete)
        self.pages["analysis"] = AnalysisPage(self.content_frame)
        self.pages["clean"] = CleanPage(self.content_frame)
        self.pages["settings"] = SettingsPage(self.content_frame)

        # 默认显示总览页
        self._current_page = None
        self._switch_page("overview")

    def _switch_page(self, page_id: str):
        """切换页面"""
        # 隐藏所有页面
        for page in self.pages.values():
            page.pack_forget()

        # 显示目标页面
        self.pages[page_id].pack(fill="both", expand=True)
        self._current_page = page_id

        # 更新导航按钮状态
        for pid, btn in self.nav_buttons.items():
            if pid == page_id:
                btn.configure(fg_color=COLOR_ACCENT, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="#A0A3BD")

        # 切换到分析/清理页时同步数据
        if page_id == "analysis" and self._scan_results:
            self.pages["analysis"].update_data(self._scan_results)
        elif page_id == "clean" and self._scan_results:
            # 检查免责声明
            if not self._disclaimer_accepted:
                self._show_disclaimer()
                return
            self.pages["clean"].update_data(self._scan_results)

    def _on_scan_complete(self, results: dict):
        """扫描完成回调"""
        self._scan_results = results

    def _show_disclaimer(self):
        """显示免责声明对话框"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("免责声明")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        # 居中
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 500) // 2
        y = self.winfo_y() + (self.winfo_height() - 400) // 2
        dialog.geometry(f"+{x}+{y}")

        ctk.CTkLabel(
            dialog,
            text="免责声明",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white",
        ).pack(pady=(25, 15))

        text_container = ctk.CTkFrame(dialog, fg_color=COLOR_CARD, corner_radius=8)
        text_container.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        disclaimer_text = (
            "使用本工具前，请仔细阅读以下条款：\n\n"
            "1. 本工具旨在帮助用户清理系统垃圾文件、释放磁盘空间。\n\n"
            "2. 虽内置多重保护机制，但仍可能存在误判。重要文件请提前备份。\n\n"
            "3. 默认清理模式为「移入回收站」，文件可恢复；彻底删除模式不可恢复。\n\n"
            "4. 程序不会上传任何数据，所有操作均在本地执行。\n\n"
            "5. 使用本工具造成的任何数据丢失，开发者不承担责任。\n\n"
            "点击「我已了解并同意」即可使用全部功能。"
        )

        textbox = ctk.CTkTextbox(
            text_container,
            fg_color="transparent",
            text_color="#A0A3BD",
            font=ctk.CTkFont(size=12),
            wrap="word",
        )
        textbox.pack(fill="both", expand=True, padx=15, pady=15)
        textbox.insert("end", disclaimer_text)
        textbox.configure(state="disabled")

        accept_var = ctk.BooleanVar(value=False)

        checkbox = ctk.CTkCheckBox(
            dialog,
            text="我已了解风险并同意上述条款",
            variable=accept_var,
            text_color="white",
            fg_color=COLOR_ACCENT,
            hover_color="#3AB8D9",
        )
        checkbox.pack(pady=(0, 20))

        def on_confirm():
            if accept_var.get():
                self._disclaimer_accepted = True
                config_manager.update_setting("disclaimer_accepted", True)
                dialog.destroy()
            else:
                messagebox.showinfo("提示", "请先勾选同意条款")

        confirm_btn = ctk.CTkButton(
            dialog,
            text="我已了解并同意",
            command=on_confirm,
            fg_color=COLOR_ACCENT,
            text_color="white",
            hover_color="#3AB8D9",
            height=40,
            width=200,
            corner_radius=8,
            font=ctk.CTkFont(weight="bold"),
        )
        confirm_btn.pack(pady=(0, 25))
