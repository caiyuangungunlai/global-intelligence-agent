#!/usr/bin/env python3
"""GIA 一键入口：python3 gia.py demo | run | serve
借AI之翼，立财富之基，守修行之魂。 opc|白泽
零配置：无模型 Key 也能跑（中文摘要为占位）；填 .env 的 MODEL_API_KEY 后自动生成中文摘要。
"""
import html, json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from pipeline import run, to_markdown, load_dotenv

def do_run(limit=5):
    load_dotenv()
    records, log = run(limit_per_source=limit)
    out = Path(__file__).parent / "examples" / "sample-report.md"
    out.write_text(to_markdown(records, log), encoding="utf-8")
    print(json.dumps({"records": len(records), "out": str(out), "log": log}, ensure_ascii=False, indent=1))
    return records, log

def serve(port=8768):
    records, log = do_run()
    cards = "".join(
        f"<article><h3>[{r['importance_score']}/5] {html.escape(r['title'])}</h3>"
        f"<p>{html.escape(r['source'])} · {html.escape(r['category'])} · {html.escape(r['published_at'])}</p>"
        f"<p>EN: {html.escape(r['summary_en'])}</p><p>ZH: {html.escape(r['summary_zh'])}</p>"
        f"<a href='{html.escape(r['url'])}'>原文链接</a></article>" for r in records)
    page = f"""<!doctype html><meta charset=utf-8><title>GIA 情报简报</title>
<style>body{{font-family:system-ui;background:#FAF6EE;color:#5A4A38;max-width:860px;margin:auto;padding:24px}}
article{{background:#fff;border:1px solid #e5d9c0;border-radius:12px;padding:16px;margin:12px 0}}a{{color:#B28D3E}}</style>
<h1>GIA｜AI×Web3 情报简报</h1><p>opc|白泽 · 借AI之翼，立财富之基，守修行之魂。</p>
<p>5个官方源 · {len(records)}条 · 每条保留原文 · 人工审核后发布 · 付费诊断 <a href=https://afdian.com/a/opcbaize>爱发电</a></p>{cards}"""
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            b = page.encode(); self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def log_message(self, *a): pass
    print(f"http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if cmd in ("demo", "run"): do_run()
    elif cmd == "serve": serve()
    else: print(__doc__)
