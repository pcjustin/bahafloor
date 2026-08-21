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

assert extract.fold("Audio-Technica") == extract.fold("audio technica") == "audiotechnica"
assert extract.fold("TH900mkII") == extract.fold("TH900MK2") == "th900mk2"
assert extract.fold("HD800") != extract.fold("HD800s")

recs = [{"brand": "SONY", "model": "MDR-Z1R"}, {"brand": "Sony", "model": "MDR Z1R"},
        {"brand": "Sony", "model": "MDR-Z1R"}, {"brand": "水月雨", "model": "Kadenz"}]
extract.canonical(recs, cfg)
assert [r["brand"] for r in recs] == ["Sony", "Sony", "Sony", "MOONDROP"]
assert [r["model"] for r in recs] == ["MDR-Z1R"] * 3 + ["Kadenz"]
assert recs[0]["brand_raw"] == "SONY" and recs[1]["model_raw"] == "MDR Z1R"
assert "brand_raw" not in recs[2]
print("canonical ok")

recs = [{"brand": "Sennheiser", "model": "HD800"}] * 3 + [{"brand": "Senheisser", "model": "hd800"}]
recs = [dict(r) for r in recs]
extract.canonical(recs, extract.load("formats/28366.json"))
assert {r["brand"] for r in recs} == {"Sennheiser"}
assert {r["model"] for r in recs} == {"HD800"}, {r["model"] for r in recs}
print("brand typo does not split models ok")

cfg = extract.load("formats/28366.json")
recs = [{"brand": "Audio-Technica", "model": "ATH-ADX5000"}] * 2 + \
       [{"brand": "Audio-Technica", "model": "ADX5000"}] + \
       [{"brand": "Sony", "model": "MDR-Z1R"}, {"brand": "Sony", "model": "IER-Z1R"},
        {"brand": "Sony", "model": "Z1R"}]
extract.canonical(recs, cfg)
assert [r["model"] for r in recs[:3]] == ["ATH-ADX5000"] * 3
assert [r["model"] for r in recs[3:]] == ["MDR-Z1R", "IER-Z1R", "Z1R"]
print("prefix restore ok")

import report

assert report.width("耳罩") == 4 and report.width("HD800") == 5
assert report.pad("耳罩", 6) == "耳罩  "
assert report.pad("HD800", 3) == "HD800"
print("report ok")

assert extract.split_fields("Fiio ka13", 2) is None
assert extract.split_fields("Fiio ka13", 2, spaces=True) == ["Fiio", "ka13"]
assert extract.split_fields("系統基本滿意 不改了", 2, spaces=True) is None
assert extract.split_fields("final,VR1000 for ASMR", 2, spaces=True) == ["final", "VR1000 for ASMR"]
print("space separator ok")

recs = [{"brand": "Sennheiser", "model": f"HD{i}"} for i in range(6)] + \
       [{"brand": "Senheisser", "model": "HD600"}, {"brand": "Grado", "model": "SR325"}]
proposals, models = extract.brand_candidates(recs)
assert list(proposals) == ["Sennheiser"]
assert proposals["Sennheiser"] == [("Senheisser", 1, ["HD600"])]
assert models["Grado"] == ["SR325"]
print("brand candidates ok")

recs = [{"brand": "Denon", "model": "AH-D9200"}, {"brand": "Denon", "model": "D9200"},
        {"brand": "Grado", "model": "SR325x"}]
found = extract.prefix_candidates(recs)
assert found == {"Denon": {"ah": ("AH-D9200", "D9200")}}, found
print("prefix candidates ok")

assert extract.split_fields("1. Audio-Technica, ATH-M50x", 2) == ["Audio-Technica", "ATH-M50x"]
assert extract.split_fields("Sennheiser HD600, 動圈, 300歐姆", 4) == \
    ["Sennheiser", "HD600", "動圈", "300歐姆"]
assert extract.split_fields("Chord Electronics, Hugo 2", 2) == ["Chord Electronics", "Hugo 2"]
assert extract.split_fields("64 Audio, U12t", 2) == ["64 Audio", "U12t"]
print("numbering and shifted fields ok")

assert extract.split_fields("Beyerdynamic DT900 Pro X, 動圈", 4) == \
    ["Beyerdynamic", "DT900 Pro X", "動圈", ""]

assert extract.lines("<div>a\nb</div><div><strike>c</strike></div>") == \
    [("a", False), ("b", False), ("c", True)]
print("bare newlines ok")

assert extract.split_fields("TAGO STUDIO, T3-01, 動圈", 4) == ["TAGO", "STUDIO", "T3-01", "動圈"]
assert extract.split_fields("TAGO STUDIO, T3-01, 動圈", 4, known={"tagostudio"}) == \
    ["TAGO STUDIO", "T3-01", "動圈", ""]
print("known brands are not split ok")

cfg = extract.load("formats/24202.json")
assert "extends" not in cfg
assert cfg["_brand"]["sony"] == "Sony", cfg["_brand"].get("sony")
assert "水月雨" in cfg["brand_aliases"]["MOONDROP"]
assert cfg["categories"] == {}, cfg["categories"]
assert cfg["fields"] == ["brand", "model", "driver", "impedance"]
print("shared vocabulary ok")
