import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class OrderSource(str, enum.Enum):
    WECHAT = "wechat"
    PHONE = "phone"
    MINIAPP = "miniapp"


class OrderStatus(str, enum.Enum):
    DRAFT = "draft"
    ORGANIZING = "organizing"
    ORGANIZED = "organized"
    STOCKOUT_HANDLING = "stockout_handling"
    CONFIRMED = "confirmed"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProductCategory(str, enum.Enum):
    RESIN = "resin"
    ANESTHETIC = "anesthetic"
    SCALER_TIP = "scaler_tip"
    BUR = "bur"
    IMPRESSION = "impression"
    BONDING = "bonding"
    OTHER = "other"


class StockoutAction(str, enum.Enum):
    SUBSTITUTE = "substitute"
    WAIT_RESTOCK = "wait_restock"
    SPLIT_SHIP = "split_ship"


class UrgencyLevel(str, enum.Enum):
    URGENT_SURGERY = "urgent_surgery"
    SAME_DAY = "same_day"
    NEXT_DELIVERY = "next_delivery"
    NORMAL = "normal"


class HandoverStatus(str, enum.Enum):
    PENDING = "pending"
    WAREHOUSE_RECEIVED = "warehouse_received"
    PACKED = "packed"
    DRIVER_PICKED_UP = "driver_picked_up"
    DELIVERED = "delivered"


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    brand = Column(String(80), nullable=False)
    spec = Column(String(100), nullable=False)
    model = Column(String(80), default="")
    category = Column(Enum(ProductCategory), default=ProductCategory.OTHER)
    unit = Column(String(20), nullable=False, default="支")
    price = Column(Float, default=0.0)
    stock_qty = Column(Integer, default=0)
    aliases = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    order_items = relationship("OrderItem", back_populates="product")

    @property
    def display_name(self):
        return f"{self.brand} {self.name} {self.spec} {self.model}".strip()


class Clinic(Base):
    __tablename__ = "clinics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    contact_person = Column(String(50), default="")
    phone = Column(String(30), default="")
    address = Column(String(300), default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    orders = relationship("Order", back_populates="clinic")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(32), unique=True, nullable=False, index=True)
    clinic_id = Column(Integer, ForeignKey("clinics.id"), nullable=False)
    source = Column(Enum(OrderSource), nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.DRAFT)
    raw_text = Column(Text, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    clinic = relationship("Clinic", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    delivery = relationship("DeliveryHandover", back_populates="order", uselist=False)

    @property
    def total_items(self):
        return len(self.items) if self.items else 0


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    raw_text = Column(String(200), default="")
    standard_name = Column(String(100), default="")
    standard_spec = Column(String(100), default="")
    standard_model = Column(String(80), default="")
    quantity = Column(Integer, default=1)
    unit = Column(String(20), default="支")
    is_stockout = Column(Boolean, default=False)
    ambiguity_flag = Column(Boolean, default=False)
    ambiguity_detail = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
    stockout_resolution = relationship("StockoutResolution", back_populates="order_item", uselist=False)


class StockoutResolution(Base):
    __tablename__ = "stockout_resolutions"

    id = Column(Integer, primary_key=True, index=True)
    order_item_id = Column(Integer, ForeignKey("order_items.id"), nullable=False, unique=True)
    action = Column(Enum(StockoutAction), nullable=False)
    substitute_product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    expected_restock_date = Column(String(20), default="")
    split_note = Column(Text, default="")
    reply_text = Column(Text, default="")
    is_confirmed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    order_item = relationship("OrderItem", back_populates="stockout_resolution")
    substitute_product = relationship("Product")


class DeliveryHandover(Base):
    __tablename__ = "delivery_handovers"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, unique=True)
    urgency = Column(Enum(UrgencyLevel), default=UrgencyLevel.NORMAL)
    urgency_note = Column(String(300), default="")
    handover_status = Column(Enum(HandoverStatus), default=HandoverStatus.PENDING)
    warehouse_note = Column(Text, default="")
    driver_note = Column(Text, default="")
    packed_at = Column(DateTime, nullable=True)
    picked_up_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    order = relationship("Order", back_populates="delivery")
