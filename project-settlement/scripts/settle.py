# -*- coding: utf-8 -*-
"""权重 × 人天 → 分润金额。

用法：
    python settle.py --weights weights.json --worklog worklog.json --amount 91000
    python settle.py --weights-cfg weights-zhongyi.json --worklog worklog.json --amount 91000 --md
    python settle.py ... --sensitivity 项目策划运营 10 12 15 18 20
    python settle.py ... --cap 0.5 --reserve 0.03

weights.json 形如 {"线下授课":2.18,"课程研发":2.38}
worklog.json 形如 {"月夜":{"线下授课":5.0,"课程研发":8.0},"木兰":{"项目策划运营":15.0}}
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weights import build as build_weights  # noqa: E402


def load_weights(a):
    if a.weights:
        return json.load(open(a.weights, encoding="utf-8")), {}
    if a.weights_cfg:
        cfg = json.load(open(a.weights_cfg, encoding="utf-8"))
        res = build_weights(cfg)
        return {r["type"]: r["weight"] for r in res["rows"]}, res
    raise SystemExit("需要 --weights 或 --weights-cfg")


def allocate(worklog, weights, amount):
    unknown = sorted({t for d in worklog.values() for t in d if t not in weights})
    if unknown:
        raise SystemExit("以下工作类型没有权重，请先在权重配置里补上：%s" % "、".join(unknown))

    per = {}
    for p, d in worklog.items():
        days = sum(d.values())
        wd = sum(v * weights[t] for t, v in d.items())
        per[p] = {"days": days, "wd": wd, "detail": dict(d)}

    total_wd = sum(x["wd"] for x in per.values())
    if total_wd <= 0:
        raise SystemExit("加权人天合计为 0")
    price = amount / total_wd
    for p, x in per.items():
        x["amount"] = x["wd"] * price
        x["pct"] = x["amount"] / amount
    return per, total_wd, price


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", help="权重 JSON（已算好）")
    ap.add_argument("--weights-cfg", help="权重配置 JSON（现场计算）")
    ap.add_argument("--worklog", required=True, help="人天 JSON")
    ap.add_argument("--amount", type=float, required=True, help="可分配金额")
    ap.add_argument("--reserve", type=float, default=0.0, help="预留比例，如 0.03")
    ap.add_argument("--cap", type=float, default=0.0, help="单人封顶占比，如 0.5；0 为不设")
    ap.add_argument("--sensitivity", nargs="+", help="敏感性：类型 [天数...]")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--out", help="结果写入 JSON")
    a = ap.parse_args()

    weights, wres = load_weights(a)
    worklog = json.load(open(a.worklog, encoding="utf-8"))

    reserve = a.amount * max(0.0, min(1.0, a.reserve))
    amount = a.amount - reserve
    per, total_wd, price = allocate(worklog, weights, amount)

    def show(title, per, total_wd, price):
        print("\n%s" % title)
        print("加权人天合计 %.2f｜单价 %.0f 元/加权人天" % (total_wd, price))
        if a.md:
            print("\n| 人 | 原始人天 | 加权人天 | 分润（元） | 占比 |")
            print("|---|---:|---:|---:|---:|")
            for p in sorted(per, key=lambda x: -per[x]["amount"]):
                x = per[p]
                print("| %s | %.1f | %.2f | **%s** | %.1f%% |" % (
                    p, x["days"], x["wd"], format(round(x["amount"]), ","), x["pct"] * 100))
            print("| **合计** | **%.1f** | **%.2f** | **%s** | 100%% |" % (
                sum(x["days"] for x in per.values()), total_wd, format(round(amount), ",")))
        else:
            print("%-6s %8s %9s %12s %8s" % ("人", "原始天", "加权天", "分润(元)", "占比"))
            for p in sorted(per, key=lambda x: -per[x]["amount"]):
                x = per[p]
                print("%-6s %8.1f %9.2f %12s %7.1f%%" % (
                    p, x["days"], x["wd"], format(round(x["amount"]), ","), x["pct"] * 100))
            print("%-6s %8.1f %9.2f %12s" % (
                "合计", sum(x["days"] for x in per.values()), total_wd, format(round(amount), ",")))

    if reserve > 0:
        print("可分配 %.0f｜预留 %.0f（%.0f%%）｜参与分配 %.0f" % (a.amount, reserve, a.reserve * 100, amount))
    show("=== 分润结果 ===", per, total_wd, price)

    # 封顶检查
    if a.cap > 0:
        over = [(p, x) for p, x in per.items() if x["pct"] > a.cap]
        if over:
            print("\n**超出单人封顶 %.0f%%**：" % (a.cap * 100))
            for p, x in over:
                print("  %s 当前 %.1f%%，减少 %s 元" % (p, x["pct"] * 100, format(round(x["amount"] - amount * a.cap), ",")))
        else:
            print("\n单人封顶 %.0f%%：未触发（最高 %.1f%%）" % (a.cap * 100, max(x["pct"] for x in per.values()) * 100))

    # 未使用的类型
    used = {t for d in worklog.values() for t in d}
    unused = [t for t in weights if t not in used]
    if unused:
        print("\n权重表里这些类型本期没有使用：%s" % "、".join(unused))

    # 敏感性
    if a.sensitivity and len(a.sensitivity) >= 2:
        target, vals = a.sensitivity[0], a.sensitivity[1:]
        print("\n=== 敏感性：%s 的人天变动 ===" % target)
        head = "| %s |" % target + "".join(" %s |" % p for p in per)
        print(head)
        print("|---:|" + "---:|" * len(per))
        for v in vals:
            wl = {p: dict(d) for p, d in worklog.items()}
            hit = False
            for p in wl:
                if target in wl[p]:
                    wl[p][target] = float(v)
                    hit = True
            if not hit:
                print("  （没有人登记 %s）" % target)
                break
            p2, tw2, pr2 = allocate(wl, weights, amount)
            print("| %s |" % v + "".join(" %s |" % format(round(p2[p]["amount"]), ",") for p in per))

    if a.out:
        json.dump({
            "amount_total": a.amount, "reserve": reserve, "amount_distributed": amount,
            "price": price, "total_weighted_days": total_wd,
            "weights": weights,
            "people": {p: {"days": round(x["days"], 2), "weighted_days": round(x["wd"], 2),
                           "amount": round(x["amount"]), "pct": round(x["pct"] * 100, 1),
                           "detail": x["detail"]} for p, x in per.items()},
        }, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("\n已写出 %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
