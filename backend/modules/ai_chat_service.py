# backend/modules/ai_chat_service.py
# ================================================================
# Trợ lý AI offline cho cửa hàng VPP.
# Không gọi API ngoài: đọc câu hỏi, bắt từ khóa tiếng Việt và query MySQL.
# ================================================================

from datetime import date
import unicodedata

from backend.database.connection import get_connection


def get_quick_questions() -> list[str]:
    return [
        "Tình hình cửa hàng hôm nay thế nào?",
        "Hôm nay doanh thu bao nhiêu?",
        "Sản phẩm nào cần nhập thêm?",
        "Sản phẩm nào bán không có lãi?",
        "Top sản phẩm bán chạy là gì?",
        "Tổng khách hàng hiện tại?",
    ]


def get_ai_overview() -> dict:
    dashboard = _dashboard()
    low_stock = _low_stock_products(limit=5)
    price_warnings = _pricing_warnings(limit=5)
    top_products = _top_products(limit=5)

    health = _health_score(
        dashboard.get("tong_sp", 0),
        len(low_stock),
        len(price_warnings),
    )

    recommendations = []
    if low_stock:
        recommendations.append(
            f"Ưu tiên nhập {low_stock[0]['ten_sp']} vì tồn kho chỉ còn "
            f"{low_stock[0]['ton_kho']}."
        )
    if price_warnings:
        recommendations.append(
            f"Kiểm tra giá bán của {price_warnings[0]['ten_sp']} vì đang "
            "không có lãi hoặc lãi âm."
        )
    if top_products:
        recommendations.append(
            f"Mặt hàng nổi bật: {top_products[0]['ten_sp']} đã bán "
            f"{top_products[0]['so_luong']} sản phẩm."
        )
    if not recommendations:
        recommendations.append("Dữ liệu hiện tại ổn, chưa có cảnh báo lớn.")

    return {
        "health": health,
        "dashboard": dashboard,
        "low_stock": low_stock,
        "price_warnings": price_warnings,
        "top_products": top_products,
        "recommendations": recommendations,
    }


def answer_question(question: str) -> str:
    q = _normalize(question)
    if not q:
        return "Bạn cứ hỏi về doanh thu, tồn kho, sản phẩm, khách hàng hoặc nhập hàng nhé."

    if _has(q, "giup", "huong dan", "hoi duoc gi"):
        return _help_text()

    if _has(q, "tong quan", "tinh hinh", "hom nay the nao", "bao cao nhanh"):
        return _answer_overview()

    if _has(q, "doanh thu", "ban duoc bao nhieu", "tien hom nay", "hoa don hom nay"):
        return _answer_revenue_today()

    if _has(q, "sap het", "can nhap", "nhap them", "ton kho thap", "het hang"):
        return _answer_low_stock()

    if _has(q, "khong co lai", "lo", "lai am", "gia ban", "loi nhuan thap"):
        return _answer_pricing()

    if _has(q, "ban chay", "ban nhieu", "top san pham", "mat hang hot"):
        return _answer_top_products()

    if _has(q, "khach hang", "tong khach", "bao nhieu khach"):
        return _answer_customers()

    if _has(q, "nhan vien", "tai khoan"):
        return _answer_staff()

    return (
        "Mình chưa hiểu chính xác câu này. Bạn có thể hỏi kiểu:\n"
        "- Hôm nay doanh thu bao nhiêu?\n"
        "- Sản phẩm nào cần nhập thêm?\n"
        "- Sản phẩm nào bán không có lãi?\n"
        "- Top sản phẩm bán chạy là gì?"
    )


def _answer_overview() -> str:
    data = get_ai_overview()
    d = data["dashboard"]
    lines = [
        "Tổng quan hôm nay:",
        f"- Điểm vận hành: {data['health']}/100",
        f"- Hóa đơn hôm nay: {d.get('so_hoa_don', 0)}",
        f"- Doanh thu hôm nay: {_money(d.get('doanh_thu', 0))}",
        f"- Sản phẩm đang bán: {d.get('tong_sp', 0)}",
        f"- Sản phẩm cần nhập thêm: {len(data['low_stock'])}",
        f"- Cảnh báo giá bán: {len(data['price_warnings'])}",
        "",
        "Gợi ý:",
    ]
    lines.extend(f"- {item}" for item in data["recommendations"])
    return "\n".join(lines)


