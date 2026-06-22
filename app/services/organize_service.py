import re
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Product, OrderItem, Order, OrderStatus


class TextParser:
    """
    解析诊所发来的自然语言订货文本，提取品名+数量。
    示例输入："3M 树脂 A2 两支、麻醉针 30G 一盒、洁牙头五支"
    """

    CHINESE_NUM_MAP = {
        "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
        "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
        "十一": 11, "十二": 12, "十三": 13, "十四": 14, "十五": 15,
        "二十": 20, "三十": 30, "五十": 50, "一百": 100,
    }

    UNIT_PATTERN = re.compile(
        r"(支|盒|瓶|包|袋|罐|桶|箱|套|个|根|卷|板|条|件|只)"
    )

    CHINESE_QTY_SUFFIX = re.compile(
        r"([一二两三四五六七八九十百]+)\s*(支|盒|瓶|包|袋|罐|桶|箱|套|个|根|卷|板|条|件|只)\s*$"
    )

    DIGIT_QTY_SUFFIX = re.compile(
        r"(\d+)\s*(支|盒|瓶|包|袋|罐|桶|箱|套|个|根|卷|板|条|件|只)\s*$"
    )

    BRAND_PREFIX = re.compile(r"^[0-9]+[A-Za-z]")

    SEPARATOR_PATTERN = re.compile(r"[、，,;\n]+")

    def parse(self, raw_text: str) -> List[dict]:
        if not raw_text or not raw_text.strip():
            return []

        segments = self.SEPARATOR_PATTERN.split(raw_text)
        results = []

        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue
            parsed = self._parse_segment(seg)
            if parsed:
                results.append(parsed)

        return results

    def _parse_segment(self, seg: str) -> Optional[dict]:
        quantity, unit, item_text = self._extract_quantity_and_unit(seg)
        item_text = item_text.strip()
        if not item_text:
            return None

        return {
            "raw_text": seg,
            "item_text": item_text,
            "quantity": quantity,
            "unit": unit or "支",
        }

    def _extract_quantity_and_unit(self, seg: str) -> Tuple[int, str, str]:
        cn_match = self.CHINESE_QTY_SUFFIX.search(seg)
        if cn_match:
            qty_str = cn_match.group(1)
            unit = cn_match.group(2)
            qty = self._parse_quantity(qty_str)
            remaining = seg[:cn_match.start()]
            return qty, unit, remaining.strip()

        digit_match = self.DIGIT_QTY_SUFFIX.search(seg)
        if digit_match:
            qty_str = digit_match.group(1)
            unit = digit_match.group(2)
            try:
                qty = int(qty_str)
            except ValueError:
                qty = 1
            remaining = seg[:digit_match.start()].strip()
            return qty, unit, remaining

        return 1, "支", seg


    def _parse_quantity(self, qty_str: str) -> int:
        if qty_str in self.CHINESE_NUM_MAP:
            return self.CHINESE_NUM_MAP[qty_str]
        try:
            return int(qty_str)
        except ValueError:
            return 1


class ProductMatcher:
    """
    将解析出的文字与产品目录匹配，实现品名标准化和同名不同型号检测。
    """

    def match(self, item_text: str, products: List[Product]) -> List[dict]:
        candidates = []
        item_lower = item_text.lower().replace(" ", "")

        for product in products:
            score = self._calc_match_score(item_lower, product)
            if score > 0:
                candidates.append({"product": product, "score": score})

        candidates.sort(key=lambda x: x["score"], reverse=True)

        results = []
        for c in candidates:
            product = c["product"]
            results.append({
                "product_id": product.id,
                "standard_name": product.name,
                "standard_spec": product.spec,
                "standard_model": product.model,
                "brand": product.brand,
                "unit": product.unit,
                "stock_qty": product.stock_qty,
                "display_name": product.display_name,
                "match_score": c["score"],
            })

        return results

    def _calc_match_score(self, item_lower: str, product: Product) -> float:
        score = 0.0
        product_full = f"{product.brand}{product.name}{product.spec}{product.model}".lower().replace(" ", "")
        product_name_spec = f"{product.name}{product.spec}".lower().replace(" ", "")

        if item_lower == product_full:
            return 100.0

        if item_lower == product_name_spec:
            return 95.0

        if item_lower in product_full:
            score += 60.0

        if item_lower in product_name_spec:
            score += 50.0

        brand_lower = product.brand.lower().replace(" ", "")
        if brand_lower and brand_lower in item_lower:
            score += 20.0

        name_lower = product.name.lower().replace(" ", "")
        if name_lower and name_lower in item_lower:
            score += 25.0

        spec_lower = product.spec.lower().replace(" ", "")
        if spec_lower and spec_lower in item_lower:
            score += 15.0

        aliases = product.aliases or ""
        for alias in aliases.split(","):
            alias = alias.strip().lower().replace(" ", "")
            if alias and alias in item_lower:
                score += 30.0
                break

        return score

    def detect_ambiguity(self, matched_products: List[dict]) -> Optional[dict]:
        if len(matched_products) <= 1:
            return None

        top_score = matched_products[0]["match_score"]
        same_name_products = []
        for mp in matched_products:
            if mp["standard_name"] == matched_products[0]["standard_name"] and mp["standard_spec"] == matched_products[0]["standard_spec"]:
                same_name_products.append(mp)

        if len(same_name_products) > 1:
            models = [f"{p['brand']} {p['standard_name']} {p['standard_spec']} 型号:{p['standard_model']}" for p in same_name_products]
            return {
                "type": "same_name_different_model",
                "message": f"检测到同名不同型号产品，请确认：\n" + "\n".join(f"  - {m}" for m in models),
                "conflicting_ids": [p["product_id"] for p in same_name_products],
            }

        if len(matched_products) >= 2 and matched_products[1]["match_score"] >= top_score * 0.8:
            return {
                "type": "multiple_candidates",
                "message": f"存在多个近似匹配，请确认具体型号：\n"
                           + "\n".join(f"  - {p['display_name']} (匹配度:{p['match_score']:.0f}%)" for p in matched_products[:3]),
                "conflicting_ids": [p["product_id"] for p in matched_products[:3]],
            }

        return None


