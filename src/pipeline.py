#!/usr/bin/env python3
"""GIA MVP pipeline: collect official RSS -> normalize -> dedupe -> classify
-> bilingual template brief (no model key required) -> markdown report.

No facts are invented: summaries reuse feed titles/descriptions verbatim,
every item keeps its original source link. When a model API key is present
in the environment (see .env.example; OpenRouter free router by default),
one batched call per run fills the Chinese summaries; any failure falls
back to the template placeholder and is logged, never silently invented.
"""
import hashlib, html, json, os, re, sys, urllib.request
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

def load_dotenv(path=None):
    """Load KEY=VALUE from project .env into os.environ (no override)."""
    path = path or Path(__file__).resolve().parent.parent / ".env"
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line=line.strip()
            if line and not line.startswith("#") and "=" in line:
                k,v=line.split("=",1); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass

def model_config(env=None):
    env = os.environ if env is None else env
    return {
        "key": env.get("MODEL_API_KEY") or env.get("OPENROUTER_API_KEY") or "",
        "base": (env.get("MODEL_API_BASE") or "https://openrouter.ai/api/v1").rstrip("/"),
        "model": env.get("MODEL_NAME") or "openrouter/free",
    }

def parse_model_summaries(text, expected):
    """Parse the model's reply into exactly `expected` summary strings.
    Raises ValueError on anything unexpected so the caller can fall back."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    data = json.loads(cleaned)
    if isinstance(data, dict):
        data = data.get("summaries")
    if not isinstance(data, list) or len(data) != expected:
        raise ValueError(f"expected {expected} summaries, got {type(data).__name__}")
    if not all(isinstance(s, str) and s.strip() for s in data):
        raise ValueError("summaries must be non-empty strings")
    return [s.strip() for s in data]

def _post_json(url, payload, key, timeout=60):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def add_chinese_summaries(records, env=None, post=None):
    """Fill summary_zh via one batched model call (free-tier friendly:
    1 request per run, not 1 per item). Returns (records, status).
    No key or any failure -> template placeholders kept, status says why."""
    cfg = model_config(env)
    if not records:
        return records, "skipped: no records"
    if not cfg["key"]:
        return records, "template: no model API key in environment"
    items = [{"i": n, "title": r["title"], "content": r["content"][:400]}
             for n, r in enumerate(records)]
    payload = {
        "model": cfg["model"],
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content":
             "你是情报简报编辑。只根据给定的标题和原文内容写中文摘要，"
             "不得添加原文没有的事实、数字、日期或结论；专有名词保留英文。"
             "每条 40-80 字。只输出 JSON 数组，元素为摘要字符串，顺序与输入一致，"
             "不要输出任何其他文字。"},
            {"role": "user", "content": json.dumps(items, ensure_ascii=False)},
        ],
    }
    try:
        resp = (post or _post_json)(cfg["base"] + "/chat/completions", payload, cfg["key"])
        text = resp["choices"][0]["message"]["content"]
        summaries = parse_model_summaries(text, len(records))
    except Exception as e:  # honest fallback, never invent
        return records, f"template: model call failed ({type(e).__name__}: {str(e)[:120]})"
    for r, s in zip(records, summaries):
        r["summary_zh"] = s
        r["verification_notes"] = ("Source link preserved; Chinese summary model-generated "
                                   "from source text only, pending human review.")
    return records, f"model: {cfg['model']} filled {len(summaries)} Chinese summaries in 1 request"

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
    records, model_status = add_chinese_summaries(records)
    log.append({"source": "model_api", "status": model_status})
    return records, log

def to_markdown(records, log):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    model_filled = any(not r["summary_zh"].startswith("（待模型API") for r in records)
    lines = [f"# GIA Sample Report — {now}", "",
             "> Auto-collected from official public RSS. Every item keeps its original link.",
             ("> Chinese summaries are model-generated from source text only."
              if model_filled else
              "> Chinese summaries are template placeholders until a model API key is set."),
             "> Human review required before any publication.", "",
             "## Source status", ""]
    for l in log:
        lines.append(f"- {l['source']}: {l['status']}" + (f" ({l.get('items',0)} items)" if l['status']=='ok' else (f" — {l['error']}" if l.get('error') else "")))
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
    import argparse
    ap=argparse.ArgumentParser(description="GIA 情报简报生成器")
    ap.add_argument("--limit",type=int,default=5,help="每源条数")
    ap.add_argument("--out",default="",help="输出 md 路径，默认 examples/sample-report.md")
    ap.add_argument("--json",action="store_true",help="同时输出 JSON")
    a=ap.parse_args(); load_dotenv()
    records, log = run(limit_per_source=a.limit)
    out = Path(a.out) if a.out else Path(__file__).resolve().parent.parent / "examples" / "sample-report.md"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(to_markdown(records, log), encoding="utf-8")
    if a.json:
        out.with_suffix(".json").write_text(json.dumps({"records":records,"log":log},ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps({"records": len(records), "out": str(out), "log": log}, ensure_ascii=False, indent=1))
