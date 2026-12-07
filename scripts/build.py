#!/usr/bin/env python3
"""汇总每日快照 → data/dashboard.json（看板读取）+ reports/YYYY-MM-DD.md（muse 日报）。

用法:  python3 scripts/build.py            # 读 data/snapshots/*.json
       python3 scripts/build.py --demo     # 读 data/demo/*.json（演示数据）
只用 Python 标准库，GitHub Actions / 阿里云 / Nova 云电脑上都能直接跑。
"""
import json, re, sys, glob, os
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = "--demo" in sys.argv
SNAP_DIR = os.path.join(ROOT, "data", "demo" if DEMO else "snapshots")
CST = timezone(timedelta(hours=8))

PLATFORM_NAMES = {"douyin": "抖音", "kuaishou": "快手", "bilibili": "B站",
                  "channels": "视频号", "mp": "公众号"}
NUM_FIELDS = ("views", "likes", "comments", "shares", "favorites")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def num(v):
    """接受 12000 / "12,000" / "1.2万" / "3亿" / "1.2w"；读不懂的返回 None。"""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    t = str(v).strip().replace(",", "").replace("，", "").replace("+", "")
    mult = 1
    for unit, m in (("亿", 10**8), ("万", 10**4), ("w", 10**4), ("W", 10**4), ("k", 10**3), ("K", 10**3)):
        if t.endswith(unit):
            t, mult = t[: -len(unit)], m
            break
    try:
        return int(round(float(t) * mult))
    except ValueError:
        return None


def ratio(v):
    """完播率统一成 0~1 的小数：0.32 / 32 / "32%" 都行。"""
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(str(v).strip().rstrip("%"))
    except ValueError:
        return None
    return round(x / 100 if (x > 1 or str(v).strip().endswith("%")) else x, 4)


def fnum(v):
    try:
        return round(float(str(v).strip().rstrip("s秒")), 1) if v is not None else None
    except ValueError:
        return None


def norm_title(t):
    t = re.sub(r"#\S+", "", t or "")
    t = re.sub(r"[\s\W_]+", "", t, flags=re.UNICODE).lower()
    return t[:18]


def fmt(n):
    if n is None:
        return "—"
    if abs(n) >= 10**8:
        return f"{n / 10**8:.2f}亿"
    if abs(n) >= 10000:
        return f"{n / 10000:.1f}万"
    return f"{n:,}"


def signed(n):
    if n is None:
        return "—"
    return ("+" if n > 0 else "") + fmt(n)