def _answer_revenue_today() -> str:
    d = _dashboard()
    return (
        f"Hôm nay có {d.get('so_hoa_don', 0)} hóa đơn, "
        f"doanh thu {_money(d.get('doanh_thu', 0))}."
    )


def _answer_low_stock() -> str:
    rows = _low_stock_products(limit=10)
    if not rows:
        return "Hiện chưa có sản phẩm nào dưới ngưỡng tồn kho cảnh báo."
    lines = ["Các sản phẩm nên nhập thêm:"]
    for item in rows:
        suggested = max(10, 30 - int(item["ton_kho"] or 0))
        lines.append(
            f"- {item['ma_code']} - {item['ten_sp']}: còn {item['ton_kho']}, "
            f"gợi ý nhập khoảng {suggested}."
        )
    return "\n".join(lines)


def _answer_pricing() -> str:
    rows = _pricing_warnings(limit=10)
    if not rows:
        return "Chưa thấy sản phẩm nào có giá bán thấp hơn hoặc bằng giá nhập."
    lines = ["Các sản phẩm cần kiểm tra giá bán:"]
    for item in rows:
        lines.append(
            f"- {item['ma_code']} - {item['ten_sp']}: nhập {_money(item['gia_nhap'])}, "
            f"bán {_money(item['gia_ban'])}, chênh {_money(item['chenh_lech'])}."
        )
    return "\n".join(lines)


def _answer_top_products() -> str:
    rows = _top_products(limit=10)
    if not rows:
        return "Chưa có dữ liệu bán hàng để xếp hạng sản phẩm bán chạy."
    lines = ["Top sản phẩm bán chạy:"]
    for index, item in enumerate(rows, 1):
        lines.append(
            f"{index}. {item['ten_sp']}: bán {item['so_luong']} sản phẩm, "
            f"doanh thu {_money(item['doanh_thu'])}."
        )
    return "\n".join(lines)


def _answer_customers() -> str:
    count = _scalar("SELECT COUNT(*) FROM khach_hang", 0)
    return f"Hiện hệ thống có {count} khách hàng."


def _answer_staff() -> str:
    active = _scalar(
        "SELECT COUNT(*) FROM nhan_vien WHERE COALESCE(trang_thai, 1)=1", 0
    )
    total = _scalar("SELECT COUNT(*) FROM nhan_vien", 0)
    return f"Hệ thống có {total} nhân viên, trong đó {active} tài khoản đang hoạt động."


def _help_text() -> str:
    return (
        "Bạn có thể hỏi mình các câu về cửa hàng như:\n"
        "- Tình hình cửa hàng hôm nay thế nào?\n"
        "- Hôm nay doanh thu bao nhiêu?\n"
        "- Sản phẩm nào cần nhập thêm?\n"
        "- Sản phẩm nào bán không có lãi?\n"
        "- Top sản phẩm bán chạy là gì?\n"
        "- Tổng khách hàng hiện tại?"
    )


def _dashboard() -> dict:
    date_col = _invoice_date_col()
    rows = _rows(f"""
        SELECT COUNT(*), COALESCE(SUM(thanh_toan), 0)
        FROM hoa_don
        WHERE DATE({date_col}) = CURDATE()
    """)
    so_hoa_don, doanh_thu = rows[0] if rows else (0, 0)
    tong_sp = _scalar(
        "SELECT COUNT(*) FROM san_pham WHERE COALESCE(trang_thai,1)=1", 0
    )
    tong_kh = _scalar("SELECT COUNT(*) FROM khach_hang", 0)
    gia_tri_kho = _scalar("""
        SELECT COALESCE(SUM(ton_kho * gia_nhap), 0)
        FROM san_pham
        WHERE COALESCE(trang_thai,1)=1
    """, 0)
    return {
        "so_hoa_don": int(so_hoa_don or 0),
        "doanh_thu": float(doanh_thu or 0),
        "tong_sp": int(tong_sp or 0),
        "tong_kh": int(tong_kh or 0),
        "gia_tri_kho": float(gia_tri_kho or 0),
    }


