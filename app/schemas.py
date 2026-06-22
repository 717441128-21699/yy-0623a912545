from typing import Optional, List
from pydantic import BaseModel
from app.models import OrderSource, OrderStatus, StockoutAction, UrgencyLevel, HandoverStatus


class OrganizeRequest(BaseModel):
    order_id: int

class ConfirmOrganizeItem(BaseModel):
    product_id: Optional[int] = None
    raw_text: str = ""
    standard_name: str = ""
    standard_spec: str = ""
    standard_model: str = ""
    quantity: int = 1
    unit: str = "支"
    ambiguity_flag: bool = False
    ambiguity_detail: str = ""

class ConfirmOrganizeRequest(BaseModel):
    items: List[ConfirmOrganizeItem]


class CreateOrderRequest(BaseModel):
    clinic_id: int
    source: OrderSource
    raw_text: str
    notes: str = ""


class StockoutResolveRequest(BaseModel):
    order_item_id: int
    action: StockoutAction
    substitute_product_id: Optional[int] = None
    expected_restock_date: Optional[str] = None
    split_note: Optional[str] = None


class BatchStockoutResolveRequest(BaseModel):
    resolutions: List[StockoutResolveRequest]


class CreateHandoverRequest(BaseModel):
    order_id: int
    urgency: UrgencyLevel
    urgency_note: str = ""


class UpdateUrgencyRequest(BaseModel):
    urgency: UrgencyLevel
    urgency_note: str = ""


class AdvanceStatusRequest(BaseModel):
    note: str = ""


class AddNoteRequest(BaseModel):
    note: str


class OrderResponse(BaseModel):
    id: int
    order_no: str
    clinic_id: int
    source: str
    status: str
    raw_text: str
    notes: str
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class ProductResponse(BaseModel):
    id: int
    name: str
    brand: str
    spec: str
    model: str
    category: str
    unit: str
    price: float
    stock_qty: int
    display_name: str

    class Config:
        from_attributes = True
