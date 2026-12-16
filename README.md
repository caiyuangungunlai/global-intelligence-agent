# Global Intelligence Agent (GIA)

**Project 001 · opc|贝多丰**

An AI-powered intelligence pipeline for monitoring global AI and Web3 projects,
generating bilingual summaries, and delivering human-reviewed reports.

把分散在全球公开渠道的 AI 和 Web3 项目信息，自动转化为有来源、可追溯的中英文情报简报。

## Status

MVP v0.1 — runnable today, zero cost, Python standard library only.

- Collects 5 official public RSS sources (2 AI company blogs, 2 Web3 project blogs, 1 developer changelog)
- Normalizes, deduplicates, classifies, scores importance (1-5)
- Produces bilingual briefs (English from source text; Chinese template until a model API is connected)
- Every brief preserves its original source link; human review required before publication

## Run

```bash
python3 src/pipeline.py
# writes examples/sample-report.md and prints a JSON run log
```

## Roadmap

See [docs/roadmap.md](docs/roadmap.md). Next: model API bilingual summaries,
Telegram human-review bot, n8n scheduling, client pilot.

## Security

No secrets in this repo. Keys come from environment variables only.
See [docs/security.md](docs/security.md) and [AGENTS.md](AGENTS.md).
