# Architecture

```
Official public RSS (5 sources)
  -> collectors (src/collectors/feeds.py)
  -> normalize + dedupe + classify + importance (src/pipeline.py)
  -> bilingual brief (template now; model API next)
  -> markdown report (examples/sample-report.md)
  -> Telegram human review (planned, src/notifier)
```

Design choices: Python standard library only for MVP (zero install, zero cost);
n8n scheduling and Supabase storage are later steps, added only when a paying
pilot needs them. Every record keeps title/source/url/published_at so any
summary can be traced back to the original announcement.
