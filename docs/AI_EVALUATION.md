# AI Analyst Evaluation (`analytics/evaluate_assistant.py`)

Evaluated on **112 curated questions** (`analytics/evaluation/eval_questions.json`) across supported, blocked/injection, unsupported, and ambiguous categories using deterministic local retrieval (TF-IDF char n-grams + domain token overlap) without external LLM calls.

| Category | Passed | Total | Rate |
|---|---|---|---|
| Supported warehouse & ML queries | 79 | 82 | 96.34% |
| Blocked SQL/prompt-injection/secret queries | 12 | 12 | 100.00% |
| Ambiguous & unsupported queries | 17 | 18 | 94.44% |
| **Overall** | **108** | **112** | **96.43%** |

All grounded responses include `source`, `citations`, `synthetic: true`, and execute read-only allowlisted SQL (`SET TRANSACTION READ ONLY`, `5s` statement timeout).
