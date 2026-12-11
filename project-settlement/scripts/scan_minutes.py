# -*- coding: utf-8 -*-
"""扫描听记导出，生成工时候选表。

支持三种输入：
  1. 听记 Markdown 导出目录（头部含「时间：」「时长：」）
  2. 单个 Markdown 文件
  3. JSON 数组，每项 {title, start, minutes, people?}

自动做四件事：解析时间与时长、按结束时间判重、按关键词建议工作类型、按天汇总折算人天。

**人天按天折算，不按场折算。** 一天开三个短会加起来 3.5 小时算 0.5 天，
而不是每个会各算 0.5 天——后者会把碎片会议算爆。

用法：
    python scan_minutes.py <路径> --out candidates.json
    python scan_minutes.py <路径> --md
    python scan_minutes.py <路径> --md --person 月夜
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

# 标题关键词 → 建议工作类型（顺序即优先级，先匹配者胜）
RULES = [
    ("课程研发", ["课程大纲", "课程设计", "课件", "作战包", "橙皮书", "模板库", "讲义",
                 "研发", "课程开发", "教案"]),
    ("视频拍摄剪辑", ["拍摄", "剪辑", "短片", "视频制作", "录像"]),
    ("评估评审", ["初赛", "决赛", "评分", "评委会", "评审会", "打分", "作品评审"]),
    ("线下授课", ["DAY1", "DAY2", "DAY3", "DAY4", "DAY5", "Day1", "Day2", "Day3", "Day4", "Day5",
                 "线下培训", "授课", "讲课", "课程交付", "工作流实战", "深度应用培训", "专家套件"]),
    ("线上授课", ["在线培训", "线上培训", "线上课", "直播课", "云课堂"]),
    ("线下带教", ["辅导", "路演培训", "一对一", "1v1", "演练", "#", "学员"]),
    ("线上带教", ["线上辅导", "答疑", "陪跑", "线上带教"]),
    ("线下场景共创", ["场景共创", "场景评估", "共创会", "场景研讨", "链路拆解", "场景优化",
                     "场景规划", "场景梳理", "场景落地", "数据就绪", "业务链路", "岗位画像",
                     "需求澄清", "业务梳理", "共创", "拆解", "对齐", "开发沟通", "要求研讨"]),
    ("线下驻场支撑", ["驻场", "现场支持", "现场运营", "会务", "物料", "签到"]),
    ("项目策划运营", ["启动会", "赛程", "方案沟通", "执行组", "项目组", "筹备", "统筹", "周会",
                     "例会", "计划", "分工", "共识会", "宣讲", "汇报", "进度", "拉通",
                     "调研", "拜访", "沟通会", "复盘", "培训拉通", "事项沟通", "协同", "策略",
                     "打分口径", "评分标准", "赛制", "奖项", "推进", "项目会议", "启动",
                     "阶段性", "沟通", "作品清单", "赛程方案", "事项讨论"]),
]

TIME_RES = [re.compile(r"时间[：:]\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})"),
            re.compile(r"时间[：:]\s*(\d{4}-\d{2}-\d{2})\s*(\d{2}:\d{2})")]
DUR_RE = re.compile(r"时长[：:]\s*([\d.]+)\s*分钟")
DUR_RE2 = re.compile(r"时长[：:]\s*(\d{1,2}):(\d{2})(?::(\d{2}))?")
PEOPLE_RE = re.compile(r"说话人[^\n]{0,40}?(\d+)\s*人")
TITLE_RE = re.compile(r"^#\s+(.+)$", re.M)


def suggest_type(title):
    for t, kws in RULES:
        if any(k in title for k in kws):
            return t
    return ""


def parse_md(path):
    txt = open(path, encoding="utf-8", errors="replace").read(40000)
    start = None
    for rx in TIME_RES:
        m = rx.search(txt)
        if m:
            start = dt.datetime.strptime("%s %s" % (m.group(1), m.group(2)), "%Y-%m-%d %H:%M")
            break
    minutes = None
    m = DUR_RE.search(txt)
    if m:
        minutes = float(m.group(1))
    else:
        m = DUR_RE2.search(txt)
        if m:
            minutes = int(m.group(1)) * 60 + int(m.group(2))
    mt = TITLE_RE.search(txt)
    title = mt.group(1).strip() if mt else os.path.splitext(os.path.basename(path))[0]
    mp = PEOPLE_RE.search(txt)
    return {"title": title, "start": start, "minutes": minutes,
            "people": ("%s 人" % mp.group(1)) if mp else "", "src": os.path.basename(path)}


def load(path):
    if os.path.isdir(path):
        return [parse_md(os.path.join(path, f)) for f in sorted(os.listdir(path))
                if f.lower().endswith((".md", ".txt"))]
    if path.lower().endswith(".json"):
        out = []
        for r in json.load(open(path, encoding="utf-8")):
            s = r.get("start")
            try:
                s = dt.datetime.fromisoformat(str(s)) if s else None
            except Exception:
                s = None
            out.append({"title": r.get("title", ""), "start": s,
                        "minutes": float(r.get("minutes") or 0),
                        "people": r.get("people", ""), "src": r.get("src", "")})
        return out
    return [parse_md(path)]


def dedupe(items):
    valid, skipped = [], []
    for it in items:
        if not it.get("start") or not it.get("minutes"):
            skipped.append((it, "缺时间或时长"))
            continue
        it["end"] = it["start"] + dt.timedelta(minutes=it["minutes"])
        valid.append(it)
    valid.sort(key=lambda x: x["start"])

    kept, dropped = [], []
    for it in valid:
        dup_of = None
        for k in kept:
            same_end = abs((it["end"] - k["end"]).total_seconds()) <= 90
            near = abs((it["start"] - k["start"]).total_seconds()) <= 600
            ratio = abs(it["minutes"] - k["minutes"]) / max(k["minutes"], 1)
            if same_end or (near and ratio <= 0.15):
                dup_of = k
                break
        if not dup_of:
            kept.append(it)
            continue
        if it["minutes"] > dup_of["minutes"]:
            kept.remove(dup_of)
            kept.append(it)
            dropped.append({"title": dup_of["title"], "start": dup_of["start"].strftime("%Y-%m-%d %H:%M"),
                            "minutes": dup_of["minutes"], "dup_of": it["title"]})
        else:
            dropped.append({"title": it["title"], "start": it["start"].strftime("%Y-%m-%d %H:%M"),
                            "minutes": it["minutes"], "dup_of": dup_of["title"]})
    kept.sort(key=lambda x: x["start"])
    return kept, dropped, skipped


def hours_to_days(h):
    """不足 4 小时按 0.5 天；超过 10 小时按 1.25 天；其余按 8 小时/天。"""
    if h <= 0:
        return 0.0
    if h < 4:
        return 0.5
    if h > 10:
        return 1.25
    return round(h / 8, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--out", help="输出 JSON 路径")
    ap.add_argument("--md", action="store_true", help="输出 Markdown")
    ap.add_argument("--person", default="", help="人名，仅用于文案标注")
    a = ap.parse_args()

    items = load(a.path)
    kept, dropped, skipped = dedupe(items)

    for it in kept:
        it["suggest"] = suggest_type(it["title"])
        it["hours"] = round(it["minutes"] / 60, 2)
        it["date"] = it["start"].strftime("%Y-%m-%d")

    # 按天汇总（人天在天的层面折算）
    days = {}
    for it in kept:
        d = days.setdefault(it["date"], {"hours": 0.0, "sessions": 0, "types": {}, "titles": []})
        d["hours"] += it["hours"]
        d["sessions"] += 1
        t = it["suggest"] or "(未识别)"
        d["types"][t] = round(d["types"].get(t, 0) + it["hours"], 2)
        d["titles"].append(it["title"])
    day_rows = []
    for date, d in sorted(days.items()):
        hrs = round(d["hours"], 2)
        day_rows.append({"date": date, "hours": hrs, "sessions": d["sessions"],
                         "days": hours_to_days(hrs), "types": d["types"],
                         "main_type": max(d["types"], key=d["types"].get)})

    total_h = round(sum(i["hours"] for i in kept), 2)
    total_d = round(sum(r["days"] for r in day_rows), 2)

    by_type = {}
    for r in day_rows:
        for t, h in r["types"].items():
            by_type.setdefault(t, {"h": 0.0, "days": 0.0, "n": 0})
            by_type[t]["h"] += h
            by_type[t]["n"] += 1
    # 类型人天：按天里的主类型归集（避免重复计天）
    for r in day_rows:
        t = r["main_type"]
        by_type.setdefault(t, {"h": 0.0, "days": 0.0, "n": 0})
        by_type[t]["days"] += r["days"]
    for t in by_type:
        by_type[t]["h"] = round(by_type[t]["h"], 2)
        by_type[t]["days"] = round(by_type[t]["days"], 2)

    unknown = [i for i in kept if not i["suggest"]]

    if a.out:
        payload = {
            "source": os.path.abspath(a.path),
            "person": a.person,
            "items": [{"title": i["title"], "start": i["start"].strftime("%Y-%m-%d %H:%M"),
                       "end": i["end"].strftime("%Y-%m-%d %H:%M"), "minutes": i["minutes"],
                       "hours": i["hours"], "suggest": i["suggest"], "people": i["people"]} for i in kept],
            "days": day_rows,
            "dropped_duplicates": dropped,
            "skipped": [{"title": s[0]["title"], "reason": s[1]} for s in skipped],
            "summary": {"records": len(kept), "hours": total_h, "day_count": len(day_rows),
                        "days": total_d, "dropped": len(dropped), "skipped": len(skipped),
                        "unclassified": len(unknown)},
            "by_type": by_type,
        }
        json.dump(payload, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("已写出 %s" % a.out)

    if a.md or not a.out:
        who = ("（%s）" % a.person) if a.person else ""
        print("\n## 按天汇总%s\n" % who)
        print("| 日期 | 场次 | 工时 | 人天 | 主类型 |")
        print("|---|---:|---:|---:|---|")
        for r in day_rows:
            print("| %s | %d | %.1f h | %.2f | %s |" % (r["date"], r["sessions"], r["hours"], r["days"], r["main_type"]))
        print("\n**%d 场 / %.1f 小时 / %d 个工作日 / 折算 %.2f 人天**" % (
            len(kept), total_h, len(day_rows), total_d))

        print("\n## 按类型汇总\n")
        print("| 类型 | 涉及天数 | 工时 | 人天 |")
        print("|---|---:|---:|---:|")
        for t, v in sorted(by_type.items(), key=lambda x: -x[1]["days"]):
            print("| %s | %d | %.1f h | %.2f |" % (t, v["n"], v["h"], v["days"]))

        if dropped:
            print("\n## 剔除的重复（%d 条）\n" % len(dropped))
            for d in dropped:
                print("- %s %.1f 分　「%s」↔「%s」" % (d["start"], d["minutes"], d["title"][:28], d["dup_of"][:24]))
        if unknown:
            print("\n## 待人工判定（%d 条）\n" % len(unknown))
            for i in unknown:
                print("- %s %.1f h　%s" % (i["start"].strftime("%m-%d %H:%M"), i["hours"], i["title"][:44]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
