import urllib.request
import json

BASE = "http://localhost:8001"

def post(path, data):
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    r = urllib.request.urlopen(req)
    return json.loads(r.read().decode())

def get(path):
    r = urllib.request.urlopen(f"{BASE}{path}")
    return json.loads(r.read().decode())


print("=" * 60)
print("  缺货场景测试 - EMS A型洁牙头缺货")
print("=" * 60)

order = post("/orders", {
    "clinic_id": 2,
    "source": "phone",
    "raw_text": "3M 树脂 A2 三支、EMS 洁牙头 A 两支、碧兰麻醉针 27G 一盒",
    "notes": "下周二之前到货即可",
})
order_id = order["id"]
print(f"订单号: {order['order_no']}")

parse_result = post(f"/organize/{order_id}/parse", {})
for item in parse_result["parsed_items"]:
    best = item["best_match"]
    if best:
        print(f"  {item['raw_text']} -> {best['display_name']} x{item['quantity']}{item['unit']} (库存:{best['stock_qty']})")

confirm_result = post(f"/organize/{order_id}/confirm", {
    "items": [
        {
            "product_id": 1,
            "raw_text": "3M 树脂 A2 三支",
            "standard_name": "树脂",
            "standard_spec": "A2",
            "standard_model": "Z350",
            "quantity": 3,
            "unit": "支",
        },
        {
            "product_id": 10,
            "raw_text": "EMS 洁牙头 A 两支",
            "standard_name": "洁牙头",
            "standard_spec": "A",
            "standard_model": "",
            "quantity": 2,
            "unit": "支",
        },
        {
            "product_id": 7,
            "raw_text": "碧兰麻醉针 27G 一盒",
            "standard_name": "麻醉针",
            "standard_spec": "27G",
            "standard_model": "长",
            "quantity": 1,
            "unit": "盒",
        },
    ]
})
print(f"\n确认状态: {confirm_result['status']}")

stockout = get(f"/stockout/{order_id}/items")
print(f"\n缺货项: {stockout['stockout_count']} 项")
for si in stockout["stockout_items"]:
    print(f"  {si['product_display']} 需要{si['quantity']}{si['unit']}, 库存{si['current_stock']}, 缺{si['shortage_qty']}")
    if si["substitutes"]:
        print(f"  可替代产品:")
        for sub in si["substitutes"]:
            print(f"    - {sub['display_name']} 库存:{sub['stock_qty']} 规格匹配:{sub['spec_match']}")

if stockout["stockout_items"]:
    si = stockout["stockout_items"][0]
    if si["substitutes"]:
        sub = si["substitutes"][0]
        print(f"\n选择替代: {sub['display_name']}")
        resolve_result = post("/stockout/resolve", {
            "order_item_id": si["item_id"],
            "action": "substitute",
            "substitute_product_id": sub["product_id"],
        })
        print(f"  回复: {resolve_result['reply_text']}")

reply = get(f"/stockout/{order_id}/reply")
print(f"\n【缺货回复文本】")
print(reply["reply_text"])

confirm = post(f"/stockout/{order_id}/confirm", {})
print(f"\n确认后状态: {confirm['status']}")

delivery = post("/delivery", {
    "order_id": order_id,
    "urgency": "next_delivery",
    "urgency_note": "可随下次常规配送",
})
print(f"配送紧急程度: {delivery['urgency_label']}")