class OrderOrganizeService:
    def __init__(self, db: Session):
        self.db = db
        self.parser = TextParser()
        self.matcher = ProductMatcher()

    def organize_raw_order(self, order_id: int) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        if order.status not in (OrderStatus.DRAFT, OrderStatus.ORGANIZING):
            return {"error": f"订单状态为 {order.status.value}，无法整理"}

        order.status = OrderStatus.ORGANIZING
        self.db.commit()

        parsed_items = self.parser.parse(order.raw_text)
        all_products = self.db.query(Product).filter(Product.is_active == True).all()

        results = []
        ambiguities = []

        for parsed in parsed_items:
            matched = self.matcher.match(parsed["item_text"], all_products)

            item_result = {
                "raw_text": parsed["raw_text"],
                "item_text": parsed["item_text"],
                "quantity": parsed["quantity"],
                "unit": parsed["unit"],
                "matched_products": matched[:5],
                "best_match": matched[0] if matched else None,
                "ambiguity": None,
            }

            if matched:
                ambiguity = self.matcher.detect_ambiguity(matched)
                if ambiguity:
                    item_result["ambiguity"] = ambiguity
                    ambiguities.append({
                        "raw_text": parsed["raw_text"],
                        **ambiguity,
                    })

            results.append(item_result)

        return {
            "order_id": order.id,
            "order_no": order.order_no,
            "raw_text": order.raw_text,
            "parsed_items": results,
            "ambiguity_count": len(ambiguities),
            "ambiguities": ambiguities,
            "total_items": len(results),
        }

    def confirm_organized_items(self, order_id: int, items: List[dict]) -> dict:
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return {"error": "订单不存在"}

        self.db.query(OrderItem).filter(OrderItem.order_id == order_id).delete()

        created_items = []
        for item_data in items:
            order_item = OrderItem(
                order_id=order_id,
                product_id=item_data.get("product_id"),
                raw_text=item_data.get("raw_text", ""),
                standard_name=item_data.get("standard_name", ""),
                standard_spec=item_data.get("standard_spec", ""),
                standard_model=item_data.get("standard_model", ""),
                quantity=item_data.get("quantity", 1),
                unit=item_data.get("unit", "支"),
                is_stockout=False,
                ambiguity_flag=item_data.get("ambiguity_flag", False),
                ambiguity_detail=item_data.get("ambiguity_detail", ""),
            )
            self.db.add(order_item)
            created_items.append(order_item)

        order.status = OrderStatus.ORGANIZED
        self.db.commit()

        for item in created_items:
            self.db.refresh(item)

        self._check_stock(order_id)

        return {
            "order_id": order_id,
            "order_no": order.order_no,
            "status": order.status.value,
            "items_count": len(created_items),
            "message": "订单整理完成，已生成标准化订单行",
        }

    def _check_stock(self, order_id: int):
        items = self.db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
        for item in items:
            if item.product_id:
                product = self.db.query(Product).filter(Product.id == item.product_id).first()
                if product and product.stock_qty < item.quantity:
                    item.is_stockout = True
        self.db.commit()
