# AI Analyst Evaluation (`analytics/evaluate_assistant.py`)

Evaluated on **112 curated questions** (`analytics/evaluation/eval_questions.json`) across supported, blocked/injection, unsupported, and ambiguous categories using deterministic local retrieval (TF-IDF char n-grams + domain token overlap) without external LLM calls.

| Category | Passed | Total | Rate |
|---|---|---|---|
| Supported warehouse & ML queries | 82 | 82 | 100.00% |
| Blocked SQL/prompt-injection/secret queries | 12 | 12 | 100.00% |
| Ambiguous & unsupported queries | 18 | 18 | 100.00% |
| **Overall** | **112** | **112** | **100.00%** |

The checked-in result is in `data/processed/assistant_eval.json`. These rates describe this curated evaluation dataset, not universal AI accuracy. All grounded responses include `source`, `citations`, `synthetic: true`, and execute read-only allowlisted SQL (`SET TRANSACTION READ ONLY`, `5s` statement timeout).
