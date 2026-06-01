# frontend/gui/product_ui.py
import os
import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image

from frontend.gui.theme import *
from backend.modules import product_service as svc
from backend.models.product import Product

IMG_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "assets", "product_images"
)
os.makedirs(IMG_DIR, exist_ok=True)


class ProductFrame(ctk.CTkFrame):

    CARD_W = 190
    CARD_H = 250

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.products = []
        self.selected_product = None
        self.product_cards = {}

        self._build_ui()
        self._load_products()

    # =========================================================
    # UI
    # =========================================================
    def _build_ui(self):

        # HEADER
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=SP_LG, pady=(SP_LG, SP_SM))

        page_header(
            top,
            "📦 Quản lý Sản phẩm",
            "Hiển thị sản phẩm trực quan bằng hình ảnh"
        ).pack(side="left")

        btns = ctk.CTkFrame(top, fg_color="transparent")
        btns.pack(side="right")

        make_btn(
            btns,
            "Thêm",
            self._add_product,
            "primary",
            width=100,
            icon="➕"
        ).pack(side="left", padx=4)

        make_btn(
            btns,
            "Sửa",
            self._edit_product,
            "warning",
            width=100,
            icon="✏️"
        ).pack(side="left", padx=4)

        make_btn(
            btns,
            "Xóa",
            self._delete_product,
            "danger",
            width=100,
            icon="🗑"
        ).pack(side="left", padx=4)

        # SEARCH
        search_card = make_card(self)
        search_card.pack(fill="x", padx=SP_LG, pady=(0, SP_SM))

        sr = ctk.CTkFrame(search_card, fg_color="transparent")
        sr.pack(fill="x", padx=SP_MD, pady=SP_MD)

        self.ent_search = ctk.CTkEntry(
            sr,
            height=40,
            placeholder_text="🔍 Tìm mã hoặc tên sản phẩm...",
            font=ctk.CTkFont(size=FS_MD),
            border_color=BORDER
        )
        self.ent_search.pack(side="left", fill="x", expand=True)

        self.ent_search.bind(
            "<KeyRelease>",
            lambda e: self._load_products()
        )

        self.lbl_count = ctk.CTkLabel(
            sr,
            text="",
            font=ctk.CTkFont(size=FS_SM),
            text_color=TEXT_GRAY
        )
        self.lbl_count.pack(side="right", padx=(10, 0))

        # MAIN
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(
            fill="both",
            expand=True,
            padx=SP_LG,
            pady=(0, SP_LG)
        )

        self._build_left(main)
        self._build_right(main)

    # =========================================================
    # LEFT
    # =========================================================
    def _build_left(self, parent):

        left = make_card(parent)
        left.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, SP_SM)
        )

        self.scroll = ctk.CTkScrollableFrame(
            left,
            fg_color="transparent"
        )
        self.scroll.pack(
            fill="both",
            expand=True,
            padx=SP_SM,
            pady=SP_SM
        )

    # =========================================================
    # RIGHT
    # =========================================================
    def _build_right(self, parent):

        right = make_card(parent, width=340)
        right.pack(side="right", fill="y")

        right.pack_propagate(False)

        ctk.CTkLabel(
            right,
            text="📦 Chi tiết sản phẩm",
            font=ctk.CTkFont(
                size=FS_XL,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=SP_MD,
            pady=(SP_MD, SP_SM)
        )

        divider(right).pack(fill="x", padx=SP_MD)

        self.preview_img = ctk.CTkLabel(
            right,
            text="📷\nChưa chọn",
            width=240,
            height=240,
            fg_color=BG,
            corner_radius=RADIUS_MD,
            text_color=TEXT_GRAY
        )
        self.preview_img.pack(pady=SP_MD)

        self.lbl_name = ctk.CTkLabel(
            right,
            text="",
            font=ctk.CTkFont(
                size=FS_LG,
                weight="bold"
            ),
            wraplength=260
        )
        self.lbl_name.pack(padx=SP_SM)

        self.lbl_info = ctk.CTkLabel(
            right,
            text="",
            justify="left",
            anchor="w",
            font=ctk.CTkFont(size=FS_MD),
            text_color=TEXT_SECOND
        )
        self.lbl_info.pack(
            fill="x",
            padx=SP_MD,
            pady=SP_MD
        )

    # =========================================================
    # LOAD
    # =========================================================
    def _load_products(self):

        kw = self.ent_search.get().strip()

        self.products = (
            svc.search(kw)
            if kw else
            svc.get_all()
        )

        self.lbl_count.configure(
            text=f"{len(self.products)} sản phẩm"
        )

        for widget in self.scroll.winfo_children():
            widget.destroy()

        self.product_cards.clear()

        row = 0
        col = 0

        for p in self.products:

            card = self._create_product_card(
                self.scroll,
                p
            )

            card.grid(
                row=row,
                column=col,
                padx=10,
                pady=10,
                sticky="n"
            )

            self.product_cards[p.ma_sp] = card

            col += 1

            if col >= 4:
                col = 0
                row += 1

    # =========================================================
    # PRODUCT CARD
    # =========================================================
    def _create_product_card(self, parent, p):

        card = ctk.CTkFrame(
            parent,
            width=self.CARD_W,
            height=self.CARD_H,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=14
        )

        card.pack_propagate(False)

        # IMAGE
        img_label = ctk.CTkLabel(
            card,
            text=""
        )

        img_label.pack(
            pady=(12, 8)
        )

        img_path = self._get_product_image(p.ma_sp)

        if img_path and os.path.exists(img_path):

            try:
                img = Image.open(img_path).convert("RGB")

                img.thumbnail((130, 130))

                ctk_img = ctk.CTkImage(
                    light_image=img,
                    size=(130, 130)
                )

                img_label.configure(
                    image=ctk_img
                )

                img_label.image = ctk_img

            except:
                img_label.configure(
                    text="📷"
                )

        else:
            img_label.configure(
                text="📷",
                font=ctk.CTkFont(size=42)
            )

        # NAME
        ctk.CTkLabel(
            card,
            text=p.ten_sp,
            font=ctk.CTkFont(
                size=FS_MD,
                weight="bold"
            ),
            wraplength=160,
            justify="center"
        ).pack(padx=8)

        # PRICE
        ctk.CTkLabel(
            card,
            text=p.fmt_gia_ban(),
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=FS_MD,
                weight="bold"
            )
        ).pack(pady=(4, 0))

        # STOCK
        stock_text = (
            f"⚠️ Tồn: {p.ton_kho}"
            if p.ton_kho <= 10
            else f"📦 Tồn: {p.ton_kho}"
        )

        stock_color = (
            DANGER
            if p.ton_kho <= 10
            else SUCCESS
        )

        ctk.CTkLabel(
            card,
            text=stock_text,
            text_color=stock_color,
            font=ctk.CTkFont(size=FS_SM)
        ).pack(pady=(4, 10))

        # CLICK
        card.bind(
            "<Button-1>",
            lambda e, product=p:
            self._select_product(product)
        )

        for child in card.winfo_children():
            child.bind(
                "<Button-1>",
                lambda e, product=p:
                self._select_product(product)
            )

        return card

    # =========================================================
    # SELECT
    # =========================================================
    def _select_product(self, p):

        self.selected_product = p

        self.lbl_name.configure(
            text=p.ten_sp
        )

        self.lbl_info.configure(
            text=(
                f"Mã SP: {p.ma_code}\n\n"
                f"Loại: {p.ten_loai or '---'}\n"
                f"Đơn vị: {p.don_vi or '---'}\n\n"
                f"Giá nhập: {p.fmt_gia_nhap()}\n"
                f"Giá bán: {p.fmt_gia_ban()}\n\n"
                f"Tồn kho: {p.ton_kho}"
            )
        )

        img_path = self._get_product_image(p.ma_sp)

        if img_path and os.path.exists(img_path):

            try:
                img = Image.open(img_path).convert("RGB")

                img.thumbnail((240, 240))

                ctk_img = ctk.CTkImage(
                    light_image=img,
                    size=(240, 240)
                )

                self.preview_img.configure(
                    image=ctk_img,
                    text=""
                )

                self.preview_img.image = ctk_img

            except:
                self.preview_img.configure(
                    image=None,
                    text="📷"
                )

        else:
            self.preview_img.configure(
                image=None,
                text=""
            )

        # highlight
        for ma_sp, card in self.product_cards.items():

            if ma_sp == p.ma_sp:

                card.configure(
                    border_color=PRIMARY,
                    border_width=2
                )

            else:

                card.configure(
                    border_color=BORDER,
                    border_width=1
                )

    # =========================================================
    # CRUD
    # =========================================================
    def _add_product(self):
        ProductDialog(
            self,
            None,
            self._load_products
        )

    def _edit_product(self):

        if not self.selected_product:

            messagebox.showwarning(
                "Chưa chọn",
                "Vui lòng chọn sản phẩm!"
            )
            return

        ProductDialog(
            self,
            self.selected_product,
            self._load_products
        )

    def _delete_product(self):

        if not self.selected_product:

            messagebox.showwarning(
                "Chưa chọn",
                "Vui lòng chọn sản phẩm!"
            )
            return

        p = self.selected_product

        if not messagebox.askyesno(
            "Xác nhận",
            f"Ẩn sản phẩm '{p.ten_sp}' ?"
        ):
            return

        ok, msg = svc.delete(p.ma_sp)

        if ok:

            messagebox.showinfo(
                "Thành công",
                msg
            )

            self.selected_product = None
            self._load_products()

        else:

            messagebox.showerror(
                "Lỗi",
                msg
            )

    # =========================================================
    # IMAGE
    # =========================================================
    def _get_product_image(self, ma_sp):

        try:

            from backend.database.connection import get_connection

            conn = get_connection()
            cur = conn.cursor()

            cur.execute(
                """
                SELECT hinh_anh
                FROM san_pham
                WHERE ma_sp=%s
                """,
                (ma_sp,)
            )

            row = cur.fetchone()

            conn.close()

            return row[0] if row else None

        except:
            return None


