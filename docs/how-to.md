# How-to

## Let someone see the LLM calls report

In **Settings → Groups**, tick "Can view LLM logs" for the group, under Object permissions in the "LLM log" row. (The "LLM logging" row is for the retention setting.) Members see **Reports → LLM calls** and the "LLM usage" tab on pages. Superusers always do.

Everyone sees their own totals on the "LLM usage" tab of their account screen, with no permission needed.

## Show LLM usage on a page's edit screen

The app supplies the tab; you add it to the page types that should show it. A page type with a tab of its own has to list all its tabs:

```python
from wagtail.admin.panels import ObjectList, TabbedInterface
from wagtail.models import Page
from wagtail_llm_log.panels import llm_usage_tab


class ArticlePage(Page):
    content_panels = Page.content_panels + [...]

    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Content"),
            ObjectList(Page.promote_panels, heading="Promote"),
            ObjectList(Page.settings_panels, heading="Settings"),
            llm_usage_tab(),
        ]
    )
```

The tab is shown only to people who may view LLM logs. Its figures are fetched again each time a tab on the screen is opened, so a call made since the screen loaded is counted without reloading.

## See what one page, feature or person cost

Open **Reports → LLM calls** and filter by page, feature or user. The totals above the table are for the rows the filters leave. Filters combine: page and feature together answer "how much did feature A cost on page Y?".

## Enable other AI providers

The app has no provider-specific code, so there is nothing to change in it. A provider's calls are logged when something on the site reports them to OpenTelemetry under its standard names for LLM calls. What that takes depends on the provider's library:

| Provider | What to do |
|---|---|
| Anthropic | Nothing. Its Python library reports calls once OpenTelemetry is on. |
| Mistral | Install `mistralai[telemetry]` and call its `configure_telemetry` at startup, per Mistral's documentation. |
| OpenAI | Install `opentelemetry-instrumentation-openai` (OpenLLMetry's) and call its instrumentor at startup. OpenTelemetry's own `opentelemetry-instrumentation-openai-v2` reports plain chat completions only, so structured-output and Responses API calls would go unlogged. |
| Any other | Look for OpenTelemetry support in the provider's library, or an `opentelemetry-instrumentation-*` package for it. |

Anthropic and OpenAI have been run with this app. To check another, make a call and look for it in the report.

## Change how long logs are kept

**Settings → LLM logging**, "Keep LLM logs for". The default is 365 days. Set it to 0 to keep logs forever.

The setting takes effect only when the cleanup command runs; see [Delete old logs](#delete-old-logs).

## Delete old logs

Installing the app deletes nothing. Logs older than the retention period are deleted only when this command runs, and running it is the site's job:

```
python manage.py expire_llm_logs
```

Schedule it once a day with whatever your host offers for running a command on a timer.

**On a server with cron**, add a line to the crontab of the user the site runs as, using your own paths:

```
30 3 * * * cd /srv/mysite && /srv/mysite/.venv/bin/python manage.py expire_llm_logs
```

**On Heroku**, add the Heroku Scheduler add-on, open it, and create a job that runs daily:

```
heroku addons:create scheduler:standard
heroku addons:open scheduler
```

The job's command is `python manage.py expire_llm_logs`. The time you pick for a daily job is in UTC. The add-on is free; each run uses a one-off dyno, which counts toward the app's dyno usage.

**Anywhere else**, use the host's scheduler (a Kubernetes CronJob, a scheduled container task, a systemd timer) to run the same command in the site's environment, with the site's settings and database.

To check it, run the command by hand with `--dry-run`. It prints `would delete: llm_logs=N` and deletes nothing. A scheduled run prints `deleted: llm_logs=N`; keep that output wherever your scheduler logs.

A missed day loses nothing. Each run deletes everything past the retention period, so the next run catches up.
