import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from pipeline import parse_feed, dedupe, classify, brief

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Introducing New Model</title><link>https://example.com/a</link>
<pubDate>Wed, 16 Dec 2026 00:00:00 GMT</pubDate><description>We launch a model.</description></item>
<item><title>Introducing New Model</title><link>https://example.com/a?utm=1</link>
<pubDate>Wed, 16 Dec 2026 00:00:00 GMT</pubDate><description>dup</description></item>
<item><title></title><link>https://example.com/b</link></item>
</channel></rss>"""
SRC = {"name": "Test", "type": "ai_company", "url": "https://example.com/feed"}

def test_parse_filters_empty():
    assert len(parse_feed(RSS, SRC)) == 2

def test_dedupe_by_url_and_title():
    items = parse_feed(RSS, SRC)
    assert len(dedupe(items)) == 1

def test_classify_and_brief_keep_source():
    b = brief(parse_feed(RSS, SRC)[0])
    assert b["category"] == "model_release"
    assert b["url"] == "https://example.com/a"
    assert 1 <= b["importance_score"] <= 5
