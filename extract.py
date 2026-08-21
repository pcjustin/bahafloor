#!/usr/bin/env python3
"""Turn scraped floors into one gear record per line, driven by a format config.

Usage: extract.py formats/28366.json posts.jsonl > gear.jsonl
"""
import collections
import difflib
import json
import pathlib
import re
import sys

from bs4 import BeautifulSoup, NavigableString, Tag

BLOCK = {"div", "p", "li", "tr", "blockquote", "h1", "h2", "h3", "h4", "pre"}
SEPARATORS = ",，、"
TRIM = " \t:：*＊●•·【】[]()（）"
HAS_ALNUM = re.compile(r"[0-9A-Za-z]")
NUMBERING = re.compile(r"^\d{1,2}\s*[.、)）]\s*")


def lines(html):
    """Flatten post HTML into lines, flagging text inside strikethrough tags."""
    out = [("", False)]

    def walk(node, sold):
        for c in node.children:
            if isinstance(c, NavigableString):
                out[-1] = (out[-1][0] + str(c), out[-1][1] or sold)
            elif isinstance(c, Tag):
                if c.name == "br":
                    out.append(("", False))
                elif c.name == "img":
                    continue
                elif c.name in BLOCK:
                    if out[-1][0].strip():
                        out.append(("", False))
                    walk(c, sold)
                    out.append(("", False))
                else:
                    walk(c, sold or c.name in ("strike", "s", "del"))

    walk(BeautifulSoup(html, "html.parser"), False)
    # bare newlines inside a text node are line breaks too, not part of a value
    return [(part.replace("\xa0", " ").strip(), struck)
            for text, struck in out
            for part in text.split("\n") if part.strip()]


ROMAN = [("mkiii", "mk3"), ("mkii", "mk2"), ("markiii", "mk3"), ("markii", "mk2"),
         ("mark3", "mk3"), ("mark2", "mk2")]


def fold(text):
    """Collapse spelling noise so variants of one name share a key."""
    key = re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", text.lower())
    for old, new in ROMAN:
        key = key.replace(old, new)
    return key


def load(path):
    cfg = json.load(open(path, encoding="utf-8"))
    base = cfg.pop("extends", None)
    if base:
        # shared vocabulary loses to the thread's own entries, never overwrites
        shared = json.load(open(pathlib.Path(path).parent / base, encoding="utf-8"))
        for key in ("brand_aliases", "model_prefixes", "categories"):
            merged = {k: list(v) for k, v in shared.get(key, {}).items()}
            for name, values in cfg.get(key, {}).items():
                merged[name] = sorted(set(merged.get(name, [])) | set(values))
            if merged:
                cfg[key] = merged
    cfg["_alias"] = {a.strip(TRIM): canon
                     for canon, aliases in cfg["categories"].items()
                     for a in aliases}
    cfg["_brand"] = {fold(a): canon
                     for canon, aliases in cfg.get("brand_aliases", {}).items()
                     for a in [canon] + aliases}
    return cfg


def pick(counters):
    return {k: c.most_common(1)[0][0] for k, c in counters.items()}


def restore_prefixes(models, cfg):
    """Map a model written without its brand prefix onto the prefixed spelling.

    Only unambiguous cases are mapped: Sony sells both MDR-Z1R and IER-Z1R, so
    a bare "Z1R" is left alone rather than folded into either.
    """
    remap = {}
    for brand, prefixes in cfg.get("model_prefixes", {}).items():
        keys = {k for b, k in models if b == brand}
        for key in keys:
            hit = [fold(p) + key for p in prefixes if fold(p) + key in keys]
            if len(hit) == 1:
                remap[(brand, key)] = hit[0]
    return remap


def canonical(records, cfg):
    """Pick one display spelling per folded key, preferring the most common."""
    brands = collections.defaultdict(collections.Counter)
    for rec in records:
        brands[fold(rec["brand"])][rec["brand"]] += 1
    best = pick(brands)
    for rec in records:
        raw = rec["brand"]
        key = fold(raw)
        rec["brand"] = cfg["_brand"].get(key) or best[key]
        if raw != rec["brand"]:
            rec["brand_raw"] = raw

    # models are grouped under the canonical brand, so a brand typo does not
    # split its models into a group of their own
    models = collections.defaultdict(collections.Counter)
    for rec in records:
        if "model" in rec:
            models[(rec["brand"], fold(rec["model"]))][rec["model"]] += 1
    remap = restore_prefixes(models, cfg)
    merged = collections.defaultdict(collections.Counter)
    for key, counter in models.items():
        merged[(key[0], remap.get(key, key[1]))].update(counter)
    best = pick(merged)
    for rec in records:
        if "model" in rec:
            raw = rec["model"]
            key = (rec["brand"], fold(raw))
            rec["model"] = best[(rec["brand"], remap.get(key, key[1]))]
            if raw != rec["model"]:
                rec["model_raw"] = raw
    return records


def full_brands(posts, cfg):
    """Brands seen in a line that already fills every field.

    Such a brand is real even when it contains a space, so `split_fields` must
    not break it apart on a later line that leaves the last field blank.
    """
    n = len(cfg["fields"])
    found = set()
    for post in posts:
        for text, _ in lines(post["html"]):
            parts = re.split(f"[{SEPARATORS}]", NUMBERING.sub("", text), maxsplit=n - 1)
            if len(parts) >= n and parts[0].strip(TRIM):
                found.add(fold(parts[0]))
    return found


