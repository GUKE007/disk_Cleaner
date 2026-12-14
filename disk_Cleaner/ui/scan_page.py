"""
深度扫描页面
支持多类别选择、实时进度、可中止、树形结果展示
"""
import customtkinter as ctk
import threading
import queue
from tkinter import ttk

from utils import (
    SCAN_CATEGORIES,
    COLOR_BG,
    COLOR_CARD,
    COLOR_ACCENT,
    COLOR_DANGER,
    COLOR_SUCCESS,
    human_readable_size,
    get_all_drives,
)
from core import ScanEngine


class ScanPage(ctk.CTkFrame):
    """深度扫描页"""

    def __init__(self, master, on_scan_complete=None, **kwargs):
        super().__init__(master, fg_color=COLOR_BG, **kwargs)
        self.default_font_family = "Microsoft YaHei"

        self.scan_engine = ScanEngine()
        self.on_scan_complete = on_scan_complete
        self._msg_queue = queue.Queue()
        self._scan_results = {}
        self._category_vars = {}
        self._tree_items = {}

        self._build_ui()
        self._poll_queue()

    def _build_ui(self):
        """构建界面"""
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=30, pady=(20, 15))

        title_label = ctk.CTkLabel(
            top_bar,
            text="🔍 深度扫描",
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color="white",
        )
        title_label.pack(side="left")

        # 盘符选择
        drive_frame = ctk.CTkFrame(top_bar, fg_color="transparent")
        drive_frame.pack(side="right")

        ctk.CTkLabel(
            drive_frame,
            text="选择盘符:",
            text_color="#A0A3BD",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        ).pack(side="left", padx=(0, 10))

        self.drive_var = ctk.StringVar()
        drives = get_all_drives()
        drive_options = [d["device"] for d in drives]

        self.drive_combo = ctk.CTkComboBox(
            drive_frame,
            values=drive_options,
            variable=self.drive_var,
            width=130,
            height=34,
            fg_color=COLOR_CARD,
            button_color=COLOR_ACCENT,
            button_hover_color="#3AB8D9",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        if drive_options:
            self.drive_var.set(drive_options[0])
        self.drive_combo.pack(side="left")

        # 主内容区
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # 左侧类别面板
        left_panel = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12, width=300)
        left_panel.pack(side="left", fill="y", padx=(0, 20))
        left_panel.pack_propagate(False)

        ctk.CTkLabel(
            left_panel,
            text="扫描类别",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 10))

        # 全选按钮
        select_all_btn = ctk.CTkButton(
            left_panel,
            text="全选 / 取消全选",
            command=self._toggle_select_all,
            fg_color="transparent",
            text_color=COLOR_ACCENT,
            hover_color="#2A2C42",
            height=34,
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        select_all_btn.pack(fill="x", padx=20, pady=(0, 12))

        # 类别复选框
        self.categories_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent", label_text="")
        self.categories_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for cat_key, cat_info in SCAN_CATEGORIES.items():
            var = ctk.BooleanVar(value=True)
            self._category_vars[cat_key] = var

            cb = ctk.CTkCheckBox(
                self.categories_frame,
                text=f"{cat_info['icon']}  {cat_info['name']}",
                variable=var,
                text_color="white",
                fg_color=COLOR_ACCENT,
                hover_color="#3AB8D9",
                font=ctk.CTkFont(family=self.default_font_family, size=14),
                checkbox_width=20,
                checkbox_height=20,
            )
            cb.pack(anchor="w", pady=8, padx=12)

        # 扫描控制按钮
        self.scan_btn = ctk.CTkButton(
            left_panel,
            text="▶ 开始扫描",
            command=self._start_scan,
            fg_color=COLOR_ACCENT,
            text_color="white",
            hover_color="#3AB8D9",
            height=44,
            corner_radius=10,
            font=ctk.CTkFont(family=self.default_font_family, size=15, weight="bold"),
        )
        self.scan_btn.pack(fill="x", padx=20, pady=(12, 6))

        self.stop_btn = ctk.CTkButton(
            left_panel,
            text="■ 中止扫描",
            command=self._stop_scan,
            fg_color=COLOR_DANGER,
            text_color="white",
            hover_color="#D63D5F",
            height=40,
            corner_radius=10,
            font=ctk.CTkFont(family=self.default_font_family, size=14),
            state="disabled",
        )
        self.stop_btn.pack(fill="x", padx=20, pady=(0, 18))

        # 右侧结果区
        right_panel = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12)
        right_panel.pack(side="right", fill="both", expand=True)

        # 进度区
        progress_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        progress_frame.pack(fill="x", padx=22, pady=(16, 10))

        self.status_label = ctk.CTkLabel(
            progress_frame,
            text="等待开始扫描...",
            text_color="#A0A3BD",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        self.status_label.pack(anchor="w")

        self.progress_bar = ctk.CTkProgressBar(
            progress_frame,
            progress_color=COLOR_ACCENT,
            fg_color="#3A3C55",
            height=10,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(10, 0))

        self.current_path_label = ctk.CTkLabel(
            progress_frame,
            text="",
            text_color="#6C708A",
            font=ctk.CTkFont(family=self.default_font_family, size=12),
        )
        self.current_path_label.pack(anchor="w", pady=(8, 0))

        # 统计信息
        stats_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        stats_frame.pack(fill="x", padx=22, pady=(8, 12))

        self.files_count_label = ctk.CTkLabel(
            stats_frame,
            text="已扫描: 0 个文件",
            text_color="white",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        self.files_count_label.pack(side="left")

        self.size_label = ctk.CTkLabel(
            stats_frame,
            text="可清理: 0 B",
            text_color=COLOR_SUCCESS,
            font=ctk.CTkFont(family=self.default_font_family, size=13, weight="bold"),
        )
        self.size_label.pack(side="right")

        # 结果树
        tree_container = ctk.CTkFrame(right_panel, fg_color="#1A1B26", corner_radius=10)
        tree_container.pack(fill="both", expand=True, padx=22, pady=(0, 22))

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Custom.Treeview",
            background="#1A1B26",
            foreground="white",
            fieldbackground="#1A1B26",
            borderwidth=0,
            rowheight=32,
            font=("Microsoft YaHei", 12),
        )
        style.configure(
            "Custom.Treeview.Heading",
            background=COLOR_CARD,
            foreground="white",
            borderwidth=0,
            relief="flat",
            font=("Microsoft YaHei", 13, "bold"),
        )
        style.map("Custom.Treeview", background=[("selected", COLOR_ACCENT)])

        self.result_tree = ttk.Treeview(
            tree_container,
            columns=("size",),
            show="tree headings",
            style="Custom.Treeview",
        )
        self.result_tree.heading("#0", text="文件 / 类别")
        self.result_tree.heading("size", text="大小")
        self.result_tree.column("#0", width=450)
        self.result_tree.column("size", width=140, anchor="e")

        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=scrollbar.set)

        self.result_tree.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
        scrollbar.pack(side="right", fill="y", pady=12, padx=(0, 12))

    def _toggle_select_all(self):
        all_checked = all(v.get() for v in self._category_vars.values())
        for var in self._category_vars.values():
            var.set(not all_checked)

    def _start_scan(self):
        if self.scan_engine.is_scanning:
            return

        selected_categories = [k for k, v in self._category_vars.items() if v.get()]
        if not selected_categories:
            self.status_label.configure(text="请至少选择一个扫描类别")
            return

        drive = self.drive_var.get()
        if not drive:
            return

        # 清空结果树
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        self._tree_items.clear()

        self.scan_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.status_label.configure(text="正在扫描...")

        # 后台线程扫描
        threading.Thread(
            target=self._scan_worker,
            args=(drive, selected_categories),
            daemon=True,
        ).start()

    def _scan_worker(self, drive: str, categories: list):
        try:
            results = self.scan_engine.scan_drive(drive, categories)
            self._msg_queue.put(("complete", results))
        except Exception as e:
            self._msg_queue.put(("error", str(e)))

    def _stop_scan(self):
        self.scan_engine.stop()
        self.status_label.configure(text="正在中止...")

    def _poll_queue(self):
        try:
            while True:
                msg_type, msg_data = self._msg_queue.get_nowait()
                if msg_type == "complete":
                    self._on_scan_finished(msg_data)
                elif msg_type == "error":
                    self._on_scan_error(msg_data)
        except queue.Empty:
            pass

        if self.scan_engine.is_scanning:
            self.progress_bar.set(self.scan_engine.progress / 100)
            self.current_path_label.configure(text=self.scan_engine.current_path)
            self.files_count_label.configure(
                text=f"已扫描: {self.scan_engine.total_scanned:,} 个文件"
            )
            self.size_label.configure(
                text=f"可清理: {human_readable_size(self.scan_engine.total_size)}"
            )

        self.after(100, self._poll_queue)

    def _on_scan_finished(self, results: dict):
        self._scan_results = results
        self.scan_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.progress_bar.set(1)

        total_files = sum(len(files) for files in results.values())
        total_size = sum(f["size"] for files in results.values() for f in files)

        self.status_label.configure(
            text=f"扫描完成，共发现 {total_files} 个可清理文件"
        )
        self.files_count_label.configure(text=f"已扫描: {self.scan_engine.total_scanned:,} 个文件")
        self.size_label.configure(text=f"可清理: {human_readable_size(total_size)}")
        self.current_path_label.configure(text="")

        self._populate_tree(results)

        if self.on_scan_complete:
            self.on_scan_complete(results)

    def _on_scan_error(self, error_msg: str):
        self.scan_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status_label.configure(text=f"扫描出错: {error_msg}")

    def _populate_tree(self, results: dict):
        for cat_key, files in results.items():
            cat_info = SCAN_CATEGORIES.get(cat_key, {})
            cat_name = cat_info.get("name", cat_key)
            cat_size = sum(f["size"] for f in files)

            parent_id = self.result_tree.insert(
                "", "end",
                text=f"  {cat_name}  ({len(files)} 个文件)",
                values=(human_readable_size(cat_size),),
                open=False,
            )
            self._tree_items[parent_id] = cat_key

            for file_info in files[:200]:
                self.result_tree.insert(
                    parent_id, "end",
                    text=f"  {file_info['name']}",
                    values=(human_readable_size(file_info["size"]),),
                )

            if len(files) > 200:
                self.result_tree.insert(
                    parent_id, "end",
                    text=f"  ... 还有 {len(files) - 200} 个文件未显示",
                    values=("",),
                )

    def get_results(self):
        return self._scan_results
