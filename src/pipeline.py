#!/usr/bin/env python3
"""GIA MVP pipeline: collect official RSS -> normalize -> dedupe -> classify
-> bilingual template brief (no model key required) -> markdown report.

No facts are invented: summaries reuse feed titles/descriptions verbatim,
every item keeps its original source link. When a model API key is added
(see .env.example), processors can replace the template summary.
"""
import hashlib, html, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from collectors.feeds import SOURCES

KEYWORDS = {
    "model_release": ["model", "gpt", "gemini", "llm", "release", "launch"],
    "product_update": ["update", "feature", "api", "sdk", "tool"],
    "ecosystem": ["grant", "hackathon", "community", "ecosystem", "developer"],
    "security": ["security", "vulnerability", "exploit", "audit"],
    "governance": ["governance", "proposal", "vote", "upgrade"],
}

def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "GlobalIntelligenceAgent/0.1 (+public RSS reader)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def parse_feed(xml_bytes, source):
    root = ET.fromstring(xml_bytes)
    items = []
    # RSS 2.0
    for it in root.iter("item"):
        get = lambda tag: clean(it.findtext(tag) or "")
        items.append({"title": get("title"), "url": get("link"),
                      "published_at": get("pubDate"), "content": get("description")[:600]})
    # Atom
    if not items:
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for e in root.findall("a:entry", ns):
            link = e.find("a:link", ns)
            items.append({"title": clean(e.findtext("a:title", "", ns)),
                          "url": link.get("href", "") if link is not None else "",
                          "published_at": e.findtext("a:updated", "", ns),
                          "content": clean(e.findtext("a:summary", "", ns))[:600]})
    for i in items:
        i["source"] = source["name"]; i["source_type"] = source["type"]
    return [i for i in items if i["title"] and i["url"].startswith("http")]

def classify(item):
    text = (item["title"] + " " + item["content"]).lower()
    for cat, words in KEYWORDS.items():
        if any(w in text for w in words):
            return cat
    return "general"

def importance(item):
    text = (item["title"] + " " + item["content"]).lower()
    score = 2
    if any(w in text for w in ["launch", "release", "introducing", "announce"]):
        score += 2
    if any(w in text for w in ["security", "upgrade", "mainnet"]):
        score += 1
    return min(score, 5)

def dedupe(items):
    seen, out = set(), []
    for i in items:
        key = hashlib.sha256((i["url"].split("?")[0] + i["title"].lower()).encode()).hexdigest()
        if key not in seen:
            seen.add(key); out.append(i)
    return out

def brief(item):
    """Template bilingual brief. Chinese side is a structured placeholder
    until a model API is connected; it never invents facts."""
    return {
        **item,
        "category": classify(item),
        "importance_score": importance(item),
        "summary_en": item["content"][:280] or item["title"],
        "summary_zh": "（待模型API生成中文摘要）原文标题：" + item["title"],
        "verification_notes": "Source link preserved; summary pending human review.",
    }

def run(limit_per_source=5):
    all_items, log = [], []
    for s in SOURCES:
        try:
            items = parse_feed(fetch(s["url"]), s)[:limit_per_source]
            all_items += items
            log.append({"source": s["name"], "status": "ok", "items": len(items)})
        except Exception as e:  # keep running, record honestly
            log.append({"source": s["name"], "status": "error", "error": str(e)[:200]})
    records = [brief(i) for i in dedupe(all_items)]
    records.sort(key=lambda r: -r["importance_score"])
    return records, log

def to_markdown(records, log):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# GIA Sample Report — {now}", "",
             "> Auto-collected from official public RSS. Every item keeps its original link.",
             "> Chinese summaries are template placeholders until a model API is connected.",
             "> Human review required before any publication.", "",
             "## Source status", ""]
    for l in log:
        lines.append(f"- {l['source']}: {l['status']}" + (f" ({l.get('items',0)} items)" if l['status']=='ok' else f" — {l.get('error','')}"))
    lines += ["", f"## Briefs ({len(records)} after dedupe)", ""]
    for r in records:
        lines += [f"### [{r['importance_score']}/5] {r['title']}", "",
                  f"- Source: {r['source']} ({r['source_type']}) · Category: {r['category']}",
                  f"- Published: {r['published_at']}",
                  f"- EN: {r['summary_en']}",
                  f"- ZH: {r['summary_zh']}",
                  f"- Original: {r['url']}", ""]
    return "\n".join(lines)

if __name__ == "__main__":
    records, log = run()
    out = Path(__file__).resolve().parent.parent / "examples" / "sample-report.md"
    out.write_text(to_markdown(records, log), encoding="utf-8")
    print(json.dumps({"records": len(records), "log": log}, ensure_ascii=False, indent=1))
