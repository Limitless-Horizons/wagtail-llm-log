# Reference

## `LLMLog`

One row per call. Rows are written by the middleware and never edited.

| Field | Holds | From |
|---|---|---|
| `called_at` | When the call was made | The span's start |
| `answered_at` | When the response was received | The span's end |
| `seconds` | The time between them | |
| `user` | The signed-in person; empty once the account is deleted | The request |
| `user_name` | Their username as text, kept after the account is deleted | The request |
| `provider` | The company providing the model | `gen_ai.provider.name`, or the older `gen_ai.system` |
| `model` | The model | `gen_ai.request.model` |
| `tokens_in` | Tokens sent | `gen_ai.usage.input_tokens` |
| `tokens_out` | Tokens returned | `gen_ai.usage.output_tokens` |
| `error` | The kind of failure; empty when the call was answered | `error.type` |
| `url` | The path of the admin screen the call was made from, without its query string | The request's `Referer`, or its own path |
| `page` | The page being edited, when `url` is a page's edit screen; empty once the page is deleted | `url` |
| `feature` | The name of the URL that handled the request, such as `wagtail_ai:basic_prompt` | The request |

A span is logged when it carries `gen_ai.request.model`.

`LLMLog.objects.filter(...).totals()` returns `calls`, `seconds`, `tokens_in` and `tokens_out`.

## Permission

`wagtail_llm_log.view_llmlog`, "Can view LLM logs". It is the model's only permission.

## Settings → LLM logging

| Field | Default | Meaning |
|---|---|---|
| Keep LLM logs for | 365 | Days before `expire_llm_logs` deletes a log. 0 keeps logs forever. |

The setting deletes nothing by itself. It takes effect when `expire_llm_logs` runs, and the site schedules that; see [Delete old logs](how-to.md#delete-old-logs).

## `expire_llm_logs`

Deletes logs older than the retention period and prints `deleted: llm_logs=N`. With `--dry-run`, prints `would delete: llm_logs=N` and deletes nothing.

When the retention period is 0 it deletes nothing and prints `nothing deleted: logs are kept forever (the retention period is 0)`.

Nothing runs it for you. Schedule it once a day.

## Python

| Name | What it is |
|---|---|
| `wagtail_llm_log.recording.Listener` | The OpenTelemetry span processor to add to the site's tracer provider |
| `wagtail_llm_log.recording.LLMLogMiddleware` | The middleware; place it after `AuthenticationMiddleware` |
| `wagtail_llm_log.panels.llm_usage_tab()` | The "LLM usage" tab for a page type's `TabbedInterface` |
| `wagtail_llm_log.panels.LLMUsagePanel` | The panel inside that tab, for placing elsewhere |
