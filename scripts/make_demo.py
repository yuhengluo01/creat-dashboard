#!/usr/bin/env python3
"""生成 30 天演示快照到 data/demo/（数字全是模拟的，只用来预览看板）。"""
import json, os, random
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "demo")
os.makedirs(OUT, exist_ok=True)
random.seed(7)

TITLES = ["鬼压床其实是大脑没关机", "化合价一页懂", "西游记第一回 石猴出世", "什么人不能深交",
          "出头鸟为什么总挨打", "INTJ 谈恋爱是什么样", "海市蜃楼的真相", "电磁感应 3 分钟讲透",
          "测井曲线怎么看", "今日黄历·宜早睡", "地震波为什么会拐弯", "镜子里的人为什么左右相反"]
ACC = {"douyin-1": ("demo抖音①", 18000, 1.0), "douyin-2": ("demo抖音②", 5200, 0.5),
       "kuaishou-1": ("demo快手①", 7400, 0.6), "kuaishou-2": ("demo快手②", 2100, 0.3),
       "bilibili": ("demoB站", 3300, 0.4), "channels": ("demo视频号", 1500, 0.25), "mp": ("demo公众号", 900, 0.15)}
start = date(2026, 11, 7)
followers = {k: v[1] for k, v in ACC.items()}
works = {k: [] for k in ACC}

for i in range(30):
    d = start + timedelta(days=i)
    snap = {"date": d.isoformat(), "collected_at": f"{d.isoformat()}T21:10:00+08:00", "accounts": []}
    if i % 3 == 0:  # 每三天发一条，多个平台同步发
        t = TITLES[(i // 3) % len(TITLES)]
        for k in random.sample(list(ACC), random.randint(3, 6)):
            works[k].append({"id": f"{k}-{i}", "title": t + (" #科普" if k.startswith("douyin") else ""),
                             "published_at": d.isoformat(), "views": 0, "likes": 0, "comments": 0,
                             "shares": 0, "favorites": 0, "_boost": random.choice([1, 1, 1, 2, 6])})
    for k, (name, _, scale) in ACC.items():
        day_views = 0
        for w in works[k]:
            age = (d - date.fromisoformat(w["published_at"])).days
            g = int(scale * w["_boost"] * 4000 * (0.55 ** age) * random.uniform(0.7, 1.3))
            w["views"] += g; day_views += g
            w["likes"] += int(g * 0.05); w["comments"] += int(g * 0.004)
            w["shares"] += int(g * 0.006); w["favorites"] += int(g * 0.01)
        net = int(day_views * 0.006) - random.randint(0, 12)
        followers[k] += net
        status = "login_expired" if (k == "mp" and i == 29) else "ok"
        acct = {"id": k, "platform": k.split("-")[0], "name": name, "status": status,
                "followers": followers[k], "total_likes": sum(w["likes"] for w in works[k]),
                "works_count": len(works[k]),
                "yesterday": {"views": day_views, "new_followers_net": net},
                "works": [{kk: vv for kk, vv in w.items() if not kk.startswith("_")} for w in works[k]]}
        if status != "ok":
            acct = {"id": k, "platform": "mp", "status": status, "note": "公众号后台要求重新扫码"}
        snap["accounts"].append(acct)
    with open(os.path.join(OUT, f"{d.isoformat()}.json"), "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
print("demo snapshots:", len(os.listdir(OUT)))
