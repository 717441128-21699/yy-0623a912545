from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.schemas import OrganizeRequest, ConfirmOrganizeRequest
from app.services.organize_service import OrderOrganizeService
from app.models import Order
from sqlalchemy.orm import Session

router = APIRouter(prefix="/organize", tags=["订单整理"])


@router.post("/{order_id}/parse", summary="解析原始订货文本")
def parse_order_text(order_id: int, db: Session = Depends(get_db)):
    service = OrderOrganizeService(db)
    result = service.organize_raw_order(order_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{order_id}/confirm", summary="确认整理结果")
def confirm_organized_items(
    order_id: int,
    req: ConfirmOrganizeRequest,
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    service = OrderOrganizeService(db)
    items_data = [item.dict() for item in req.items]
    result = service.confirm_organized_items(order_id, items_data)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
