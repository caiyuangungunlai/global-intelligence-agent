# AGENTS.md
## Project
Global Intelligence Agent (GIA) — Project 001 by opc|贝多丰
## Mission
Build an AI-powered intelligence pipeline for monitoring public information
from AI and Web3 projects, producing bilingual, source-traceable briefs.
## Primary users
AI and Web3 project teams (operations, community, content).
## Languages
Chinese and English. Owner's English is limited: English output is AI-generated
and human-reviewed before any external use.
## Core workflow
1. Collect public information (official RSS / public APIs only).
2. Normalize and deduplicate records.
3. Classify information and score importance.
4. Generate bilingual summaries.
5. Preserve original source links.
6. Send drafts to Telegram for human review (planned).
7. Record execution logs.
## Development principles
- Smallest working version first; simple, maintainable solutions.
- Use APIs and existing services; do not train models.
- Never invent facts, sources, dates, or announcements.
- Every summary preserves its original source link.
- Handle API errors and missing fields safely; log honestly.
- Tests for important processing logic; document setup and usage.
## Security rules
- Never commit API keys, bot tokens, passwords, private keys, seed phrases,
  wallet addresses, or customer data.
- Secrets from environment variables only (.env is gitignored).
- Do not execute untrusted code or workflows.
- No publication or sending without human approval.
- No wallet transfers, no automated trading, no investment advice.
## Working procedure
Before changes: inspect repo, explain plan, list files.
After changes: run tests, report changed files and results honestly,
list remaining issues, never claim deployment unless verified.
