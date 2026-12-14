"""
磁盘总览页面
展示所有盘符信息与一级目录占用环形图
"""
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib
matplotlib.use("TkAgg")
# 配置中文字体
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

from utils import (
    get_all_drives,
    human_readable_size,
    get_subdirectories,
    COLOR_BG,
    COLOR_CARD,
    COLOR_ACCENT,
)


class OverviewPage(ctk.CTkFrame):
    """磁盘总览页"""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLOR_BG, **kwargs)
        self.default_font_family = "Microsoft YaHei"
        self._selected_drive = None
        self._drive_frames = []

        self._build_ui()
        self.refresh_drives()

    def _build_ui(self):
        """构建界面"""
        title_label = ctk.CTkLabel(
            self,
            text="📊 磁盘总览",
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color="white",
        )
        title_label.pack(anchor="w", padx=30, pady=(20, 15))

        # 盘符卡片区域
        self.drives_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.drives_frame.pack(fill="x", padx=30, pady=(0, 20))

        # 图表区域
        chart_container = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=12)
        chart_container.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        chart_title = ctk.CTkLabel(
            chart_container,
            text="目录占用分布",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        )
        chart_title.pack(anchor="w", padx=22, pady=(18, 10))

        self.chart_frame = ctk.CTkFrame(chart_container, fg_color="transparent")
        self.chart_frame.pack(fill="both", expand=True, padx=22, pady=(0, 22))

        # 初始化图表
        self.figure = Figure(figsize=(8, 4), dpi=100, facecolor=COLOR_CARD)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor(COLOR_CARD)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.chart_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self._draw_empty_chart()

    def refresh_drives(self):
        """刷新盘符列表"""
        for widget in self.drives_frame.winfo_children():
            widget.destroy()
        self._drive_frames.clear()

        drives = get_all_drives()

        for i, drive in enumerate(drives):
            card = ctk.CTkFrame(
                self.drives_frame,
                fg_color=COLOR_CARD,
                corner_radius=12,
                width=260,
                height=130,
            )
            card.grid(row=0, column=i, padx=(0, 18), sticky="nsew")
            card.grid_propagate(False)

            # 盘符
            letter_label = ctk.CTkLabel(
                card,
                text=drive["device"].replace("\\", ""),
                font=ctk.CTkFont(family=self.default_font_family, size=22, weight="bold"),
                text_color=COLOR_ACCENT,
            )
            letter_label.place(x=18, y=18)

            # 使用率条
            used_pct = drive["percent"]
            progress = ctk.CTkProgressBar(
                card,
                width=224,
                height=9,
                progress_color=COLOR_ACCENT,
                fg_color="#3A3C55",
            )
            progress.set(used_pct / 100)
            progress.place(x=18, y=60)

            # 容量信息
            info_text = f"已用: {human_readable_size(drive['used'])} / {human_readable_size(drive['total'])}"
            info_label = ctk.CTkLabel(
                card,
                text=info_text,
                font=ctk.CTkFont(family=self.default_font_family, size=13),
                text_color="#A0A3BD",
            )
            info_label.place(x=18, y=82)

            free_text = f"可用: {human_readable_size(drive['free'])}"
            free_label = ctk.CTkLabel(
                card,
                text=free_text,
                font=ctk.CTkFont(family=self.default_font_family, size=13),
                text_color=COLOR_ACCENT,
            )
            free_label.place(x=18, y=102)

            # 绑定点击
            card.bind("<Button-1>", lambda e, d=drive: self._on_drive_click(d))
            for child in card.winfo_children():
                child.bind("<Button-1>", lambda e, d=drive: self._on_drive_click(d))

            self._drive_frames.append(card)

        if drives:
            self._on_drive_click(drives[0])

    def _on_drive_click(self, drive: dict):
        self._selected_drive = drive
        self._update_chart(drive["mountpoint"])

    def _update_chart(self, mountpoint: str):
        self.ax.clear()
        self.ax.set_facecolor(COLOR_CARD)

        try:
            subdirs = get_subdirectories(mountpoint)
            subdirs.sort(key=lambda x: x[1], reverse=True)

            top_dirs = subdirs[:8]
            other_size = sum(s for _, s in subdirs[8:])

            labels = [name for name, _ in top_dirs]
            sizes = [size for _, size in top_dirs]

            if other_size > 0:
                labels.append("其他")
                sizes.append(other_size)

            if not sizes or sum(sizes) == 0:
                self._draw_empty_chart()
                return

            colors = [
                "#4CC9F0", "#4895EF", "#4361EE", "#3F37C9",
                "#7209B7", "#B5179E", "#F72585", "#FF6B6B",
                "#A0A3BD",
            ]

            wedges, texts, autotexts = self.ax.pie(
                sizes,
                labels=labels,
                colors=colors[:len(sizes)],
                autopct="%1.1f%%",
                pctdistance=0.85,
                labeldistance=1.1,
                wedgeprops=dict(width=0.4, edgecolor=COLOR_CARD, linewidth=2),
                textprops=dict(color="white", fontsize=10),
            )

            for autotext in autotexts:
                autotext.set_color("white")
                autotext.set_fontsize(9)

            self.ax.set_title("一级目录空间占比", color="white", fontsize=13, pad=10)

        except Exception:
            self._draw_empty_chart()

        self.canvas.draw()

    def _draw_empty_chart(self):
        self.ax.clear()
        self.ax.set_facecolor(COLOR_CARD)
        self.ax.text(
            0.5, 0.5,
            "选择盘符查看目录分布",
            ha="center", va="center",
            transform=self.ax.transAxes,
            color="#6C708A", fontsize=13,
        )
        self.ax.set_axis_off()
        self.canvas.draw()