def split_fields(text, n, spaces=False, known=()):
    """Split a line into n fields; the last field keeps any extra separators.

    Whitespace is a fallback separator only, and only for lines carrying a
    latin word, so that Chinese prose is not mistaken for a gear entry.
    """
    text = NUMBERING.sub("", text)
    parts = re.split(f"[{SEPARATORS}]", text, maxsplit=n - 1)
    if n > 2 and 2 <= len(parts) < n and " " in parts[0].strip() \
            and fold(parts[0]) not in known:
        # "Sennheiser HD600, 動圈, 300歐姆": a space stands in for the first comma
        parts = parts[0].strip().split(maxsplit=1) + parts[1:]
    if len(parts) < 2:
        if not spaces or not HAS_ALNUM.search(text):
            return None
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            return None
    parts = [p.strip(TRIM) for p in parts]
    if not parts[0] or not parts[1]:
        return None
    return parts + [""] * (n - len(parts))


def records(post, cfg, known=()):
    category = cfg["default_category"]
    for text, struck in lines(post["html"]):
        canon = cfg["_alias"].get(text.strip(TRIM))
        if canon:
            category = canon
            continue
        if not HAS_ALNUM.search(text):
            continue
        parts = split_fields(text, len(cfg["fields"]), cfg.get("space_separator"), known)
        if not parts:
            continue
        rec = {"floor": post["floor"], "userid": post["userid"],
               "username": post["username"], "category": category}
        rec.update(zip(cfg["fields"], parts))
        if struck:
            rec["struck"] = True
        yield rec


def headings(posts, cfg):
    """Short lines that were skipped: candidates for a missing category alias."""
    found = collections.Counter()
    for post in posts:
        for text, _ in lines(post["html"]):
            bare = text.strip(TRIM)
            if 0 < len(bare) <= 10 and not cfg["_alias"].get(bare) \
                    and not split_fields(text, len(cfg["fields"]), cfg.get("space_separator")):
                found[bare] += 1
    return found


def brand_candidates(records, rare=4, common=5, ratio=0.8):
    """Rare brand spellings that closely resemble a common one.

    This is the input to `brand_aliases`, not a substitute for it: near
    matches are often distinct brands, so every row needs a human decision.
    """
    counts = collections.Counter(rec["brand"] for rec in records)
    models = collections.defaultdict(list)
    for rec in records:
        models[rec["brand"]].append(rec.get("model", ""))
    head = {fold(b): b for b, n in counts.items() if n >= common}
    proposals = collections.defaultdict(list)
    for brand, n in counts.items():
        if n > rare:
            continue
        hit = difflib.get_close_matches(fold(brand), head, n=1, cutoff=ratio)
        if hit and fold(brand) != hit[0]:
            proposals[head[hit[0]]].append((brand, n, models[brand][:2]))
    return {k: sorted(v) for k, v in sorted(proposals.items())}, models


def prefix_candidates(records, max_len=8):
    """Prefixes that some people omit, found by pairing long and short models.

    A model key that is another key's tail, under the same brand, means one
    of them dropped a prefix such as ATH or MDR.
    """
    models = collections.defaultdict(dict)
    for rec in records:
        if "model" in rec:
            models[rec["brand"]].setdefault(fold(rec["model"]), rec["model"])
    found = collections.defaultdict(dict)
    for brand, keys in models.items():
        for short in keys:
            if len(short) < 4:
                continue
            for long in keys:
                if long != short and long.endswith(short) \
                        and 1 <= len(long) - len(short) <= max_len:
                    prefix = long[:len(long) - len(short)]
                    found[brand].setdefault(prefix, (keys[long], keys[short]))
    return {b: c for b, c in sorted(found.items())}


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    flags = {a for a in argv if a.startswith("--")}
    argv = [a for a in argv if not a.startswith("--")]
    if len(argv) < 2:
        sys.exit(__doc__)
    cfg = load(argv[1])
    src = open(argv[2], encoding="utf-8") if len(argv) > 2 else sys.stdin
    skip = set(cfg["exclude_floors"])
    posts = [json.loads(raw) for raw in src]
    posts = [p for p in posts if p["floor"] not in skip]
    if "--headings" in flags:
        for text, n in headings(posts, cfg).most_common(40):
            print(f"{n:>4}  {text}")
        return
    known = full_brands(posts, cfg)
    out = canonical([rec for post in posts for rec in records(post, cfg, known)], cfg)
    if "--brands" in flags:
        proposals, models = brand_candidates(out)
        for canon, similar in proposals.items():
            print(f"{canon}  例如 {', '.join(models[canon][:2])}")
            for brand, n, sample in similar:
                print(f"    <- {brand} ({n})  例如 {', '.join(sample)}")
        print("\n  \"brand_aliases\": {")
        rows = [f'    {json.dumps(c, ensure_ascii=False)}: '
                f'{json.dumps([b for b, _, _ in v], ensure_ascii=False)}'
                for c, v in proposals.items()]
        print(",\n".join(rows))
        print("  }")
        return
    if "--prefixes" in flags:
        found = prefix_candidates(out)
        known = {b: {fold(p) for p in ps} for b, ps in cfg.get("model_prefixes", {}).items()}
        rows = {}
        for brand, prefixes in found.items():
            new = [p for p in prefixes if p not in known.get(brand, ())]
            if new:
                rows[brand] = new
                print(brand)
                for p in new:
                    long, short = prefixes[p]
                    print(f"    <- {p.upper()}  例如 {long} 對上 {short}")
        print("\n  \"model_prefixes\": {")
        print(",\n".join(f'    {json.dumps(b, ensure_ascii=False)}: '
                         f'{json.dumps([p.upper() for p in ps], ensure_ascii=False)}'
                         for b, ps in rows.items()))
        print("  }")
        return
    for rec in out:
        print(json.dumps(rec, ensure_ascii=False))
    counts = collections.Counter(rec["category"] for rec in out)
    summary = "  ".join(f"{k or 'null'} {v}" for k, v in counts.most_common())
    print(f"{len(out)} records   {summary}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
