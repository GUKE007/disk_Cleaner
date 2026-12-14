"""
可视化分析页面
饼图展示类别占比，条形图展示 Top20 大文件
"""
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib
matplotlib.use("TkAgg")
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

from utils import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_ACCENT,
    COLOR_SUCCESS,
    COLOR_WARNING,
    human_readable_size,
)
from core import DataAnalyzer


class AnalysisPage(ctk.CTkFrame):
    """可视化分析页"""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLOR_BG, **kwargs)
        self.default_font_family = "Microsoft YaHei"

        self.analyzer = DataAnalyzer()
        self._scan_results = {}

        self._build_ui()

    def _build_ui(self):
        title_label = ctk.CTkLabel(
            self,
            text="📈 可视化分析",
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color="white",
        )
        title_label.pack(anchor="w", padx=30, pady=(20, 15))

        # 统计卡片
        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.pack(fill="x", padx=30, pady=(0, 20))

        self._create_stat_card(stats_row, "可清理总空间", "0 B", COLOR_ACCENT, 0)
        self._create_stat_card(stats_row, "可清理文件数", "0 个", COLOR_SUCCESS, 1)
        self._create_stat_card(stats_row, "重复文件可节省", "0 B", COLOR_WARNING, 2)

        # 图表区域
        charts_row = ctk.CTkFrame(self, fg_color="transparent")
        charts_row.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # 饼图
        pie_card = ctk.CTkFrame(charts_row, fg_color=COLOR_CARD, corner_radius=12)
        pie_card.pack(side="left", fill="both", expand=True, padx=(0, 15))

        ctk.CTkLabel(
            pie_card,
            text="各类别空间占比",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 10))

        self.pie_frame = ctk.CTkFrame(pie_card, fg_color="transparent")
        self.pie_frame.pack(fill="both", expand=True, padx=12, pady=(0, 18))

        self.pie_figure = Figure(figsize=(5, 4), dpi=100, facecolor=COLOR_CARD)
        self.pie_ax = self.pie_figure.add_subplot(111)
        self.pie_ax.set_facecolor(COLOR_CARD)
        self.pie_canvas = FigureCanvasTkAgg(self.pie_figure, master=self.pie_frame)
        self.pie_canvas.get_tk_widget().pack(fill="both", expand=True)

        # 条形图
        bar_card = ctk.CTkFrame(charts_row, fg_color=COLOR_CARD, corner_radius=12)
        bar_card.pack(side="right", fill="both", expand=True, padx=(15, 0))

        ctk.CTkLabel(
            bar_card,
            text="Top 20 最大文件",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 10))

        self.bar_frame = ctk.CTkFrame(bar_card, fg_color="transparent")
        self.bar_frame.pack(fill="both", expand=True, padx=12, pady=(0, 18))

        self.bar_figure = Figure(figsize=(5, 4), dpi=100, facecolor=COLOR_CARD)
        self.bar_ax = self.bar_figure.add_subplot(111)
        self.bar_ax.set_facecolor(COLOR_CARD)
        self.bar_canvas = FigureCanvasTkAgg(self.bar_figure, master=self.bar_frame)
        self.bar_canvas.get_tk_widget().pack(fill="both", expand=True)

        self._draw_empty_charts()

    def _create_stat_card(self, parent, title: str, value: str, color: str, col: int):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD, corner_radius=12, height=110)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 15, 0))
        card.grid_propagate(False)
        parent.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(family=self.default_font_family, size=14),
            text_color="#A0A3BD",
        ).place(x=22, y=22)

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color=color,
        )
        value_label.place(x=22, y=55)

        if title == "可清理总空间":
            self.total_size_label = value_label
        elif title == "可清理文件数":
            self.total_files_label = value_label
        elif title == "重复文件可节省":
            self.dup_size_label = value_label

    def update_data(self, scan_results: dict):
        self._scan_results = scan_results

        if not scan_results:
            self._draw_empty_charts()
            return

        summary = self.analyzer.get_summary(scan_results)
        category_sizes = self.analyzer.get_category_sizes(scan_results)
        top_files = self.analyzer.get_top_large_files(scan_results, 20)

        self.total_size_label.configure(text=summary["total_size_human"])
        self.total_files_label.configure(text=f"{summary['total_files']:,} 个")
        self.dup_size_label.configure(text=summary["duplicate_size_human"])

        self._draw_pie_chart(category_sizes)
        self._draw_bar_chart(top_files)

    def _draw_pie_chart(self, category_sizes: list):
        self.pie_ax.clear()
        self.pie_ax.set_facecolor(COLOR_CARD)

        if not category_sizes or sum(s for _, s in category_sizes) == 0:
            self.pie_ax.text(
                0.5, 0.5, "暂无数据",
                ha="center", va="center",
                transform=self.pie_ax.transAxes,
                color="#6C708A", fontsize=13,
            )
            self.pie_ax.set_axis_off()
            self.pie_canvas.draw()
            return

        labels = [name for name, _ in category_sizes]
        sizes = [size for _, size in category_sizes]

        colors = [
            "#4CC9F0", "#4895EF", "#4361EE", "#3F37C9",
            "#7209B7", "#B5179E", "#F72585", "#FF6B6B",
            "#06D6A0", "#FFD166",
        ]

        wedges, texts, autotexts = self.pie_ax.pie(
            sizes,
            labels=labels,
            colors=colors[:len(sizes)],
            autopct="%1.1f%%",
            pctdistance=0.8,
            labeldistance=1.15,
            wedgeprops=dict(edgecolor=COLOR_CARD, linewidth=2),
            textprops=dict(color="white", fontsize=10),
        )

        for autotext in autotexts:
            autotext.set_color("white")
            autotext.set_fontsize(9)

        self.pie_canvas.draw()

    def _draw_bar_chart(self, top_files: list):
        self.bar_ax.clear()
        self.bar_ax.set_facecolor(COLOR_CARD)

        if not top_files:
            self.bar_ax.text(
                0.5, 0.5, "暂无数据",
                ha="center", va="center",
                transform=self.bar_ax.transAxes,
                color="#6C708A", fontsize=13,
            )
            self.bar_ax.set_axis_off()
            self.bar_canvas.draw()
            return

        top_files.reverse()
        labels = [name for name, _ in top_files]
        sizes_mb = [size / (1024 * 1024) for _, size in top_files]
        y_pos = range(len(labels))

        self.bar_ax.barh(y_pos, sizes_mb, color=COLOR_ACCENT, height=0.7)

        self.bar_ax.set_yticks(y_pos)
        self.bar_ax.set_yticklabels(labels, color="white", fontsize=9)
        self.bar_ax.set_xlabel("大小 (MB)", color="#A0A3BD", fontsize=10)
        self.bar_ax.tick_params(axis="x", colors="#A0A3BD")

        for spine in self.bar_ax.spines.values():
            spine.set_visible(False)

        self.bar_ax.grid(axis="x", alpha=0.2, color="#6C708A")
        self.bar_ax.set_axisbelow(True)

        self.bar_figure.tight_layout()
        self.bar_canvas.draw()

    def _draw_empty_charts(self):
        for ax in [self.pie_ax, self.bar_ax]:
            ax.clear()
            ax.set_facecolor(COLOR_CARD)
            ax.text(
                0.5, 0.5, "请先执行扫描",
                ha="center", va="center",
                transform=ax.transAxes,
                color="#6C708A", fontsize=13,
            )
            ax.set_axis_off()

        self.pie_canvas.draw()
        self.bar_canvas.draw()
