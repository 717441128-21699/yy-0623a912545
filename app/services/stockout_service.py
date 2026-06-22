from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import (
    Product, OrderItem, Order, OrderStatus,
    StockoutResolution, StockoutAction, ProductCategory,
)


class StockoutReplyService:
    def __init__(self, db: Session):
        self.db = db

    def get_stockout_items(self, order_id: int) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        items = self.db.query(OrderItem).filter(
            OrderItem.order_id == order_id,
            OrderItem.is_stockout == True,
        ).all()

        stockout_details = []
        for item in items:
            product = None
            substitutes = []
            if item.product_id:
                product = self.db.query(Product).filter(Product.id == item.product_id).first()
                if product:
                    substitutes = self._find_substitutes(product)

            resolution = self.db.query(StockoutResolution).filter(
                StockoutResolution.order_item_id == item.id
            ).first()

            stockout_details.append({
                "item_id": item.id,
                "raw_text": item.raw_text,
                "standard_name": item.standard_name,
                "standard_spec": item.standard_spec,
                "standard_model": item.standard_model,
                "quantity": item.quantity,
                "unit": item.unit,
                "product_display": product.display_name if product else item.standard_name,
                "current_stock": product.stock_qty if product else 0,
                "shortage_qty": item.quantity - (product.stock_qty if product else 0),
                "substitutes": substitutes,
                "resolution": self._format_resolution(resolution) if resolution else None,
            })

        return {
            "order_id": order_id,
            "order_no": order.order_no,
            "stockout_count": len(stockout_details),
            "stockout_items": stockout_details,
        }

    def _find_substitutes(self, product: Product) -> List[dict]:
        candidates = self.db.query(Product).filter(
            Product.category == product.category,
            Product.id != product.id,
            Product.stock_qty > 0,
            Product.is_active == True,
        ).all()

        substitutes = []
        for c in candidates:
            same_spec = c.spec == product.spec
            substitutes.append({
                "product_id": c.id,
                "display_name": c.display_name,
                "brand": c.brand,
                "spec": c.spec,
                "model": c.model,
                "stock_qty": c.stock_qty,
                "price": c.price,
                "spec_match": same_spec,
            })

        substitutes.sort(key=lambda x: (0 if x["spec_match"] else 1, -x["stock_qty"]))
        return substitutes[:5]

    def resolve_stockout(
        self,
        order_item_id: int,
        action: StockoutAction,
        substitute_product_id: Optional[int] = None,
        expected_restock_date: Optional[str] = None,
        split_note: Optional[str] = None,
    ) -> dict:
        item = self.db.query(OrderItem).filter(OrderItem.id == order_item_id).first()
        if not item:
            return {"error": "订单行不存在"}

        if not item.is_stockout:
            return {"error": "该订单行不缺货，无需处理"}

        existing = self.db.query(StockoutResolution).filter(
            StockoutResolution.order_item_id == order_item_id
        ).first()
        if existing:
            self.db.delete(existing)
            self.db.flush()

        resolution = StockoutResolution(
            order_item_id=order_item_id,
            action=action,
            substitute_product_id=substitute_product_id if action == StockoutAction.SUBSTITUTE else None,
            expected_restock_date=expected_restock_date or "" if action == StockoutAction.WAIT_RESTOCK else "",
            split_note=split_note or "" if action == StockoutAction.SPLIT_SHIP else "",
        )

        resolution.reply_text = self._generate_reply_text(item, resolution)
        self.db.add(resolution)

        order = self.db.query(Order).filter(Order.id == item.order_id).first()
        if order and order.status == OrderStatus.ORGANIZED:
            order.status = OrderStatus.STOCKOUT_HANDLING

        self.db.commit()
        self.db.refresh(resolution)

        return {
            "resolution_id": resolution.id,
            "order_item_id": order_item_id,
            "action": action.value,
            "reply_text": resolution.reply_text,
            "message": "缺货处理方案已保存",
        }

    def batch_resolve(self, order_id: int, resolutions: List[dict]) -> dict:
        results = []
        for r in resolutions:
            result = self.resolve_stockout(
                order_item_id=r["order_item_id"],
                action=StockoutAction(r["action"]),
                substitute_product_id=r.get("substitute_product_id"),
                expected_restock_date=r.get("expected_restock_date"),
                split_note=r.get("split_note"),
            )
            results.append(result)

        return {
            "order_id": order_id,
            "resolved_count": len(results),
            "results": results,
        }

    def generate_order_reply(self, order_id: int) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        items = self.db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
        in_stock_items = [i for i in items if not i.is_stockout]
        stockout_items = [i for i in items if i.is_stockout]

        reply_parts = []

        if in_stock_items:
            reply_parts.append("【可发货明细】")
            for item in in_stock_items:
                product = self.db.query(Product).filter(Product.id == item.product_id).first() if item.product_id else None
                display = product.display_name if product else f"{item.standard_name} {item.standard_spec}"
                reply_parts.append(f"  ✓ {display} × {item.quantity}{item.unit}")

        if stockout_items:
            reply_parts.append("")
            reply_parts.append("【缺货处理方案】")
            for item in stockout_items:
                product = self.db.query(Product).filter(Product.id == item.product_id).first() if item.product_id else None
                display = product.display_name if product else f"{item.standard_name} {item.standard_spec}"
                resolution = self.db.query(StockoutResolution).filter(
                    StockoutResolution.order_item_id == item.id
                ).first()

                reply_parts.append(f"  ✗ {display} × {item.quantity}{item.unit} — 缺货")
                if resolution and resolution.reply_text:
                    reply_parts.append(f"    → {resolution.reply_text}")

        full_reply = "\n".join(reply_parts)

        return {
            "order_id": order_id,
            "order_no": order.order_no,
            "reply_text": full_reply,
            "in_stock_count": len(in_stock_items),
            "stockout_count": len(stockout_items),
        }

    def confirm_stockout_resolutions(self, order_id: int) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        resolutions = self.db.query(StockoutResolution).join(OrderItem).filter(
            OrderItem.order_id == order_id
        ).all()

        for r in resolutions:
            r.is_confirmed = True
            if r.action == StockoutAction.SUBSTITUTE and r.substitute_product_id:
                item = self.db.query(OrderItem).filter(OrderItem.id == r.order_item_id).first()
                if item:
                    item.product_id = r.substitute_product_id
                    sub_product = self.db.query(Product).filter(Product.id == r.substitute_product_id).first()
                    if sub_product:
                        item.standard_name = sub_product.name
                        item.standard_spec = sub_product.spec
                        item.standard_model = sub_product.model
                        item.unit = sub_product.unit
                        item.is_stockout = False

        order.status = OrderStatus.CONFIRMED
        self.db.commit()

        return {
            "order_id": order_id,
            "status": order.status.value,
            "confirmed_resolutions": len(resolutions),
            "message": "缺货方案已确认，订单已进入待配送状态",
        }

    def _generate_reply_text(self, item: OrderItem, resolution: StockoutResolution) -> str:
        product = self.db.query(Product).filter(Product.id == item.product_id).first() if item.product_id else None
        display = product.display_name if product else f"{item.standard_name} {item.standard_spec}"

        if resolution.action == StockoutAction.SUBSTITUTE:
            sub_product = self.db.query(Product).filter(
                Product.id == resolution.substitute_product_id
            ).first() if resolution.substitute_product_id else None
            if sub_product:
                return f"建议用 {sub_product.display_name} 替代{display}，库存充足({sub_product.stock_qty}{sub_product.unit})"
            return "替代产品信息缺失"

        elif resolution.action == StockoutAction.WAIT_RESTOCK:
            date_str = resolution.expected_restock_date or "待定"
            return f"{display} 预计 {date_str} 补货到库，届时优先发货"

        elif resolution.action == StockoutAction.SPLIT_SHIP:
            note = resolution.split_note or "先发有货部分"
            return f"{display} 拆单发货：{note}"

        return "未指定处理方式"

    def _format_resolution(self, resolution: StockoutResolution) -> dict:
        sub_display = None
        if resolution.substitute_product_id:
            sub = self.db.query(Product).filter(Product.id == resolution.substitute_product_id).first()
            if sub:
                sub_display = sub.display_name

        return {
            "id": resolution.id,
            "action": resolution.action.value,
            "substitute_product": sub_display,
            "expected_restock_date": resolution.expected_restock_date,
            "split_note": resolution.split_note,
            "reply_text": resolution.reply_text,
            "is_confirmed": resolution.is_confirmed,
        }
