"""
清理执行页面
二次确认、清理执行、报告生成与导出
"""
import customtkinter as ctk
import threading
import queue
from tkinter import filedialog, messagebox

from utils import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_ACCENT,
    COLOR_DANGER,
    COLOR_SUCCESS,
    COLOR_WARNING,
    human_readable_size,
    config_manager,
)
from core import CleanEngine


class CleanPage(ctk.CTkFrame):
    """清理执行页"""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLOR_BG, **kwargs)
        self.default_font_family = "Microsoft YaHei"

        self.clean_engine = CleanEngine()
        self._msg_queue = queue.Queue()
        self._scan_results = {}
        self._selected_files = []
        self._clean_report = None

        self._build_ui()
        self._poll_queue()

    def _build_ui(self):
        title_label = ctk.CTkLabel(
            self,
            text="🗑️ 清理执行",
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color="white",
        )
        title_label.pack(anchor="w", padx=30, pady=(20, 15))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # 左侧摘要
        left_panel = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12, width=340)
        left_panel.pack(side="left", fill="y", padx=(0, 20))
        left_panel.pack_propagate(False)

        ctk.CTkLabel(
            left_panel,
            text="清理摘要",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 15))

        self.summary_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        self.summary_frame.pack(fill="x", padx=22)

        self.file_count_label = ctk.CTkLabel(
            self.summary_frame,
            text="待清理文件: 0 个",
            text_color="white",
            font=ctk.CTkFont(family=self.default_font_family, size=14),
        )
        self.file_count_label.pack(anchor="w", pady=6)

        self.space_label = ctk.CTkLabel(
            self.summary_frame,
            text="释放空间: 0 B",
            text_color=COLOR_SUCCESS,
            font=ctk.CTkFont(family=self.default_font_family, size=14, weight="bold"),
        )
        self.space_label.pack(anchor="w", pady=6)

        ctk.CTkFrame(left_panel, height=1, fg_color="#3A3C55").pack(fill="x", padx=22, pady=22)

        ctk.CTkLabel(
            left_panel,
            text="删除模式",
            font=ctk.CTkFont(family=self.default_font_family, size=15, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(0, 12))

        self.delete_mode_var = ctk.StringVar(value="recycle")

        ctk.CTkRadioButton(
            left_panel,
            text="移入回收站（推荐）",
            variable=self.delete_mode_var,
            value="recycle",
            text_color="white",
            fg_color=COLOR_ACCENT,
            hover_color="#3AB8D9",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            radiobutton_width=18,
            radiobutton_height=18,
        ).pack(anchor="w", padx=28, pady=6)

        ctk.CTkRadioButton(
            left_panel,
            text="彻底删除（不可恢复）",
            variable=self.delete_mode_var,
            value="permanent",
            text_color=COLOR_DANGER,
            fg_color=COLOR_DANGER,
            hover_color="#D63D5F",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            radiobutton_width=18,
            radiobutton_height=18,
        ).pack(anchor="w", padx=28, pady=6)

        # 警告
        warning_frame = ctk.CTkFrame(left_panel, fg_color="#3D2A3A", corner_radius=10)
        warning_frame.pack(fill="x", padx=22, pady=(18, 0))

        ctk.CTkLabel(
            warning_frame,
            text="⚠ 彻底删除后文件无法恢复\n  请确认文件不再需要",
            text_color=COLOR_WARNING,
            font=ctk.CTkFont(family=self.default_font_family, size=12),
            justify="left",
        ).pack(padx=14, pady=12)

        self.clean_btn = ctk.CTkButton(
            left_panel,
            text="▶ 开始清理",
            command=self._start_clean,
            fg_color=COLOR_ACCENT,
            text_color="white",
            hover_color="#3AB8D9",
            height=48,
            corner_radius=10,
            font=ctk.CTkFont(family=self.default_font_family, size=15, weight="bold"),
            state="disabled",
        )
        self.clean_btn.pack(fill="x", padx=22, pady=(22, 10))

        # 右侧报告区
        right_panel = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12)
        right_panel.pack(side="right", fill="both", expand=True)

        ctk.CTkLabel(
            right_panel,
            text="清理报告",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 10))

        self.progress_label = ctk.CTkLabel(
            right_panel,
            text="等待清理...",
            text_color="#A0A3BD",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        self.progress_label.pack(anchor="w", padx=22)

        self.progress_bar = ctk.CTkProgressBar(
            right_panel,
            progress_color=COLOR_ACCENT,
            fg_color="#3A3C55",
            height=10,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=22, pady=(10, 16))

        report_container = ctk.CTkFrame(right_panel, fg_color="#1A1B26", corner_radius=10)
        report_container.pack(fill="both", expand=True, padx=22, pady=(0, 16))

        self.report_textbox = ctk.CTkTextbox(
            report_container,
            fg_color="transparent",
            text_color="white",
            font=("Microsoft YaHei", 12),
        )
        self.report_textbox.pack(fill="both", expand=True, padx=14, pady=14)
        self.report_textbox.insert("end", "执行清理后将在此显示详细报告...\n")
        self.report_textbox.configure(state="disabled")

        self.export_btn = ctk.CTkButton(
            right_panel,
            text="📄 导出报告",
            command=self._export_report,
            fg_color="transparent",
            text_color=COLOR_ACCENT,
            hover_color="#2A2C42",
            border_width=1,
            border_color=COLOR_ACCENT,
            height=40,
            width=140,
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            state="disabled",
        )
        self.export_btn.pack(anchor="e", padx=22, pady=(0, 22))

    def update_data(self, scan_results: dict):
        self._scan_results = scan_results

        if not scan_results:
            self.clean_btn.configure(state="disabled")
            return

        all_files = []
        for files in scan_results.values():
            all_files.extend(files)

        self._selected_files = all_files
        total_count = len(all_files)
        total_size = sum(f["size"] for f in all_files)

        self.file_count_label.configure(text=f"待清理文件: {total_count:,} 个")
        self.space_label.configure(text=f"释放空间: {human_readable_size(total_size)}")
        self.clean_btn.configure(state="normal")

    def _start_clean(self):
        if not self._selected_files:
            return

        total_count = len(self._selected_files)
        total_size = sum(f["size"] for f in self._selected_files)
        mode_text = "彻底删除" if self.delete_mode_var.get() == "permanent" else "移入回收站"

        confirm_msg = (
            f"即将执行以下操作：\n\n"
            f"• 删除模式: {mode_text}\n"
            f"• 文件数量: {total_count:,} 个\n"
            f"• 释放空间: {human_readable_size(total_size)}\n\n"
        )

        if self.delete_mode_var.get() == "permanent":
            confirm_msg += "⚠ 注意：彻底删除后无法恢复！\n\n"
        confirm_msg += "确认继续吗？"

        if not messagebox.askyesno("确认清理", confirm_msg):
            return

        self.clean_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_label.configure(text="正在清理...")
        self.report_textbox.configure(state="normal")
        self.report_textbox.delete("1.0", "end")
        self.report_textbox.insert("end", "清理进行中...\n")
        self.report_textbox.configure(state="disabled")

        permanent = self.delete_mode_var.get() == "permanent"

        threading.Thread(
            target=self._clean_worker,
            args=(self._selected_files, permanent),
            daemon=True,
        ).start()

    def _clean_worker(self, files: list, permanent: bool):
        try:
            report = self.clean_engine.clean_files(files, permanent)
            self._msg_queue.put(("complete", report))
        except Exception as e:
            self._msg_queue.put(("error", str(e)))

    def _poll_queue(self):
        try:
            while True:
                msg_type, msg_data = self._msg_queue.get_nowait()
                if msg_type == "complete":
                    self._on_clean_finished(msg_data)
                elif msg_type == "error":
                    self.progress_label.configure(text=f"出错: {msg_data}")
                    self.clean_btn.configure(state="normal")
        except queue.Empty:
            pass

        if self.clean_engine.is_cleaning:
            self.progress_bar.set(self.clean_engine.progress / 100)
            self.progress_label.configure(
                text=f"正在处理: {self.clean_engine.current_file}"
            )

        self.after(100, self._poll_queue)

    def _on_clean_finished(self, report: dict):
        self._clean_report = report
        self.progress_bar.set(1)
        self.progress_label.configure(text="清理完成")
        self.clean_btn.configure(state="normal")
        self.export_btn.configure(state="normal")

        report_text = self.clean_engine.generate_report_text(report)
        self.report_textbox.configure(state="normal")
        self.report_textbox.delete("1.0", "end")
        self.report_textbox.insert("end", report_text)
        self.report_textbox.configure(state="disabled")

    def _export_report(self):
        if not self._clean_report:
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            title="导出清理报告",
            initialfile="disk_clean_report.txt",
        )

        if file_path:
            try:
                self.clean_engine.export_report(self._clean_report, file_path)
                messagebox.showinfo("导出成功", f"报告已保存至:\n{file_path}")
            except Exception as e:
                messagebox.showerror("导出失败", f"保存报告时出错:\n{str(e)}")
