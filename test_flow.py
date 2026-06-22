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
print("  牙科订单协同服务 - 完整流程测试")
print("=" * 60)

print("\n【1. 创建订单】")
order = post("/orders", {
    "clinic_id": 1,
    "source": "wechat",
    "raw_text": "3M 树脂 A2 两支、麻醉针 30G 一盒、洁牙头五支",
    "notes": "下午手术前必须到",
})
print(f"  订单号: {order['order_no']}")
print(f"  状态: {order['status']}")
order_id = order["id"]

print("\n【2. 订单整理 - 解析文本】")
parse_result = post(f"/organize/{order_id}/parse", {})
print(f"  解析出 {parse_result['total_items']} 项")
print(f"  歧义/冲突 {parse_result['ambiguity_count']} 项")
for item in parse_result["parsed_items"]:
    best = item["best_match"]
    if best:
        print(f"  ✓ {item['raw_text']} → {best['display_name']} × {item['quantity']}{item['unit']}")
    else:
        print(f"  ✗ {item['raw_text']} → 未匹配到产品")
    if item["ambiguity"]:
        print(f"    ⚠ {item['ambiguity']['message']}")

print("\n【3. 订单整理 - 确认标准化结果】")
confirm_result = post(f"/organize/{order_id}/confirm", {
    "items": [
        {
            "product_id": 1,
            "raw_text": "3M 树脂 A2 两支",
            "standard_name": "树脂",
            "standard_spec": "A2",
            "standard_model": "Z350",
            "quantity": 2,
            "unit": "支",
            "ambiguity_flag": True,
            "ambiguity_detail": "同名不同型号: Z350 vs Z250",
        },
        {
            "product_id": 6,
            "raw_text": "麻醉针 30G 一盒",
            "standard_name": "麻醉针",
            "standard_spec": "30G",
            "standard_model": "短",
            "quantity": 1,
            "unit": "盒",
        },
        {
            "product_id": 9,
            "raw_text": "洁牙头五支",
            "standard_name": "洁牙头",
            "standard_spec": "P",
            "standard_model": "",
            "quantity": 5,
            "unit": "支",
        },
    ]
})
print(f"  状态: {confirm_result['status']}")
print(f"  订单行: {confirm_result['items_count']} 项")

print("\n【4. 查看缺货情况】")
stockout = get(f"/stockout/{order_id}/items")
print(f"  缺货项: {stockout['stockout_count']} 项")
for si in stockout["stockout_items"]:
    print(f"  ✗ {si['product_display']} 需要{si['quantity']}{si['unit']}, 库存{si['current_stock']}, 缺{si['shortage_qty']}")
    if si["substitutes"]:
        print(f"    替代品牌:")
        for sub in si["substitutes"][:3]:
            print(f"      - {sub['display_name']} 库存:{sub['stock_qty']}")

print("\n【5. 缺货处理 - 选择替代品牌】")
if stockout["stockout_items"]:
    stockout_item = stockout["stockout_items"][0]
    if stockout_item["substitutes"]:
        sub = stockout_item["substitutes"][0]
        resolve_result = post("/stockout/resolve", {
            "order_item_id": stockout_item["item_id"],
            "action": "substitute",
            "substitute_product_id": sub["product_id"],
        })
        print(f"  替代方案: {resolve_result['reply_text']}")

print("\n【6. 生成缺货回复文本】")
reply = get(f"/stockout/{order_id}/reply")
print(reply["reply_text"])

print("\n【7. 确认缺货方案】")
confirm_stockout = post(f"/stockout/{order_id}/confirm", {})
print(f"  状态: {confirm_stockout['status']}")

print("\n【8. 创建配送交接】")
delivery = post("/delivery", {
    "order_id": order_id,
    "urgency": "urgent_surgery",
    "urgency_note": "下午手术前必须到",
})
print(f"  紧急程度: {delivery['urgency_label']}")
print(f"  交接状态: {delivery['handover_status']}")

print("\n【9. 生成配送交接单】")
sheet = get(f"/delivery/{order_id}/sheet")
print(sheet["delivery_sheet"])

print("\n【10. 推进交接状态】")
advance1 = post(f"/delivery/{order_id}/advance", {"note": "已接收，开始拣货"})
print(f"  → {advance1['handover_status']}")

advance2 = post(f"/delivery/{order_id}/advance", {"note": "打包完成，等司机取"})
print(f"  → {advance2['handover_status']}")

advance3 = post(f"/delivery/{order_id}/advance", {"note": "已取货，配送中"})
print(f"  → {advance3['handover_status']}")

advance4 = post(f"/delivery/{order_id}/advance", {"note": "已签收"})
print(f"  → {advance4['handover_status']}")

print("\n" + "=" * 60)
print("  ✅ 全流程测试完成！")
print("=" * 60)
