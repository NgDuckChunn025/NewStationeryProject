# frontend/gui/sales_ui.py
# POS UI dạng card/grid hiện đại — không đổi backend

import os
import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image

from frontend.gui.theme import *
from backend.models.invoice import Invoice
from backend.modules import product_service as psvc
from backend.modules import sales_service as ssvc
from backend.modules import customer_service as csvc
from backend.modules.pdf_exporter import export_invoice


IMG_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
    "..",
    "assets",
    "product_images"
)


class SalesFrame(ctk.CTkFrame):

    def __init__(self, parent, user: dict):
        super().__init__(parent, fg_color=BG)

        self.user = user
        self.invoice = Invoice(
            user["ma_nv"],
            user["ten_nv"]
        )

        self._so_diem_dung = 0
        self.product_cards = []

        self._build_ui()
        self._load_products()
        self._load_customers()

        self.winfo_toplevel().bind(
            "<F2>",
            lambda e: self._checkout()
        )

        self.winfo_toplevel().bind(
            "<F5>",
            lambda e: self._new_invoice()
        )

    # =========================================================
    # UI
    # =========================================================

    def _build_ui(self):

        main = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        main.pack(
            fill="both",
            expand=True,
            padx=SP_MD,
            pady=SP_MD
        )

        self._build_left(main)
        self._build_right(main)

    # =========================================================
    # LEFT
    # =========================================================

    def _build_left(self, parent):

        left = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )

        left.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, SP_SM)
        )

        # ================= HEADER =================

        top = make_card(left)
        top.pack(fill="x", pady=(0, SP_SM))

        top_inner = ctk.CTkFrame(
            top,
            fg_color="transparent"
        )

        top_inner.pack(
            fill="x",
            padx=SP_MD,
            pady=SP_MD
        )

        title_wrap = ctk.CTkFrame(
            top_inner,
            fg_color="transparent"
        )

        title_wrap.pack(side="left")

        ctk.CTkLabel(
            title_wrap,
            text="🛒  Bán hàng",
            font=ctk.CTkFont(
                size=24,
                weight="bold"
            ),
            text_color=TEXT_PRIMARY
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_wrap,
            text="Chọn sản phẩm để thêm vào hóa đơn",
            font=ctk.CTkFont(size=FS_SM),
            text_color=TEXT_GRAY
        ).pack(anchor="w")

        self.lbl_count = ctk.CTkLabel(
            top_inner,
            text="0 sản phẩm",
            fg_color=PRIMARY_LIGHT,
            text_color=PRIMARY,
            corner_radius=20,
            height=34,
            padx=16,
            font=ctk.CTkFont(
                size=FS_SM,
                weight="bold"
            )
        )

        self.lbl_count.pack(side="right")

        # ================= SEARCH =================

        search_card = make_card(left)
        search_card.pack(fill="x", pady=(0, SP_SM))

        self.ent_search = ctk.CTkEntry(
            search_card,
            height=44,
            placeholder_text="🔍  Tìm kiếm sản phẩm...",
            font=ctk.CTkFont(size=FS_MD),
            corner_radius=12,
            border_color=BORDER
        )

        self.ent_search.pack(
            fill="x",
            padx=SP_MD,
            pady=SP_MD
        )

        self.ent_search.bind(
            "<KeyRelease>",
            lambda e: self._load_products()
        )

        # ================= PRODUCT GRID =================

        self.product_container = ctk.CTkScrollableFrame(
            left,
            fg_color="transparent"
        )

        self.product_container.pack(
            fill="both",
            expand=True
        )

    # =========================================================
    # RIGHT
    # =========================================================

    def _build_right(self, parent):

        right = make_card(parent)

        right.configure(
            width=430,
            height=900
        )

        right.pack(
            side="right",
            fill="y"
        )

        right.pack_propagate(False)

        # ================= HEADER =================

        hdr = ctk.CTkFrame(
            right,
            fg_color=PRIMARY,
            height=56,
            corner_radius=0
        )

        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        ctk.CTkLabel(
            hdr,
            text="🧾  HÓA ĐƠN",
            font=ctk.CTkFont(
                size=20,
                weight="bold"
            ),
            text_color="white"
        ).pack(expand=True)

        # ================= CUSTOMER =================

        body = ctk.CTkScrollableFrame(
            right,
            fg_color="transparent"
        )

        body.pack(
            fill="both",
            expand=True,
            padx=SP_MD,
            pady=(SP_MD, 10)
        )

        ctk.CTkLabel(
            body,
            text="Khách hàng",
            font=ctk.CTkFont(
                size=FS_SM,
                weight="bold"
            ),
            text_color=TEXT_SECOND
        ).pack(anchor="w")

        self.cmb_kh = ctk.CTkComboBox(
            body,
            values=["Khách lẻ"],
            height=40,
            command=self._on_kh_change
        )

        self.cmb_kh.pack(
            fill="x",
            pady=(4, SP_SM)
        )

        self.lbl_diem = ctk.CTkLabel(
            body,
            text="",
            text_color=PURPLE,
            anchor="w",
            font=ctk.CTkFont(size=FS_XS)
        )

        self.lbl_diem.pack(fill="x")

        divider(body).pack(fill="x", pady=SP_SM)

        # ================= ITEMS =================

        ctk.CTkLabel(
            body,
            text="Sản phẩm",
            font=ctk.CTkFont(
                size=FS_SM,
                weight="bold"
            ),
            text_color=TEXT_SECOND
        ).pack(anchor="w")

        self.invoice_items = ctk.CTkScrollableFrame(
            body,
            fg_color=BG,
            height=220
        )

        self.invoice_items.pack(
            fill="x",
            pady=(SP_SM, SP_SM)
        )

        # ================= DISCOUNT =================

        row = ctk.CTkFrame(
            body,
            fg_color="transparent"
        )

        row.pack(fill="x", pady=(0, SP_SM))

        self.ent_giam = ctk.CTkEntry(
            row,
            placeholder_text="Giảm giá",
            height=40
        )

        self.ent_giam.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.ent_giam.bind(
            "<KeyRelease>",
            lambda e: self._refresh_total()
        )

        make_btn(
            row,
            "Dùng điểm",
            self._dung_diem,
            "purple",
            width=120,
            height=40,
            icon="🎯"
        ).pack(side="right", padx=(8, 0))

        self.lbl_giam_info = ctk.CTkLabel(
            body,
            text="",
            text_color=PURPLE,
            anchor="w",
            font=ctk.CTkFont(size=FS_XS)
        )

        self.lbl_giam_info.pack(fill="x")

        # ================= PAYMENT =================

        ctk.CTkLabel(
            body,
            text="Hình thức thanh toán",
            font=ctk.CTkFont(
                size=FS_SM,
                weight="bold"
            ),
            text_color=TEXT_SECOND
        ).pack(anchor="w", pady=(SP_SM, 4))

        self.cmb_httt = ctk.CTkComboBox(
            body,
            values=[
                "Tiền mặt",
                "Chuyển khoản",
                "Quẹt thẻ"
            ],
            height=40
        )

        self.cmb_httt.pack(fill="x")
        self.cmb_httt.set("Tiền mặt")

        # ================= TOTAL =================

        total_card = ctk.CTkFrame(
            body,
            fg_color=SUCCESS_LIGHT,
            corner_radius=14
        )

        total_card.pack(
            fill="x",
            pady=SP_MD
        )

        self.lbl_total = ctk.CTkLabel(
            total_card,
            text="0đ",
            font=ctk.CTkFont(
                size=30,
                weight="bold"
            ),
            text_color=SUCCESS
        )

        self.lbl_total.pack(
            pady=SP_MD
        )

        # ================= BUTTONS =================

        make_btn(
            body,
            "THANH TOÁN (F2)",
            self._checkout,
            "success",
            height=48,
            icon="✅"
        ).pack(fill="x", pady=(0, 8))

        make_btn(
            body,
            "HÓA ĐƠN MỚI (F5)",
            self._new_invoice,
            "ghost",
            height=46,
            icon="🔄"
        ).pack(
            fill="x",
            pady=(0, 12)
        )

    # =========================================================
    # LOAD PRODUCTS
    # =========================================================

    def _load_products(self):

        for widget in self.product_container.winfo_children():
            widget.destroy()

        kw = self.ent_search.get().strip()

        items = psvc.search(kw) if kw else psvc.get_all()

        self.lbl_count.configure(
            text=f"{len(items)} sản phẩm"
        )

        columns = 4

        for i in range(columns):
            self.product_container.grid_columnconfigure(
                i,
                weight=1
            )

        for index, p in enumerate(items):
            row = index // columns
            col = index % columns

            card = self._create_product_card(
                self.product_container,
                p
            )

            card.grid(
                row=row,
                column=col,
                padx=10,
                pady=10,
                sticky="n"
            )

    # =========================================================
    # PRODUCT CARD
    # =========================================================

    def _create_product_card(self, parent, p):

        card = ctk.CTkFrame(
            parent,
            width=185,
            height=285,
            fg_color="white",
            corner_radius=16,
            border_width=1,
            border_color=BORDER
        )

        card.grid_propagate(False)

        # ================= IMAGE WRAP =================

        img_wrap = ctk.CTkFrame(
            card,
            width=140,
            height=120,
            fg_color="transparent"
        )

        img_wrap.pack(pady=(12, 6))
        img_wrap.pack_propagate(False)

        img_label = ctk.CTkLabel(
            img_wrap,
            text=""
        )

        img_label.place(
            relx=0.5,
            rely=0.5,
            anchor="center"
        )

        img_path = None

        try:

            from backend.database.connection import get_connection

            conn = get_connection()
            cur = conn.cursor()

            cur.execute(
                "SELECT hinh_anh FROM san_pham WHERE ma_sp=%s",
                (p.ma_sp,)
            )

            row = cur.fetchone()
            conn.close()

            if row:
                img_path = row[0]

        except:
            pass

        # ================= LOAD IMAGE =================

        if img_path and os.path.exists(img_path):

            try:

                img = Image.open(img_path).convert("RGB")

                img.thumbnail((110, 110))

                ck = ctk.CTkImage(
                    light_image=img,
                    size=(110, 110)
                )

                img_label.configure(
                    image=ck
                )

                img_label._ref = ck

            except:

                img_label.configure(
                    text="📦",
                    font=ctk.CTkFont(size=44)
                )

        else:

            img_label.configure(
                text="📦",
                font=ctk.CTkFont(size=44)
            )

        # ================= NAME =================

        ctk.CTkLabel(
            card,
            text=p.ten_sp,
            wraplength=150,
            justify="center",
            font=ctk.CTkFont(
                size=15,
                weight="bold"
            ),
            text_color=TEXT_PRIMARY
        ).pack(
            padx=10,
            pady=(0, 4)
        )

        # ================= PRICE =================

        ctk.CTkLabel(
            card,
            text=p.fmt_gia_ban(),
            font=ctk.CTkFont(
                size=20,
                weight="bold"
            ),
            text_color=PRIMARY
        ).pack()

        # ================= STOCK =================

        stock_color = (
            DANGER
            if p.ton_kho <= 10
            else TEXT_GRAY
        )

        ctk.CTkLabel(
            card,
            text=f"Tồn kho: {p.ton_kho}",
            font=ctk.CTkFont(size=12),
            text_color=stock_color
        ).pack(
            pady=(4, 10)
        )

        # ================= BUTTON =================

        btn_wrap = ctk.CTkFrame(
            card,
            fg_color="transparent"
        )

        btn_wrap.pack(
            side="bottom",
            fill="x",
            padx=12,
            pady=12
        )

        make_btn(
            btn_wrap,
            "Thêm vào hóa đơn",
            lambda sp=p: self._quick_add(sp),
            "primary",
            height=36,
            icon="➕"
        ).pack(fill="x")

        return card

    # =========================================================
    # QUICK ADD
    # =========================================================

    def _quick_add(self, p):

        dlg = ctk.CTkInputDialog(
            text=f"Số lượng ({p.ten_sp}):",
            title="Nhập số lượng"
        )

        qty = dlg.get_input()

        if not qty:
            return

        try:

            qty = int(qty)

            if qty <= 0:
                raise ValueError

        except:

            messagebox.showerror(
                "Lỗi",
                "Số lượng không hợp lệ!"
            )

            return

        self.invoice.add_item(
            p.ma_sp,
            p.ten_sp,
            p.gia_ban,
            qty
        )

        self._refresh_invoice()

    # =========================================================
    # REFRESH INVOICE
    # =========================================================

    def _refresh_invoice(self):

        for widget in self.invoice_items.winfo_children():
            widget.destroy()

        for item in self.invoice.items:

            row = ctk.CTkFrame(
                self.invoice_items,
                fg_color="white",
                corner_radius=10,
                border_width=1,
                border_color=BORDER
            )

            row.pack(
                fill="x",
                pady=4
            )

            left = ctk.CTkFrame(
                row,
                fg_color="transparent"
            )

            left.pack(
                side="left",
                fill="x",
                expand=True,
                padx=10,
                pady=10
            )

            ctk.CTkLabel(
                left,
                text=item.ten_sp,
                font=ctk.CTkFont(
                    size=FS_SM,
                    weight="bold"
                ),
                text_color=TEXT_PRIMARY,
                anchor="w"
            ).pack(fill="x")

            ctk.CTkLabel(
                left,
                text=f"{item.so_luong} x {item.don_gia:,.0f}đ",
                font=ctk.CTkFont(size=FS_XS),
                text_color=TEXT_GRAY,
                anchor="w"
            ).pack(fill="x")

            ctk.CTkLabel(
                row,
                text=f"{item.thanh_tien:,.0f}đ",
                font=ctk.CTkFont(
                    size=FS_SM,
                    weight="bold"
                ),
                text_color=PRIMARY
            ).pack(
                side="right",
                padx=10
            )

        self._refresh_total()

    # =========================================================
    # TOTAL
    # =========================================================

    def _refresh_total(self):

        try:
            giam_manual = float(
                self.ent_giam.get() or 0
            )

        except:
            giam_manual = 0

        diem_giam = (
            self._so_diem_dung *
            self._get_doi_diem()
        )

        self.invoice.giam_gia = (
            giam_manual +
            diem_giam
        )

        self.lbl_total.configure(
            text=f"{self.invoice.thanh_toan:,.0f}đ"
        )

    # =========================================================
    # CUSTOMER
    # =========================================================

    def _load_customers(self):

        kh_list = csvc.get_all()

        self._kh_map = {
            "Khách lẻ": None
        }

        self._kh_diem = {}

        for kh in kh_list:

            key = f"{kh.ten_kh} ({kh.so_dt})"

            self._kh_map[key] = kh.ma_kh
            self._kh_diem[kh.ma_kh] = kh.diem_tich_luy

        self.cmb_kh.configure(
            values=list(self._kh_map.keys())
        )

    def _on_kh_change(self, val):

        ma_kh = self._kh_map.get(val)

        self.invoice.ma_kh = ma_kh
        self.invoice.ten_kh = val

        diem = (
            self._kh_diem.get(ma_kh, 0)
            if ma_kh else 0
        )

        self.lbl_diem.configure(
            text=f"🎯 {diem:,} điểm"
            if diem > 0 else ""
        )

    # =========================================================
    # POINTS
    # =========================================================

    def _get_doi_diem(self):

        try:

            from backend.modules.config_service import get_int

            return float(
                get_int("doi_diem", 1000)
            )

        except:
            return 1000

    def _dung_diem(self):

        if not self.invoice.items:
            return

        ma_kh = self.invoice.ma_kh

        if not ma_kh:
            messagebox.showwarning(
                "Chưa chọn KH",
                "Vui lòng chọn khách hàng!"
            )

            return

        diem_co = self._kh_diem.get(ma_kh, 0)

        if diem_co <= 0:
            messagebox.showinfo(
                "Thông báo",
                "Khách hàng chưa có điểm!"
            )

            return

        doi_diem = self._get_doi_diem()

        max_diem = min(
            diem_co,
            int(
                self.invoice.tong_tien * 0.3 / doi_diem
            )
        )

        dlg = ctk.CTkInputDialog(
            text=(
                f"Có {diem_co:,} điểm\n"
                f"1 điểm = {doi_diem:,.0f}đ\n\n"
                f"Tối đa dùng: {max_diem:,} điểm\n\n"
                f"Nhập số điểm:"
            ),
            title="Dùng điểm"
        )

        val = dlg.get_input()

        if not val:
            return

        try:

            so_diem = int(val)

            if so_diem < 0:
                return

            so_diem = min(
                so_diem,
                max_diem
            )

        except:
            return

        self._so_diem_dung = so_diem

        giam = so_diem * doi_diem

        self.lbl_giam_info.configure(
            text=(
                f" Dùng {so_diem:,} điểm"
                f" → giảm {giam:,.0f}đ"
            )
        )

        self._refresh_total()

    # =========================================================
    # NEW
    # =========================================================

    def _new_invoice(self):

        self.invoice = Invoice(
            self.user["ma_nv"],
            self.user["ten_nv"]
        )

        self._so_diem_dung = 0

        self._refresh_invoice()

        self.ent_giam.delete(0, "end")

        self.cmb_httt.set("Tiền mặt")

    # =========================================================
    # CHECKOUT
    # =========================================================

    def _checkout(self):

        if not self.invoice.items:

            messagebox.showwarning(
                "Hóa đơn trống",
                "Vui lòng thêm sản phẩm!"
            )

            return
        try:
            giam_manual = float(
                self.ent_giam.get() or 0
            )
        except:
            giam_manual = 0

        diem_giam = (
                self._so_diem_dung *
                self._get_doi_diem()
        )

        self.invoice.giam_gia = (
                giam_manual +
                diem_giam
        )

        self.invoice.hinh_thuc = (
            self.cmb_httt.get()
        )
        ok, result = ssvc.create_invoice(
            self.invoice
        )

        if not ok:

            messagebox.showerror(
                "Lỗi",
                str(result)
            )

            return

        ma_hd = result

        if messagebox.askyesno(
            "Thành công",
            f"Hóa đơn #{ma_hd:04d} đã lưu!\nXuất PDF?"
        ):

            path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                initialfile=f"HD_{ma_hd:04d}.pdf",
                filetypes=[("PDF", "*.pdf")]
            )

            if path:

                items = [
                    (
                        i.ten_sp,
                        i.don_gia,
                        i.so_luong,
                        i.thanh_tien
                    )
                    for i in self.invoice.items
                ]

                export_invoice(
                    ma_hd,
                    self.invoice.ten_kh,
                    self.invoice.ten_nv,
                    items,
                    self.invoice.tong_tien,
                    self.invoice.giam_gia,
                    path,
                    self.invoice.hinh_thuc
                )

        self._new_invoice()