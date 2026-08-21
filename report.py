#!/usr/bin/env python3
"""Print a plain text ranking from extracted gear records.

Usage: report.py [gear.jsonl] [top-n]
"""
import collections
import json
import sys
import unicodedata


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def pad(text, n):
    return text + " " * max(0, n - width(text))


def table(rows, total, top):
    """Rows are (label, count); prints rank, count, share and label."""
    label = max([width(l) for l, _ in rows[:top]] + [0])
    for i, (name, n) in enumerate(rows[:top], 1):
        print(f"  {i:>3}. {pad(name, label)}  {n:>4}  {n / total * 100:5.1f}%")


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    src = argv[1] if len(argv) > 1 else "gear.jsonl"
    top = int(argv[2]) if len(argv) > 2 else 20
    recs = [json.loads(l) for l in open(src, encoding="utf-8")]
    for rec in recs:
        rec["category"] = rec["category"] or "未分類"

    people = {r["userid"] for r in recs}
    print(f"參與人數 {len(people)}    器材筆數 {len(recs)}    "
          f"平均每人 {len(recs) / len(people):.1f} 件")

    counts = collections.Counter(r["category"] for r in recs)
    print("\n分類分布")
    table(counts.most_common(), len(recs), 99)

    for category, total in counts.most_common():
        rows = collections.Counter(
            f"{r['brand']} {r['model']}".strip() if "model" in r else r["brand"]
            for r in recs if r["category"] == category)
        brands = collections.Counter(r["brand"] for r in recs if r["category"] == category)
        print(f"\n{'=' * 60}\n{category}    {total} 件    {len(rows)} 種    "
              f"{len(brands)} 個品牌\n{'=' * 60}")
        print("\n型號")
        table(rows.most_common(), total, top)
        print("\n品牌")
        table(brands.most_common(), total, top)


if __name__ == "__main__":
    main(sys.argv)