def _low_stock_products(limit: int = 10) -> list[dict]:
    threshold = _stock_threshold()
    rows = _rows("""
        SELECT ma_code, ten_sp, ton_kho, gia_nhap
        FROM san_pham
        WHERE COALESCE(trang_thai,1)=1 AND ton_kho <= %s
        ORDER BY ton_kho ASC, ten_sp ASC
        LIMIT %s
    """, (threshold, limit))
    return [
        {
            "ma_code": row[0],
            "ten_sp": row[1],
            "ton_kho": int(row[2] or 0),
            "gia_nhap": float(row[3] or 0),
        }
        for row in rows
    ]


def _pricing_warnings(limit: int = 10) -> list[dict]:
    rows = _rows("""
        SELECT ma_code, ten_sp, gia_nhap, gia_ban, gia_ban - gia_nhap
        FROM san_pham
        WHERE COALESCE(trang_thai,1)=1
          AND gia_nhap > 0
          AND gia_ban <= gia_nhap
        ORDER BY gia_ban - gia_nhap ASC, ten_sp ASC
        LIMIT %s
    """, (limit,))
    return [
        {
            "ma_code": row[0],
            "ten_sp": row[1],
            "gia_nhap": float(row[2] or 0),
            "gia_ban": float(row[3] or 0),
            "chenh_lech": float(row[4] or 0),
        }
        for row in rows
    ]


def _top_products(limit: int = 10) -> list[dict]:
    rows = _rows("""
        SELECT sp.ten_sp,
               COALESCE(SUM(ct.so_luong), 0) AS so_luong,
               COALESCE(SUM(ct.so_luong * ct.don_gia), 0) AS doanh_thu
        FROM chi_tiet_hoa_don ct
        JOIN san_pham sp ON sp.ma_sp = ct.ma_sp
        GROUP BY sp.ma_sp, sp.ten_sp
        ORDER BY so_luong DESC, doanh_thu DESC
        LIMIT %s
    """, (limit,))
    return [
        {
            "ten_sp": row[0],
            "so_luong": int(row[1] or 0),
            "doanh_thu": float(row[2] or 0),
        }
        for row in rows
    ]


def _invoice_date_col() -> str:
    rows = _rows("""
        SELECT COLUMN_NAME
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE()
          AND TABLE_NAME='hoa_don'
          AND COLUMN_NAME IN ('ngay_ban', 'created_at', 'ngay_tao')
        LIMIT 1
    """)
    return rows[0][0] if rows else "ngay_tao"


def _stock_threshold() -> int:
    try:
        value = int(_scalar(
            "SELECT gia_tri FROM cau_hinh WHERE ten_khoa='canh_bao_ton_kho'",
            10,
        ))
        return max(1, value)
    except Exception:
        return 10


def _health_score(total_products: int, low_stock_count: int,
                  price_warning_count: int) -> int:
    if total_products <= 0:
        return 0
    stock_penalty = min(50, int(low_stock_count / total_products * 100))
    price_penalty = min(30, price_warning_count * 10)
    return max(0, 100 - stock_penalty - price_penalty)


def _rows(sql: str, params: tuple = ()) -> list:
    conn = get_connection()
    if not conn:
        return []
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    except Exception as exc:
        print(f"[AI_CHAT] {exc}")
        return []
    finally:
        conn.close()


def _scalar(sql: str, default=0):
    rows = _rows(sql)
    if not rows:
        return default
    return rows[0][0] if rows[0] else default


def _normalize(text: str) -> str:
    text = (text or "").strip().lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")


def _has(text: str, *patterns: str) -> bool:
    return any(pattern in text for pattern in patterns)


def _money(value) -> str:
    return f"{float(value or 0):,.0f}đ"
