from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product, ProductCategory, Clinic

router = APIRouter(tags=["基础数据"])


@router.get("/products", summary="获取产品目录")
def list_products(
    category: str = None,
    keyword: str = None,
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.is_active == True)

    if category:
        try:
            query = query.filter(Product.category == ProductCategory(category))
        except ValueError:
            pass

    if keyword:
        kw = f"%{keyword}%"
        query = query.filter(
            (Product.name.like(kw)) |
            (Product.brand.like(kw)) |
            (Product.spec.like(kw)) |
            (Product.aliases.like(kw))
        )

    products = query.order_by(Product.category, Product.brand, Product.name).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "brand": p.brand,
            "spec": p.spec,
            "model": p.model,
            "category": p.category.value if p.category else "",
            "unit": p.unit,
            "price": p.price,
            "stock_qty": p.stock_qty,
            "display_name": p.display_name,
            "aliases": p.aliases,
        }
        for p in products
    ]


@router.get("/products/{product_id}", summary="获取产品详情")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="产品不存在")

    same_name = db.query(Product).filter(
        Product.name == p.name,
        Product.id != p.id,
        Product.is_active == True,
    ).all()

    return {
        "id": p.id,
        "name": p.name,
        "brand": p.brand,
        "spec": p.spec,
        "model": p.model,
        "category": p.category.value if p.category else "",
        "unit": p.unit,
        "price": p.price,
        "stock_qty": p.stock_qty,
        "display_name": p.display_name,
        "aliases": p.aliases,
        "same_name_different_model": [
            {"id": s.id, "brand": s.brand, "spec": s.spec, "model": s.model, "display_name": s.display_name}
            for s in same_name
        ],
    }


@router.get("/clinics", summary="获取诊所列表")
def list_clinics(db: Session = Depends(get_db)):
    clinics = db.query(Clinic).filter(Clinic.is_active == True).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "contact_person": c.contact_person,
            "phone": c.phone,
            "address": c.address,
        }
        for c in clinics
    ]


@router.get("/clinics/{clinic_id}", summary="获取诊所详情")
def get_clinic(clinic_id: int, db: Session = Depends(get_db)):
    c = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="诊所不存在")
    return {
        "id": c.id,
        "name": c.name,
        "contact_person": c.contact_person,
        "phone": c.phone,
        "address": c.address,
    }
