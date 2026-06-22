from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.schemas import StockoutResolveRequest, BatchStockoutResolveRequest
from app.services.stockout_service import StockoutReplyService
from app.models import Order, StockoutAction
from sqlalchemy.orm import Session

router = APIRouter(prefix="/stockout", tags=["缺货回复"])


@router.get("/{order_id}/items", summary="获取订单缺货项")
def get_stockout_items(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    service = StockoutReplyService(db)
    result = service.get_stockout_items(order_id)
    return result


@router.post("/resolve", summary="处理单项缺货")
def resolve_stockout(req: StockoutResolveRequest, db: Session = Depends(get_db)):
    service = StockoutReplyService(db)
    result = service.resolve_stockout(
        order_item_id=req.order_item_id,
        action=req.action,
        substitute_product_id=req.substitute_product_id,
        expected_restock_date=req.expected_restock_date,
        split_note=req.split_note,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{order_id}/batch-resolve", summary="批量处理缺货")
def batch_resolve_stockout(
    order_id: int,
    req: BatchStockoutResolveRequest,
    db: Session = Depends(get_db),
):
    service = StockoutReplyService(db)
    resolutions_data = [r.dict() for r in req.resolutions]
    result = service.batch_resolve(order_id, resolutions_data)
    return result


@router.get("/{order_id}/reply", summary="生成缺货回复文本")
def generate_reply(order_id: int, db: Session = Depends(get_db)):
    service = StockoutReplyService(db)
    result = service.generate_order_reply(order_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{order_id}/confirm", summary="确认缺货处理方案")
def confirm_resolutions(order_id: int, db: Session = Depends(get_db)):
    service = StockoutReplyService(db)
    result = service.confirm_stockout_resolutions(order_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
