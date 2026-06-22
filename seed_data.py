import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models import Product, Clinic, Order, OrderSource, OrderStatus, ProductCategory

Base.metadata.create_all(bind=engine)

db = SessionLocal()


def seed_products():
    if db.query(Product).count() > 0:
        return

    products = [
        Product(name="树脂", brand="3M", spec="A2", model="Z350", category=ProductCategory.RESIN, unit="支", price=280.0, stock_qty=15, aliases="Z350,A2色,补牙树脂"),
        Product(name="树脂", brand="3M", spec="A3", model="Z350", category=ProductCategory.RESIN, unit="支", price=280.0, stock_qty=12, aliases="Z350,A3色"),
        Product(name="树脂", brand="3M", spec="A2", model="Z250", category=ProductCategory.RESIN, unit="支", price=220.0, stock_qty=0, aliases="Z250,A2色"),
        Product(name="树脂", brand="3M", spec="B1", model="Z350", category=ProductCategory.RESIN, unit="支", price=280.0, stock_qty=8, aliases="Z350,B1色"),
        Product(name="树脂", brand="GC", spec="A2", model="Gradia", category=ProductCategory.RESIN, unit="支", price=180.0, stock_qty=20, aliases="Gradia,GC树脂"),
        Product(name="麻醉针", brand="碧兰", spec="30G", model="短", category=ProductCategory.ANESTHETIC, unit="盒", price=85.0, stock_qty=30, aliases="碧兰麻,必兰麻,局麻药"),
        Product(name="麻醉针", brand="碧兰", spec="27G", model="长", category=ProductCategory.ANESTHETIC, unit="盒", price=90.0, stock_qty=25, aliases="碧兰麻长针"),
        Product(name="麻醉针", brand="斯康杜尼", spec="30G", model="短", category=ProductCategory.ANESTHETIC, unit="盒", price=75.0, stock_qty=0, aliases="斯康杜尼,盐酸阿替卡因"),
        Product(name="洁牙头", brand="EMS", spec="P", model="", category=ProductCategory.SCALER_TIP, unit="支", price=320.0, stock_qty=10, aliases="EMS工作尖,洁治器工作尖"),
        Product(name="洁牙头", brand="EMS", spec="A", model="", category=ProductCategory.SCALER_TIP, unit="支", price=350.0, stock_qty=0, aliases="EMS-A,牙周工作尖"),
        Product(name="洁牙头", brand="赛特力", spec="P", model="", category=ProductCategory.SCALER_TIP, unit="支", price=180.0, stock_qty=15, aliases="赛特力工作尖"),
        Product(name="车针", brand="MANI", spec="TF-13", model="", category=ProductCategory.BUR, unit="支", price=25.0, stock_qty=50, aliases="MANI车针,金刚石车针"),
        Product(name="车针", brand="MANI", spec="TR-11", model="", category=ProductCategory.BUR, unit="支", price=28.0, stock_qty=40, aliases="MANI圆头车针"),
        Product(name="粘接剂", brand="3M", spec="Single Bond", model="Universal", category=ProductCategory.BONDING, unit="瓶", price=380.0, stock_qty=5, aliases="8th代粘接剂,Single Bond Universal"),
        Product(name="粘接剂", brand="Kerr", spec="OptiBond", model="Solo Plus", category=ProductCategory.BONDING, unit="瓶", price=320.0, stock_qty=0, aliases="Kerr粘接剂"),
        Product(name="印模材", brand="3M", spec="聚醚", model="Impregum", category=ProductCategory.IMPRESSION, unit="袋", price=260.0, stock_qty=8, aliases="Impregum,3M印模"),
    ]

    for p in products:
        db.add(p)
    db.commit()
    print(f"已导入 {len(products)} 个产品")


def seed_clinics():
    if db.query(Clinic).count() > 0:
        return

    clinics = [
        Clinic(name="阳光口腔诊所", contact_person="李医生", phone="138-0000-1111", address="朝阳区建国路88号"),
        Clinic(name="瑞尔齿科", contact_person="王护士", phone="139-0000-2222", address="海淀区中关村大街66号"),
        Clinic(name="佳美口腔", contact_person="张主任", phone="137-0000-3333", address="西城区金融街10号"),
        Clinic(name="欢乐口腔", contact_person="赵医生", phone="136-0000-4444", address="丰台区南三环西路12号"),
    ]

    for c in clinics:
        db.add(c)
    db.commit()
    print(f"已导入 {len(clinics)} 个诊所")


if __name__ == "__main__":
    seed_products()
    seed_clinics()
    print("种子数据导入完成")
    db.close()
