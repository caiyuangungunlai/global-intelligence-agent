# Global Intelligence Agent (GIA)

**Project 001 · opc|白泽**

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

## 直接用（中文傻瓜版）

借AI之翼，立财富之基，守修行之魂。

```bash
python3 gia.py demo    # 立刻生成最新简报 examples/sample-report.md
python3 gia.py serve   # 网页版 http://127.0.0.1:8768
./start.sh             # 一键启动网页版
python3 src/pipeline.py --limit 5 --json   # 带 JSON 导出
```

中文摘要：无 Key 时为占位（不编造）；把免费模型 Key 填进 `.env` 的
`MODEL_API_KEY`（OpenRouter 或 OrcaRouter 等 OpenAI 兼容接口，改
`MODEL_API_BASE`/`MODEL_NAME` 即可，Key 不进聊天/GitHub），再跑即自动生成。
