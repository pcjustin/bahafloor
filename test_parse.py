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
