from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from app.database import get_db
from app.schemas import (
    CreateHandoverRequest, UpdateUrgencyRequest,
    AdvanceStatusRequest, AddNoteRequest,
)
from app.services.delivery_service import DeliveryHandoverService
from app.models import UrgencyLevel, HandoverStatus
from sqlalchemy.orm import Session

router = APIRouter(prefix="/delivery", tags=["配送交接"])


@router.post("", summary="创建配送交接记录")
def create_handover(req: CreateHandoverRequest, db: Session = Depends(get_db)):
    service = DeliveryHandoverService(db)
    result = service.create_handover(
        order_id=req.order_id,
        urgency=req.urgency,
        urgency_note=req.urgency_note,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/list", summary="获取配送交接列表")
def list_handovers(
    status: Optional[str] = Query(None),
    urgency: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    service = DeliveryHandoverService(db)
    status_enum = None
    urgency_enum = None

    if status:
        try:
            status_enum = HandoverStatus(status)
        except ValueError:
            pass
    if urgency:
        try:
            urgency_enum = UrgencyLevel(urgency)
        except ValueError:
            pass

    return service.get_handover_list(status=status_enum, urgency=urgency_enum)


@router.get("/{order_id}", summary="获取配送交接详情")
def get_handover(order_id: int, db: Session = Depends(get_db)):
    service = DeliveryHandoverService(db)
    result = service.get_handover(order_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.put("/{order_id}/urgency", summary="更新急用程度")
def update_urgency(
    order_id: int,
    req: UpdateUrgencyRequest,
    db: Session = Depends(get_db),
):
    service = DeliveryHandoverService(db)
    result = service.update_urgency(
        order_id=order_id,
        urgency=req.urgency,
        urgency_note=req.urgency_note,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{order_id}/advance", summary="推进交接状态")
def advance_status(
    order_id: int,
    req: AdvanceStatusRequest,
    db: Session = Depends(get_db),
):
    service = DeliveryHandoverService(db)
    result = service.advance_status(order_id=order_id, note=req.note)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{order_id}/warehouse-note", summary="添加仓库备注")
def add_warehouse_note(
    order_id: int,
    req: AddNoteRequest,
    db: Session = Depends(get_db),
):
    service = DeliveryHandoverService(db)
    result = service.add_warehouse_note(order_id=order_id, note=req.note)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{order_id}/driver-note", summary="添加司机备注")
def add_driver_note(
    order_id: int,
    req: AddNoteRequest,
    db: Session = Depends(get_db),
):
    service = DeliveryHandoverService(db)
    result = service.add_driver_note(order_id=order_id, note=req.note)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/{order_id}/sheet", summary="生成配送交接单")
def generate_delivery_sheet(order_id: int, db: Session = Depends(get_db)):
    service = DeliveryHandoverService(db)
    result = service.generate_delivery_sheet(order_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result
