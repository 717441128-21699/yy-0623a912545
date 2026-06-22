import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Order, OrderSource, OrderStatus, Clinic
from app.schemas import CreateOrderRequest, OrderResponse
from app.services.organize_service import OrderOrganizeService

router = APIRouter(prefix="/orders", tags=["订单管理"])


def _generate_order_no() -> str:
    return f"DO{uuid.uuid4().hex[:10].upper()}"


@router.post("", response_model=OrderResponse, summary="创建订单")
def create_order(req: CreateOrderRequest, db: Session = Depends(get_db)):
    clinic = db.query(Clinic).filter(Clinic.id == req.clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="诊所不存在")

    order = Order(
        order_no=_generate_order_no(),
        clinic_id=req.clinic_id,
        source=req.source,
        raw_text=req.raw_text,
        notes=req.notes,
        status=OrderStatus.DRAFT,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    return OrderResponse(
        id=order.id,
        order_no=order.order_no,
        clinic_id=order.clinic_id,
        source=order.source.value,
        status=order.status.value,
        raw_text=order.raw_text,
        notes=order.notes,
        created_at=order.created_at.isoformat() if order.created_at else None,
    )


@router.get("", summary="获取订单列表")
def list_orders(
    status: str = None,
    source: str = None,
    db: Session = Depends(get_db),
):
    query = db.query(Order)

    if status:
        try:
            query = query.filter(Order.status == OrderStatus(status))
        except ValueError:
            pass
    if source:
        try:
            query = query.filter(Order.source == OrderSource(source))
        except ValueError:
            pass

    orders = query.order_by(Order.created_at.desc()).all()
    return [
        {
            "id": o.id,
            "order_no": o.order_no,
            "clinic_id": o.clinic_id,
            "clinic_name": o.clinic.name if o.clinic else "",
            "source": o.source.value,
            "status": o.status.value,
            "raw_text": o.raw_text[:80],
            "total_items": o.total_items,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in orders
    ]


@router.get("/{order_id}", summary="获取订单详情")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    items = []
    for item in order.items:
        items.append({
            "id": item.id,
            "product_id": item.product_id,
            "raw_text": item.raw_text,
            "standard_name": item.standard_name,
            "standard_spec": item.standard_spec,
            "standard_model": item.standard_model,
            "quantity": item.quantity,
            "unit": item.unit,
            "is_stockout": item.is_stockout,
            "ambiguity_flag": item.ambiguity_flag,
            "ambiguity_detail": item.ambiguity_detail,
        })

    delivery_info = None
    if order.delivery:
        d = order.delivery
        delivery_info = {
            "urgency": d.urgency.value,
            "urgency_note": d.urgency_note,
            "handover_status": d.handover_status.value,
        }

    return {
        "id": order.id,
        "order_no": order.order_no,
        "clinic_id": order.clinic_id,
        "clinic_name": order.clinic.name if order.clinic else "",
        "source": order.source.value,
        "status": order.status.value,
        "raw_text": order.raw_text,
        "notes": order.notes,
        "items": items,
        "delivery": delivery_info,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
    }
