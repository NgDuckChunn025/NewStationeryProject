# backend/modules/ai_assistant_service.py
# ================================================================
# Rule-based AI assistant: phân tích tồn kho, giá bán và ưu tiên nhập hàng.
# Không phụ thuộc API ngoài, có thể nâng cấp sang LLM/predictive model sau.
# ================================================================

from backend.modules import product_service


def get_ai_insights() -> dict:
    """
    Trả dữ liệu cho màn Trợ lý AI.
    Output tập trung vào các quyết định vận hành dễ hành động:
      - sản phẩm cần nhập
      - cảnh báo biên lợi nhuận
      - điểm sức khỏe vận hành
      - gợi ý ưu tiên hôm nay
    """
    try:
        products = product_service.get_all()
    except Exception as exc:
        return _empty_state(str(exc))

    threshold = _low_stock_threshold()
    active_count = len(products)
    low_stock = sorted(
        [p for p in products if p.ton_kho <= threshold],
        key=lambda p: (p.ton_kho, p.ten_sp.lower()),
    )
    pricing_warnings = sorted(
        [p for p in products if p.gia_ban <= p.gia_nhap],
        key=lambda p: (p.gia_ban - p.gia_nhap, p.ten_sp.lower()),
    )
    thin_margin = sorted(
        [p for p in products if p.gia_nhap > 0 and 0 < p.ty_le_loi_nhuan < 15],
        key=lambda p: (p.ty_le_loi_nhuan, p.ten_sp.lower()),
    )

    inventory_value = sum(p.ton_kho * p.gia_nhap for p in products)
    health_score = _health_score(active_count, len(low_stock), len(pricing_warnings))
    reorder_plan = [_reorder_row(p, threshold) for p in low_stock[:12]]

    return {
        "health_score": health_score,
        "active_products": active_count,
        "low_stock_count": len(low_stock),
        "pricing_warning_count": len(pricing_warnings),
        "thin_margin_count": len(thin_margin),
        "inventory_value": inventory_value,
        "reorder_plan": reorder_plan,
        "pricing_warnings": [_pricing_row(p) for p in pricing_warnings[:10]],
        "recommendations": _recommendations(
            low_stock, pricing_warnings, thin_margin, active_count, threshold
        ),
    }


def _low_stock_threshold() -> int:
    try:
        from backend.modules.config_service import get_int

        return max(1, get_int("canh_bao_ton_kho", 10))
    except Exception:
        return 10


def _health_score(active_count: int, low_stock_count: int,
                  pricing_warning_count: int) -> int:
    if active_count <= 0:
        return 0
    low_penalty = min(55, int(low_stock_count / active_count * 100))
    price_penalty = min(35, pricing_warning_count * 10)
    return max(0, 100 - low_penalty - price_penalty)


def _reorder_row(product, threshold: int) -> dict:
    target_stock = max(threshold * 3, 15)
    suggested_qty = max(target_stock - product.ton_kho, threshold)
    estimated_cost = suggested_qty * product.gia_nhap
    priority = "Cao" if product.ton_kho <= 0 else "Vừa"
    return {
        "ma_sp": product.ma_code,
        "ten_sp": product.ten_sp,
        "ton_kho": product.ton_kho,
        "goi_y_nhap": int(suggested_qty),
        "du_kien_chi": estimated_cost,
        "uu_tien": priority,
    }


def _pricing_row(product) -> dict:
    return {
        "ma_sp": product.ma_code,
        "ten_sp": product.ten_sp,
        "gia_nhap": product.gia_nhap,
        "gia_ban": product.gia_ban,
        "chenh_lech": product.gia_ban - product.gia_nhap,
    }


def _recommendations(low_stock, pricing_warnings, thin_margin,
                     active_count: int, threshold: int) -> list[dict]:
    items = []
    if low_stock:
        items.append({
            "type": "stock",
            "priority": "Cao",
            "title": f"{len(low_stock)} sản phẩm dưới ngưỡng tồn kho",
            "detail": (
                f"Ưu tiên nhập các mặt hàng còn <= {threshold}. "
                f"Sản phẩm cần xử lý trước: {low_stock[0].ten_sp}."
            ),
            "action": "Tạo phiếu nhập kho hoặc liên hệ nhà cung cấp.",
        })
    if pricing_warnings:
        items.append({
            "type": "price",
            "priority": "Cao",
            "title": f"{len(pricing_warnings)} sản phẩm bán không có lãi",
            "detail": (
                f"{pricing_warnings[0].ten_sp} đang có giá bán <= giá nhập. "
                "Cần cập nhật giá hoặc kiểm tra dữ liệu nhập."
            ),
            "action": "Rà soát giá bán trong màn Sản phẩm.",
        })
    if thin_margin:
        items.append({
            "type": "margin",
            "priority": "Vừa",
            "title": f"{len(thin_margin)} sản phẩm biên lợi nhuận thấp",
            "detail": "Các mặt hàng dưới 15% lợi nhuận dễ làm giảm hiệu quả bán hàng.",
            "action": "Tăng giá nhẹ hoặc đàm phán lại giá nhập.",
        })
    if not items and active_count > 0:
        items.append({
            "type": "stable",
            "priority": "Tốt",
            "title": "Danh mục đang ổn định",
            "detail": "Không có cảnh báo nghiêm trọng về tồn kho hoặc giá bán.",
            "action": "Tiếp tục theo dõi doanh thu và sản phẩm bán chạy.",
        })
    if active_count == 0:
        items.append({
            "type": "empty",
            "priority": "Cần dữ liệu",
            "title": "Chưa có sản phẩm để phân tích",
            "detail": "Thêm sản phẩm trước để trợ lý tạo gợi ý vận hành.",
            "action": "Mở màn Sản phẩm và tạo danh mục đầu tiên.",
        })
    return items


def _empty_state(error: str = "") -> dict:
    return {
        "health_score": 0,
        "active_products": 0,
        "low_stock_count": 0,
        "pricing_warning_count": 0,
        "thin_margin_count": 0,
        "inventory_value": 0,
        "reorder_plan": [],
        "pricing_warnings": [],
        "recommendations": [{
            "type": "error",
            "priority": "Lỗi dữ liệu",
            "title": "Chưa đọc được dữ liệu phân tích",
            "detail": error or "Kiểm tra kết nối database và dữ liệu sản phẩm.",
            "action": "Khởi động MySQL rồi tải lại màn này.",
        }],
    }