def main():
    config = load(os.path.join(ROOT, "config.json"))
    files = sorted(glob.glob(os.path.join(SNAP_DIR, "*.json")))
    snaps = []
    for fp in files:
        try:
            s = load(fp)
            s.setdefault("date", os.path.basename(fp)[:10])
            snaps.append(s)
        except Exception as e:  # 坏文件不让整个构建失败
            print(f"跳过无法解析的快照 {fp}: {e}", file=sys.stderr)
    snaps.sort(key=lambda s: s["date"])
    if not snaps:
        print("没有快照，跳过构建")
        return

    by_date = {s["date"]: {a["id"]: a for a in s.get("accounts", [])} for s in snaps}
    known = {c["id"] for c in config["accounts"]}
    for sn in snaps:
        for x in sn.get("accounts", []):
            if x.get("id") not in known:
                print(f"⚠️ {sn['date']} 快照里有未知账号 id: {x.get('id')}（应为 config.json 里的 7 个之一）", file=sys.stderr)
    dates = [s["date"] for s in snaps]
    latest_date = dates[-1]
    # “昨日涨幅”只和前一个自然日的快照比；中间漏采的日子不硬算
    def day_before(d):
        return (datetime.strptime(d, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
    prev_date = day_before(latest_date) if day_before(latest_date) in by_date else None
    latest = by_date[latest_date]
    prev = by_date.get(prev_date, {}) if prev_date else {}
    alerts_cfg = config.get("alerts", {})

    accounts_out, all_works = [], []
    for cfg in config["accounts"]:
        aid = cfg["id"]
        cur = latest.get(aid)
        # 最近一次有数据的那天（今天这个号登录失效时仍显示旧数据）
        last_ok = None
        for d in reversed(dates):
            a = by_date[d].get(aid)
            if a and a.get("status", "ok") == "ok" and num(a.get("followers")) is not None:
                last_ok = (d, a)
                break
        fresh = bool(cur and cur.get("status", "ok") == "ok")
        src = cur if fresh else (last_ok[1] if last_ok else (cur or {}))
        p = prev.get(aid, {}) if fresh else {}  # 今天没采到：不算涨跌，只显示旧数据
        followers = num(src.get("followers"))
        y = src.get("yesterday") or {}
        delta = num(y.get("new_followers_net"))
        if not fresh:
            delta = None
        elif delta is None and followers is not None and num(p.get("followers")) is not None:
            delta = followers - num(p["followers"])

        history = []
        for i, d in enumerate(dates):
            a = by_date[d].get(aid)
            if not a or a.get("status", "ok") != "ok":
                continue
            ay = a.get("yesterday") or {}
            f = num(a.get("followers"))
            net = num(ay.get("new_followers_net"))
            # 没有平台给的净增时，只和“前一天”比，隔了几天的不算
            if net is None and f is not None and day_before(d) in by_date:
                pa = by_date[day_before(d)].get(aid) or {}
                if pa.get("status", "ok") == "ok" and num(pa.get("followers")) is not None:
                    net = f - num(pa.get("followers"))
            history.append({"date": d, "followers": f, "views": num(ay.get("views")), "delta": net})
        # 没有平台给的“昨日播放”时，用作品播放增量补
        prev_works = {w.get("id"): w for w in (p.get("works") or [])}
        works_gain_total = 0
        works = []
        for w in src.get("works") or []:
            wid = w.get("id") or w.get("url") or w.get("title")
            pw = prev_works.get(wid, {})
            item = {
                "account": aid,
                "platform": cfg["platform"],
                "id": wid,
                "title": w.get("title", ""),
                "url": w.get("url"),
                "published_at": w.get("published_at"),
                "completion_rate": ratio(w.get("completion_rate")),
                "avg_watch_seconds": fnum(w.get("avg_watch_seconds")),
                "new_followers": num(w.get("new_followers")),
                "extra": w.get("extra") or {},
                "content_key": w.get("content_key") or norm_title(w.get("title")),
            }
            for f in NUM_FIELDS:
                item[f] = num(w.get(f))
            pv = num(pw.get("views"))
            item["views_gain"] = (item["views"] - pv) if (item["views"] is not None and pv is not None) else None
            if item["views_gain"] and item["views_gain"] > 0:
                works_gain_total += item["views_gain"]
            # 作品播放曲线
            item["history"] = []
            for d in dates:
                a = by_date[d].get(aid)
                if not a:
                    continue
                for hw in a.get("works") or []:
                    if (hw.get("id") or hw.get("url") or hw.get("title")) == wid:
                        item["history"].append([d, num(hw.get("views"))])
                        break
            works.append(item)
        all_works.extend(works)
        if (fresh and history and history[-1]["date"] == latest_date
                and history[-1]["views"] is None and works_gain_total):
            history[-1]["views"] = works_gain_total

        accounts_out.append({
            "id": aid,
            "platform": cfg["platform"],
            "platform_name": PLATFORM_NAMES.get(cfg["platform"], cfg["platform"]),
            "name": src.get("name") or cfg["name"],
            "status": (cur.get("status", "ok") if cur else "missing"),
            "note": (cur or {}).get("note", ""),
            "data_date": last_ok[0] if last_ok else None,
            "followers": followers,
            "followers_delta": delta,
            "total_likes": num(src.get("total_likes")),
            "works_count": num(src.get("works_count")) or len(works),
            "yesterday": {k: num(v) for k, v in y.items()},
            "history": history,
        })

    # 跨平台对比：同一内容（content_key 相同）出现在 ≥2 个账号
    groups = {}
    for w in all_works:
        if w["content_key"]:
            groups.setdefault(w["content_key"], []).append(w)
    cross = []
    for key, ws in groups.items():
        if len({w["account"] for w in ws}) < 2:
            continue
        ws.sort(key=lambda w: w["views"] or 0, reverse=True)
        cross.append({
            "key": key,
            "title": ws[0]["title"],
            "total_views": sum(w["views"] or 0 for w in ws),
            "items": [{"account": w["account"], "views": w["views"], "likes": w["likes"],
                       "comments": w["comments"], "shares": w["shares"]} for w in ws],
        })
    cross.sort(key=lambda g: g["total_views"], reverse=True)

    total_followers = sum(a["followers"] or 0 for a in accounts_out)
    deltas = [a["followers_delta"] for a in accounts_out
              if a["status"] == "ok" and a["followers_delta"] is not None]
    views_y = [a["history"][-1]["views"] for a in accounts_out
               if a["history"] and a["history"][-1]["date"] == latest_date and a["history"][-1]["views"] is not None]

    dashboard = {
        "demo": DEMO,
        "generated_at": datetime.now(CST).isoformat(timespec="seconds"),
        "latest_date": latest_date,
        "collected_at": snaps[-1].get("collected_at"),
        "dates": dates,
        "summary": {
            "total_followers": total_followers,
            "followers_delta": sum(deltas) if deltas else None,
            "views_yesterday": sum(views_y) if views_y else None,
            "works_total": len(all_works),
        },
        "accounts": accounts_out,
        "works": sorted(all_works, key=lambda w: w.get("published_at") or "", reverse=True),
        "cross_platform": cross[:30],
    }
    out = os.path.join(ROOT, "data", "dashboard.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(dashboard, f, ensure_ascii=False, separators=(",", ":"))

    report = make_report(dashboard, alerts_cfg)
    if not DEMO:
        os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
        for name in (f"{latest_date}.md", "latest.md"):
            with open(os.path.join(ROOT, "reports", name), "w", encoding="utf-8") as f:
                f.write(report)
    print(report)


def make_report(d, cfg):
    s = d["summary"]
    acc = {a["id"]: a for a in d["accounts"]}
    lines = [f"📊 创作者日报 · {d['latest_date']}", ""]
    lines.append(f"总粉丝 {fmt(s['total_followers'])}"
                 + (f"（昨日 {signed(s['followers_delta'])}）" if s["followers_delta"] is not None else "")
                 + (f"，昨日总播放 {fmt(s['views_yesterday'])}" if s["views_yesterday"] else ""))
    lines.append("")
    lines.append("【各账号】")
    for a in d["accounts"]:
        if a["status"] != "ok":
            tag = {"login_expired": "⚠️ 登录失效，需要重新扫码", "missing": "⚠️ 今天没采到"}.get(a["status"], f"⚠️ {a['status']}")
            lines.append(f"· {a['name']}：{tag}{('（' + a['note'] + '）') if a['note'] else ''}")
            continue
        v = a["history"][-1]["views"] if a["history"] and a["history"][-1]["date"] == d["latest_date"] else None
        lines.append(f"· {a['name']}：粉丝 {fmt(a['followers'])}（{signed(a['followers_delta'])}）"
                     + (f"，播放 {fmt(v)}" if v is not None else ""))

    ok_ids = {a["id"] for a in d["accounts"] if a["status"] == "ok"}
    works = [w for w in d["works"] if w["account"] in ok_ids and w["views_gain"] and w["views_gain"] > 0]
    works.sort(key=lambda w: w["views_gain"], reverse=True)
    if works:
        lines += ["", "【昨日涨得最快】"]
        for w in works[:3]:
            lines.append(f"· {w['title'][:24]}（{acc[w['account']]['name']}）+{fmt(w['views_gain'])} 播放，累计 {fmt(w['views'])}")

    # 爆款
    gains = [w["views_gain"] for w in works if w["views_gain"] > 0]
    avg = (sum(gains) / len(gains)) if gains else 0
    viral = [w for w in works if w["views_gain"] >= cfg.get("viral_views_gain", 10000)
             or (avg and w["views_gain"] >= avg * cfg.get("viral_ratio_vs_avg", 3) and w["views_gain"] >= 1000)]
    if viral:
        lines += ["", "【🔥 爆款信号】"]
        for w in viral[:3]:
            lines.append(f"· {w['title'][:24]}（{acc[w['account']]['name']}）一天 +{fmt(w['views_gain'])}")

    warn = [a for a in d["accounts"] if a["status"] == "ok" and a["followers_delta"] is not None
            and a["followers_delta"] <= -cfg.get("follower_drop_warn", 20)]
    if warn:
        lines += ["", "【📉 掉粉提醒】"]
        for a in warn:
            lines.append(f"· {a['name']} 掉粉 {fmt(-a['followers_delta'])}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
