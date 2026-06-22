from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import (
    Order, OrderItem, OrderStatus, DeliveryHandover,
    UrgencyLevel, HandoverStatus, Product,
)


URGENCY_LABELS = {
    UrgencyLevel.URGENT_SURGERY: "⚡手术急用",
    UrgencyLevel.SAME_DAY: "🔥今日必达",
    UrgencyLevel.NEXT_DELIVERY: "📦随常规配送",
    UrgencyLevel.NORMAL: "📋常规",
}

URGENCY_SORT_ORDER = {
    UrgencyLevel.URGENT_SURGERY: 0,
    UrgencyLevel.SAME_DAY: 1,
    UrgencyLevel.NEXT_DELIVERY: 2,
    UrgencyLevel.NORMAL: 3,
}


class DeliveryHandoverService:
    def __init__(self, db: Session):
        self.db = db

    def create_handover(
        self,
        order_id: int,
        urgency: UrgencyLevel,
        urgency_note: str = "",
    ) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        if order.status not in (OrderStatus.CONFIRMED, OrderStatus.STOCKOUT_HANDLING):
            return {"error": f"订单状态为 {order.status.value}，尚未确认，无法创建配送交接"}

        existing = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if existing:
            return {"error": "该订单已存在配送交接记录，请使用更新接口"}

        handover = DeliveryHandover(
            order_id=order_id,
            urgency=urgency,
            urgency_note=urgency_note,
            handover_status=HandoverStatus.PENDING,
        )
        self.db.add(handover)

        order.status = OrderStatus.DELIVERING
        self.db.commit()
        self.db.refresh(handover)

        return self._format_handover(handover, order)

    def get_handover(self, order_id: int) -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        order = self.db.query(Order).filter(Order.id == order_id).first()
        return self._format_handover(handover, order)

    def get_handover_list(
        self,
        status: Optional[HandoverStatus] = None,
        urgency: Optional[UrgencyLevel] = None,
    ) -> dict:
        query = self.db.query(DeliveryHandover)

        if status:
            query = query.filter(DeliveryHandover.handover_status == status)
        if urgency:
            query = query.filter(DeliveryHandover.urgency == urgency)

        handovers = query.all()
        results = []
        for h in handovers:
            order = self.db.query(Order).filter(Order.id == h.order_id).first()
            if order:
                results.append(self._format_handover(h, order))

        results.sort(key=lambda x: URGENCY_SORT_ORDER.get(
            UrgencyLevel(x["urgency"]), 99
        ))

        return {
            "total": len(results),
            "handovers": results,
        }

    def update_urgency(
        self,
        order_id: int,
        urgency: UrgencyLevel,
        urgency_note: str = "",
    ) -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        handover.urgency = urgency
        if urgency_note:
            handover.urgency_note = urgency_note

        self.db.commit()
        self.db.refresh(handover)

        order = self.db.query(Order).filter(Order.id == order_id).first()
        return self._format_handover(handover, order)

    def advance_status(self, order_id: int, note: str = "") -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        transitions = {
            HandoverStatus.PENDING: HandoverStatus.WAREHOUSE_RECEIVED,
            HandoverStatus.WAREHOUSE_RECEIVED: HandoverStatus.PACKED,
            HandoverStatus.PACKED: HandoverStatus.DRIVER_PICKED_UP,
            HandoverStatus.DRIVER_PICKED_UP: HandoverStatus.DELIVERED,
        }

        current = handover.handover_status
        if current == HandoverStatus.DELIVERED:
            return {"error": "订单已签收，无法继续流转"}

        next_status = transitions.get(current)
        if not next_status:
            return {"error": f"无法从 {current.value} 状态继续流转"}

        handover.handover_status = next_status

        if next_status == HandoverStatus.PACKED:
            handover.packed_at = datetime.utcnow()
            if note:
                handover.warehouse_note = note
        elif next_status == HandoverStatus.DRIVER_PICKED_UP:
            handover.picked_up_at = datetime.utcnow()
            if note:
                handover.driver_note = note
        elif next_status == HandoverStatus.DELIVERED:
            handover.delivered_at = datetime.utcnow()
            order = self.db.query(Order).filter(Order.id == order_id).first()
            if order:
                order.status = OrderStatus.COMPLETED

        self.db.commit()
        self.db.refresh(handover)

        order = self.db.query(Order).filter(Order.id == order_id).first()
        return self._format_handover(handover, order)

    def add_warehouse_note(self, order_id: int, note: str) -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        existing = handover.warehouse_note or ""
        handover.warehouse_note = f"{existing}\n{note}".strip() if existing else note
        self.db.commit()

        order = self.db.query(Order).filter(Order.id == order_id).first()
        return self._format_handover(handover, order)

    def add_driver_note(self, order_id: int, note: str) -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        existing = handover.driver_note or ""
        handover.driver_note = f"{existing}\n{note}".strip() if existing else note
        self.db.commit()

        order = self.db.query(Order).filter(Order.id == order_id).first()
        return self._format_handover(handover, order)

    def generate_delivery_sheet(self, order_id: int) -> dict:
        handover = self.db.query(DeliveryHandover).filter(
            DeliveryHandover.order_id == order_id
        ).first()
        if not handover:
            return {"error": "配送交接记录不存在"}

        order = self.db.query(Order).filter(Order.id == order_id).first()
        items = self.db.query(OrderItem).filter(OrderItem.order_id == order_id).all()

        item_lines = []
        for item in items:
            product = self.db.query(Product).filter(Product.id == item.product_id).first() if item.product_id else None
            display = product.display_name if product else f"{item.standard_name} {item.standard_spec}"
            item_lines.append(f"  {display} × {item.quantity}{item.unit}")

        urgency_label = URGENCY_LABELS.get(handover.urgency, "常规")

        sheet_lines = [
            f"========== 配送交接单 ==========",
            f"订单号: {order.order_no}",
            f"紧急程度: {urgency_label}",
        ]

        if handover.urgency_note:
            sheet_lines.append(f"紧急说明: {handover.urgency_note}")

        if order.clinic:
            sheet_lines.append(f"收货诊所: {order.clinic.name}")
            if order.clinic.address:
                sheet_lines.append(f"地址: {order.clinic.address}")
            if order.clinic.contact_person:
                sheet_lines.append(f"联系人: {order.clinic.contact_person}")
            if order.clinic.phone:
                sheet_lines.append(f"电话: {order.clinic.phone}")

        sheet_lines.append("")
        sheet_lines.append("【发货明细】")
        sheet_lines.extend(item_lines)

        if handover.warehouse_note:
            sheet_lines.append("")
            sheet_lines.append(f"【仓库备注】{handover.warehouse_note}")

        if handover.driver_note:
            sheet_lines.append(f"【司机备注】{handover.driver_note}")

        sheet_lines.append("================================")

        return {
            "order_id": order_id,
            "order_no": order.order_no,
            "urgency": handover.urgency.value,
            "urgency_label": urgency_label,
            "delivery_sheet": "\n".join(sheet_lines),
        }

    def _format_handover(self, handover: DeliveryHandover, order: Order) -> dict:
        clinic_info = {}
        if order.clinic:
            clinic_info = {
                "name": order.clinic.name,
                "contact": order.clinic.contact_person,
                "phone": order.clinic.phone,
                "address": order.clinic.address,
            }

        items_count = order.total_items
        urgency_label = URGENCY_LABELS.get(handover.urgency, "常规")

        return {
            "handover_id": handover.id,
            "order_id": handover.order_id,
            "order_no": order.order_no,
            "urgency": handover.urgency.value,
            "urgency_label": urgency_label,
            "urgency_note": handover.urgency_note,
            "handover_status": handover.handover_status.value,
            "warehouse_note": handover.warehouse_note,
            "driver_note": handover.driver_note,
            "items_count": items_count,
            "clinic": clinic_info,
            "packed_at": handover.packed_at.isoformat() if handover.packed_at else None,
            "picked_up_at": handover.picked_up_at.isoformat() if handover.picked_up_at else None,
            "delivered_at": handover.delivered_at.isoformat() if handover.delivered_at else None,
            "created_at": handover.created_at.isoformat() if handover.created_at else None,
        }
