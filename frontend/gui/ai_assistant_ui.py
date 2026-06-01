import customtkinter as ctk
from tkinter import ttk

from backend.modules.ai_chat_service import (
    answer_question,
    get_ai_overview,
    get_quick_questions,
)
from frontend.gui.theme import *


class AIAssistantFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._overview = {}
        self._build_ui()
        self._load_overview()
        self._add_bot_message(
            "Xin chào. Mình là trợ lý offline của cửa hàng.\n"
            "Bạn có thể hỏi về doanh thu, tồn kho, sản phẩm bán chạy, khách hàng hoặc nhập hàng."
        )

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SP_LG, pady=(SP_LG, SP_SM))
        page_header(
            header,
            "🤖  Trợ lý AI offline",
            "Hỏi đáp về cửa hàng bằng dữ liệu nội bộ, không cần internet/API",
        ).pack(side="left")
        make_btn(
            header,
            "Làm mới",
            self._load_overview,
            "primary",
            width=110,
            icon="🔄",
        ).pack(side="right")

        self.summary = ctk.CTkFrame(self, fg_color="transparent")
        self.summary.pack(fill="x", padx=SP_LG, pady=(0, SP_SM))

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=SP_LG, pady=(0, SP_LG))
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=2)
        main.grid_rowconfigure(0, weight=1)

        left = make_card(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, SP_SM))
        self._build_left(left)

        right = make_card(main)
        right.grid(row=0, column=1, sticky="nsew")
        self._build_chat(right)

    def _build_left(self, parent):
        ctk.CTkLabel(
            parent,
            text="Gợi ý nhanh",
            font=ctk.CTkFont(size=FS_LG, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w", padx=SP_MD, pady=(SP_MD, SP_SM))
        divider(parent).pack(fill="x", padx=SP_MD)

        self.recommend_box = ctk.CTkFrame(parent, fg_color="transparent")
        self.recommend_box.pack(fill="x", padx=SP_MD, pady=SP_SM)

        ctk.CTkLabel(
            parent,
            text="Câu hỏi mẫu",
            font=ctk.CTkFont(size=FS_LG, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w", padx=SP_MD, pady=(SP_MD, SP_SM))
        divider(parent).pack(fill="x", padx=SP_MD)

        quick = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        quick.pack(fill="both", expand=True, padx=SP_MD, pady=SP_SM)
        for question in get_quick_questions():
            ctk.CTkButton(
                quick,
                text=question,
                anchor="w",
                height=34,
                fg_color="#F1F5F9",
                hover_color=PRIMARY_LIGHT,
                text_color=TEXT_PRIMARY,
                corner_radius=RADIUS_SM,
                font=ctk.CTkFont(size=FS_SM),
                command=lambda q=question: self._ask(q),
            ).pack(fill="x", pady=4)

    def _build_chat(self, parent):
        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            parent,
            text="Chat với dữ liệu cửa hàng",
            font=ctk.CTkFont(size=FS_LG, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=SP_MD, pady=(SP_MD, SP_SM))

        self.chat = ctk.CTkScrollableFrame(parent, fg_color="#F8FAFC")
        self.chat.grid(row=1, column=0, sticky="nsew", padx=SP_MD, pady=(0, SP_SM))

        input_row = ctk.CTkFrame(parent, fg_color="transparent")
        input_row.grid(row=2, column=0, sticky="ew", padx=SP_MD, pady=(0, SP_MD))
        input_row.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            input_row,
            height=40,
            placeholder_text="Ví dụ: Sản phẩm nào cần nhập thêm?",
            font=ctk.CTkFont(size=FS_MD),
            border_color=BORDER,
            corner_radius=RADIUS_MD,
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, SP_SM))
        self.entry.bind("<Return>", lambda _: self._ask_current())

        make_btn(
            input_row,
            "Gửi",
            self._ask_current,
            "primary",
            width=84,
            icon="➤",
        ).grid(row=0, column=1)

    def _load_overview(self):
        self._overview = get_ai_overview()
        self._render_summary()
        self._render_recommendations()

    def _render_summary(self):
        for widget in self.summary.winfo_children():
            widget.destroy()

        d = self._overview.get("dashboard", {})
        cards = [
            ("Điểm vận hành", f"{self._overview.get('health', 0)}/100", PRIMARY),
            ("Doanh thu hôm nay", _money(d.get("doanh_thu", 0)), SUCCESS),
            ("Hóa đơn hôm nay", str(d.get("so_hoa_don", 0)), TEAL),
            ("Sản phẩm", str(d.get("tong_sp", 0)), PURPLE),
            ("Giá trị kho", _money(d.get("gia_tri_kho", 0)), WARNING),
        ]

        for index, (title, value, color) in enumerate(cards):
            card = make_card(self.summary)
            card.pack(side="left", fill="x", expand=True,
                      padx=(0 if index == 0 else 5, 0 if index == len(cards) - 1 else 5))
            ctk.CTkLabel(
                card,
                text=title,
                anchor="w",
                font=ctk.CTkFont(size=FS_XS, weight="bold"),
                text_color=TEXT_GRAY,
            ).pack(fill="x", padx=SP_MD, pady=(SP_SM, 0))
            ctk.CTkLabel(
                card,
                text=value,
                anchor="w",
                font=ctk.CTkFont(size=FS_XL, weight="bold"),
                text_color=color,
            ).pack(fill="x", padx=SP_MD, pady=(2, SP_SM))

    def _render_recommendations(self):
        for widget in self.recommend_box.winfo_children():
            widget.destroy()

        for text in self._overview.get("recommendations", []):
            item = ctk.CTkFrame(
                self.recommend_box,
                fg_color="#F8FAFC",
                corner_radius=RADIUS_MD,
            )
            item.pack(fill="x", pady=5)
            ctk.CTkLabel(
                item,
                text=text,
                anchor="w",
                justify="left",
                wraplength=310,
                font=ctk.CTkFont(size=FS_SM),
                text_color=TEXT_SECOND,
            ).pack(fill="x", padx=SP_SM, pady=SP_SM)

    def _ask_current(self):
        question = self.entry.get().strip()
        if not question:
            return
        self.entry.delete(0, "end")
        self._ask(question)

    def _ask(self, question: str):
        self._add_user_message(question)
        reply = answer_question(question)
        self._add_bot_message(reply)

    def _add_user_message(self, text: str):
        self._bubble(text, align="right", color=PRIMARY, text_color="white")

    def _add_bot_message(self, text: str):
        self._bubble(text, align="left", color="#FFFFFF", text_color=TEXT_PRIMARY)

    def _bubble(self, text: str, align: str, color: str, text_color: str):
        row = ctk.CTkFrame(self.chat, fg_color="transparent")
        row.pack(fill="x", padx=SP_SM, pady=5)
        bubble = ctk.CTkFrame(
            row,
            fg_color=color,
            corner_radius=RADIUS_LG,
            border_width=1 if align == "left" else 0,
            border_color=BORDER,
        )
        bubble.pack(side=align, padx=(70, 0) if align == "right" else (0, 70))
        ctk.CTkLabel(
            bubble,
            text=text,
            justify="left",
            anchor="w",
            wraplength=540,
            font=ctk.CTkFont(size=FS_SM),
            text_color=text_color,
        ).pack(padx=SP_MD, pady=SP_SM)

    def apply_search(self, keyword: str):
        if keyword.strip():
            self.entry.delete(0, "end")
            self.entry.insert(0, keyword.strip())


def _money(value) -> str:
    return f"{float(value or 0):,.0f}đ"
