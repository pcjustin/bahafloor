#!/usr/bin/env python3
import parse

assert parse.thread_id("https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366") == (60535, 28366)
assert parse.thread_id("https://forum.gamer.com.tw/C.php?page=3&bsn=60535&snA=28366") == (60535, 28366)

html = open("cache/60535_28366_p1.html", encoding="utf-8").read()
by_floor = {p["floor"]: p for p in parse.posts(html)}
assert len(by_floor) == 19, len(by_floor)
p = by_floor[2]
assert p["userid"] == "HaHa7km"
assert set(p) == {"floor", "username", "userid", "html"}, set(p)
assert p["username"] == "流動廁所"
assert p["html"].startswith('<div bgcolor="#272728">耳罩</div>')
assert "SoulNote,sd2.0b" in p["html"]


print("ok")

import extract

cfg = extract.load("formats/28366.json")
assert cfg["_alias"]["耳道"] == "耳塞"
assert extract.split_fields("Audeze，MM500", 2) == ["Audeze", "MM500"]
assert extract.split_fields("SONY, MDR-R10, 動圈, 80歐姆", 4) == ["SONY", "MDR-R10", "動圈", "80歐姆"]
assert extract.split_fields("SONY, MDR-R10, 動圈", 4) == ["SONY", "MDR-R10", "動圈", ""]
assert extract.split_fields("耳罩", 2) is None
assert extract.lines("<div>a</div><div><strike>b</strike></div>") == [("a", False), ("b", True)]

post = {"floor": 9, "userid": "u", "username": "n",
        "html": "<div>耳罩</div><div>final,D8000</div><div>耳道</div><div>final,A8000</div>"}
got = [(r["category"], r["brand"], r["model"]) for r in extract.records(post, cfg)]
assert got == [("耳罩", "final", "D8000"), ("耳塞", "final", "A8000")], got
print("extract ok")
