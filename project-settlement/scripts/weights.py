# -*- coding: utf-8 -*-
"""四维定档法：把各项工作换算成权重。

用法：
    python weights.py <config.json>            # 表格输出
    python weights.py <config.json> --md       # Markdown 表格
    python weights.py <config.json> --json     # 仅权重 JSON
    python weights.py --init                   # 生成空白配置模板

配置格式：
{
  "dimensions": {"能力门槛":0.35,"不可替代性":0.30,"结果责任":0.25,"价值直接性":0.10},
  "baseline": "线下驻场支撑",
  "types": {"线下授课": {"能力门槛":4,"不可替代性":4,"结果责任":5,"价值直接性":5}}
}
"""
import argparse
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_DIM = {
    "能力门槛": 0.35,
    "不可替代性": 0.30,
    "结果责任": 0.25,
    "价值直接性": 0.10,
}

TEMPLATE = {
    "dimensions": DEFAULT_DIM,
    "baseline": "",
    "types": {
        "项目策划运营": {"能力门槛": 0, "不可替代性": 0, "结果责任": 0, "价值直接性": 0},
    },
}


def score(dims, cfg):
    total, wsum = 0.0, 0.0
    for k, w in cfg.items():
        v = dims.get(k)
        if v is None:
            raise ValueError("缺少维度：%s" % k)
        if not (1 <= float(v) <= 5):
            raise ValueError("维度 %s 的分数必须在 1-5 之间，当前 %s" % (k, v))
        total += float(v) * w
        wsum += w
    return total / wsum if wsum else 0.0


def build(cfg):
    dims_w = cfg.get("dimensions") or DEFAULT_DIM
    types = cfg.get("types") or {}
    if not types:
        raise ValueError("types 为空")

    rows = []
    for name, d in types.items():
        rows.append({"type": name, "score": round(score(d, dims_w), 3), "dims": d})

    base_name = cfg.get("baseline")
    if base_name and base_name in types:
        base = next(r["score"] for r in rows if r["type"] == base_name)
    else:
        base = min(r["score"] for r in rows if r["score"] > 0) if any(r["score"] > 0 for r in rows) else 1.0
        base_name = next((r["type"] for r in rows if r["score"] == base), "")

    if base <= 0:
        raise ValueError("基准分必须大于 0")

    for r in rows:
        r["weight"] = round(r["score"] / base, 2)
    rows.sort(key=lambda x: -x["weight"])
    return {"baseline": base_name, "dimensions": dims_w, "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", help="配置 JSON 路径")
    ap.add_argument("--init", action="store_true", help="输出空白配置模板")
    ap.add_argument("--md", action="store_true", help="输出 Markdown")
    ap.add_argument("--json", action="store_true", help="仅输出权重 JSON")
    a = ap.parse_args()

    if a.init:
        print(json.dumps(TEMPLATE, ensure_ascii=False, indent=2))
        return 0
    if not a.config:
        ap.error("需要 config 路径，或用 --init 生成模板")

    cfg = json.load(open(a.config, encoding="utf-8"))
    res = build(cfg)

    if a.json:
        print(json.dumps({r["type"]: r["weight"] for r in res["rows"]}, ensure_ascii=False, indent=2))
        return 0

    dimnames = list(res["dimensions"].keys())
    if a.md:
        print("| 工作类型 | " + " | ".join(dimnames) + " | 得分 | **权重** |")
        print("|---|" + ":--:|" * (len(dimnames) + 2))
        for r in res["rows"]:
            cells = " | ".join(str(r["dims"].get(k, "")) for k in dimnames)
            print("| %s | %s | %.2f | **%.2f** |" % (r["type"], cells, r["score"], r["weight"]))
        ws = [r["weight"] for r in res["rows"]]
        print("\n基准：%s = 1.00｜区间 %.2f–%.2f（%.2f 倍）" % (
            res["baseline"], min(ws), max(ws), max(ws) / min(ws)))
    else:
        print("基准：%s = 1.00\n" % res["baseline"])
        print("%-14s %s %8s %8s" % ("工作类型", "".join("%4s" % k[:2] for k in dimnames), "得分", "权重"))
        for r in res["rows"]:
            print("%-14s %s %8.2f %8.2f" % (
                r["type"], "".join("%4s" % r["dims"].get(k, "") for k in dimnames),
                r["score"], r["weight"]))
        ws = [r["weight"] for r in res["rows"]]
        print("\n区间 %.2f–%.2f（%.2f 倍）" % (min(ws), max(ws), max(ws) / min(ws)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