# =============================================================
# DIALOG
# =============================================================
class ProductDialog(ctk.CTkToplevel):

    def __init__(self, parent, product, callback):

        super().__init__(parent)

        self.product = product
        self.callback = callback
        self.img_path = None

        self.title(
            "Thêm sản phẩm"
            if not product
            else
            "Sửa sản phẩm"
        )

        self.geometry("520x760")

        self.configure(fg_color=CARD)

        self.grab_set()

        self._build()

        if product:
            self._fill()

    def _build(self):

        body = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent"
        )

        body.pack(
            fill="both",
            expand=True,
            padx=SP_LG,
            pady=SP_LG
        )

        def field(label, attr):

            ctk.CTkLabel(
                body,
                text=label,
                anchor="w",
                font=ctk.CTkFont(
                    size=FS_SM,
                    weight="bold"
                )
            ).pack(fill="x", pady=(8, 2))

            ent = ctk.CTkEntry(
                body,
                height=38
            )

            ent.pack(fill="x")

            setattr(self, attr, ent)

        field("Mã sản phẩm", "e_code")
        field("Tên sản phẩm", "e_name")
        field("Đơn vị", "e_unit")
        field("Giá nhập", "e_cost")
        field("Giá bán", "e_price")
        field("Tồn kho", "e_stock")

        # CATEGORY
        ctk.CTkLabel(
            body,
            text="Loại sản phẩm",
            anchor="w",
            font=ctk.CTkFont(
                size=FS_SM,
                weight="bold"
            )
        ).pack(fill="x", pady=(8, 2))

        cats = svc.get_categories()

        self.cat_map = {
            c["ten"]: c["ma"]
            for c in cats
        }

        self.cmb_cat = ctk.CTkComboBox(
            body,
            values=list(self.cat_map.keys())
        )

        self.cmb_cat.pack(fill="x")

        # IMAGE
        divider(body).pack(fill="x", pady=16)

        self.img_preview = ctk.CTkLabel(
            body,
            text="📷",
            width=180,
            height=180,
            fg_color=BG
        )

        self.img_preview.pack(pady=SP_SM)

        make_btn(
            body,
            "Chọn ảnh",
            self._pick_image,
            "ghost",
            icon="📂"
        ).pack(fill="x")

        divider(body).pack(fill="x", pady=16)

        make_btn(
            body,
            "Lưu sản phẩm",
            self._save,
            "primary",
            height=42,
            icon="💾"
        ).pack(fill="x")

    def _fill(self):

        p = self.product

        self.e_code.insert(0, p.ma_code)
        self.e_name.insert(0, p.ten_sp)
        self.e_unit.insert(0, p.don_vi or "")
        self.e_cost.insert(0, str(int(p.gia_nhap)))
        self.e_price.insert(0, str(int(p.gia_ban)))
        self.e_stock.insert(0, str(p.ton_kho))

        if p.ten_loai:
            self.cmb_cat.set(p.ten_loai)

    def _pick_image(self):

        path = filedialog.askopenfilename(
            title="Chọn ảnh",
            filetypes=[
                ("Ảnh", "*.png *.jpg *.jpeg")
            ]
        )

        if not path:
            return

        self.img_path = path

        img = Image.open(path).convert("RGB")

        img.thumbnail((180, 180))

        ctk_img = ctk.CTkImage(
            light_image=img,
            size=(180, 180)
        )

        self.img_preview.configure(
            image=ctk_img,
            text=""
        )

        self.img_preview.image = ctk_img

    def _save(self):

        try:

            p = Product(
                ma_sp=self.product.ma_sp if self.product else None,
                ma_code=self.e_code.get().strip(),
                ten_sp=self.e_name.get().strip(),
                don_vi=self.e_unit.get().strip(),
                gia_nhap=float(self.e_cost.get() or 0),
                gia_ban=float(self.e_price.get() or 0),
                ton_kho=int(self.e_stock.get() or 0),
                ma_loai=self.cat_map.get(self.cmb_cat.get())
            )

        except:

            messagebox.showerror(
                "Lỗi",
                "Dữ liệu không hợp lệ!"
            )
            return

        ok, msg = (
            svc.update(p)
            if self.product
            else svc.add(p)
        )

        if not ok:

            messagebox.showerror(
                "Lỗi",
                msg
            )

            return

        if self.img_path:

            self._save_image(
                p.ma_sp or _last_id(),
                self.img_path
            )

        messagebox.showinfo(
            "Thành công",
            msg
        )

        self.callback()

        self.destroy()

    def _save_image(self, ma_sp, src):

        try:

            import shutil

            from backend.database.connection import get_connection

            ext = os.path.splitext(src)[1]

            dst = os.path.join(
                IMG_DIR,
                f"sp_{ma_sp}{ext}"
            )

            shutil.copy2(src, dst)

            conn = get_connection()
            cur = conn.cursor()

            cur.execute(
                """
                UPDATE san_pham
                SET hinh_anh=%s
                WHERE ma_sp=%s
                """,
                (dst, ma_sp)
            )

            conn.commit()
            conn.close()

        except Exception as e:
            print(e)


def _last_id():

    try:

        from backend.database.connection import get_connection

        conn = get_connection()

        cur = conn.cursor()

        cur.execute(
            """
            SELECT ma_sp
            FROM san_pham
            ORDER BY ma_sp DESC
            LIMIT 1
            """
        )

        row = cur.fetchone()

        conn.close()

        return row[0] if row else 0

    except:
        return 0