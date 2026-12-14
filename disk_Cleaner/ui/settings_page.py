"""
设置页面
白名单管理、关于
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox

from utils import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_ACCENT,
    COLOR_DANGER,
    COLOR_WARNING,
    config_manager,
    PROTECTED_PATHS,
)


class SettingsPage(ctk.CTkFrame):
    """设置页"""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLOR_BG, **kwargs)
        self.default_font_family = "Microsoft YaHei"

        self._build_ui()
        self._refresh_whitelist()

    def _build_ui(self):
        # 标题
        title_label = ctk.CTkLabel(
            self,
            text="⚙️ 设置",
            font=ctk.CTkFont(family=self.default_font_family, size=24, weight="bold"),
            text_color="white",
        )
        title_label.pack(anchor="w", padx=30, pady=(20, 15))

        # 滚动内容区
        content = ctk.CTkScrollableFrame(self, fg_color="transparent", label_text="")
        content.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # ========== 1. 用户白名单 ==========
        whitelist_card = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12)
        whitelist_card.pack(fill="x", pady=(0, 18))

        ctk.CTkLabel(
            whitelist_card,
            text="用户白名单",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 6))

        ctk.CTkLabel(
            whitelist_card,
            text="添加到白名单的目录将不会被扫描和删除",
            text_color="#A0A3BD",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        ).pack(anchor="w", padx=22, pady=(0, 12))

        btn_frame = ctk.CTkFrame(whitelist_card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=22, pady=(0, 12))

        ctk.CTkButton(
            btn_frame,
            text="+ 添加目录",
            command=self._add_whitelist_path,
            fg_color=COLOR_ACCENT,
            text_color="white",
            hover_color="#3AB8D9",
            width=140,
            height=36,
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        ).pack(side="left")

        ctk.CTkButton(
            btn_frame,
            text="移除选中",
            command=self._remove_selected,
            fg_color=COLOR_DANGER,
            text_color="white",
            hover_color="#D63D5F",
            width=120,
            height=36,
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        ).pack(side="left", padx=(12, 0))

        list_container = ctk.CTkFrame(whitelist_card, fg_color="#1A1B26", corner_radius=10)
        list_container.pack(fill="x", padx=22, pady=(0, 22))

        self.whitelist_listbox = ctk.CTkTextbox(
            list_container,
            height=160,
            fg_color="transparent",
            text_color="white",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        )
        self.whitelist_listbox.pack(fill="x", padx=14, pady=14)

        # ========== 2. 内置系统保护目录 ==========
        protected_card = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12)
        protected_card.pack(fill="x", pady=(0, 18))

        ctk.CTkLabel(
            protected_card,
            text="内置系统保护目录",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 6))

        ctk.CTkLabel(
            protected_card,
            text="以下目录受程序内置保护，绝对不会被删除",
            text_color=COLOR_ACCENT,
            font=ctk.CTkFont(family=self.default_font_family, size=13),
        ).pack(anchor="w", padx=22, pady=(0, 12))

        protected_text = ctk.CTkTextbox(
            protected_card,
            height=200,
            fg_color="#1A1B26",
            text_color="#A0A3BD",
            font=ctk.CTkFont(family=self.default_font_family, size=12),
        )
        protected_text.pack(fill="x", padx=22, pady=(0, 22))

        for path in PROTECTED_PATHS:
            protected_text.insert("end", f"• {path}\n")
        protected_text.insert("end", "\n• pagefile.sys / hiberfil.sys 等系统文件\n• .git 版本控制目录\n• 系统还原点与注册表相关文件")
        protected_text.configure(state="disabled")

        # ========== 3. 关于本工具 ==========
        about_card = ctk.CTkFrame(content, fg_color=COLOR_CARD, corner_radius=12)
        about_card.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            about_card,
            text="关于本工具",
            font=ctk.CTkFont(family=self.default_font_family, size=17, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=22, pady=(18, 12))

        # 版本与技术栈
        info_section = ctk.CTkFrame(about_card, fg_color="transparent")
        info_section.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            info_section,
            text="可视化深度磁盘清理工具 v1.0",
            font=ctk.CTkFont(family=self.default_font_family, size=15, weight="bold"),
            text_color="white",
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            info_section,
            text="基于 Python + CustomTkinter + Matplotlib 开发",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w")

        ctk.CTkLabel(
            info_section,
            text="所有数据均在本地处理，不会上传任何信息",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w", pady=(2, 0))

        # 分隔线
        ctk.CTkFrame(about_card, height=1, fg_color="#3A3C55").pack(fill="x", padx=22, pady=(0, 16))

        # 开发者信息
        dev_section = ctk.CTkFrame(about_card, fg_color="transparent")
        dev_section.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            dev_section,
            text="👤 开发者：祖农",
            font=ctk.CTkFont(family=self.default_font_family, size=14),
            text_color="white",
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            dev_section,
            text="🌐 官方网站：https://www.example.com（自行替换）",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            dev_section,
            text="💻 项目地址：",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w")

        # 分隔线
        ctk.CTkFrame(about_card, height=1, fg_color="#3A3C55").pack(fill="x", padx=22, pady=(0, 16))

        # 联系方式
        contact_section = ctk.CTkFrame(about_card, fg_color="transparent")
        contact_section.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            contact_section,
            text="📞 联系方式:已隐藏",
            font=ctk.CTkFont(family=self.default_font_family, size=14, weight="bold"),
            text_color="white",
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkLabel(
            contact_section,
            text="✉️邮箱：2956654486@qq.com",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            contact_section,
            text="💬 微信：By-hacker731",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            contact_section,
            text="🐧 QQ：2956654486",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w")

        # 分隔线
        ctk.CTkFrame(about_card, height=1, fg_color="#3A3C55").pack(fill="x", padx=22, pady=(0, 16))

        # 二维码区域
        qr_section = ctk.CTkFrame(about_card, fg_color="transparent")
        qr_section.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkLabel(
            qr_section,
            text="📱 扫码交流 / 关注更新",
            font=ctk.CTkFont(family=self.default_font_family, size=14, weight="bold"),
            text_color="white",
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkLabel(
            qr_section,
            text="【微信二维码】    【QQ二维码】",
            font=ctk.CTkFont(family=self.default_font_family, size=13),
            text_color="#A0A3BD",
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            qr_section,
            text="（可将二维码图片放入项目 images 目录后显示）",
            font=ctk.CTkFont(family=self.default_font_family, size=12),
            text_color=COLOR_WARNING,
        ).pack(anchor="w")

        # 分隔线
        ctk.CTkFrame(about_card, height=1, fg_color="#3A3C55").pack(fill="x", padx=22, pady=(0, 16))

        # 免责声明
        disclaimer_section = ctk.CTkFrame(about_card, fg_color="#1A1B26", corner_radius=10)
        disclaimer_section.pack(fill="x", padx=22, pady=(0, 22))

        ctk.CTkLabel(
            disclaimer_section,
            text="⚠️ 免责声明",
            font=ctk.CTkFont(family=self.default_font_family, size=13, weight="bold"),
            text_color=COLOR_WARNING,
        ).pack(anchor="w", padx=16, pady=(14, 6))

        ctk.CTkLabel(
            disclaimer_section,
            text="本工具仅用于清理可识别的垃圾文件，虽内置多重保护机制，但仍建议重要文件提前备份。",
            font=ctk.CTkFont(family=self.default_font_family, size=12),
            text_color="#A0A3BD",
            wraplength=700,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 14))

    def _refresh_whitelist(self):
        whitelist = config_manager.load_whitelist()
        self.whitelist_listbox.configure(state="normal")
        self.whitelist_listbox.delete("1.0", "end")

        if whitelist:
            for path in whitelist:
                self.whitelist_listbox.insert("end", f"{path}\n")
        else:
            self.whitelist_listbox.insert("end", "（暂无白名单目录）")

        self.whitelist_listbox.configure(state="disabled")

    def _add_whitelist_path(self):
        path = filedialog.askdirectory(title="选择要添加到白名单的目录")
        if path:
            config_manager.add_whitelist_path(path)
            self._refresh_whitelist()

    def _remove_selected(self):
        try:
            selected = self.whitelist_listbox.get("sel.first", "sel.last").strip()
            if selected and selected != "（暂无白名单目录）":
                config_manager.remove_whitelist_path(selected)
                self._refresh_whitelist()
        except Exception:
            messagebox.showinfo("提示", "请先点击选中要移除的路径")
