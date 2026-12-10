# wagtail-llm-log

This app stores a record of every LLM call made through a Wagtail site and makes them visible in the Wagtail admin.

To use, you need a Wagtail site with the OpenTelemetry SDK switched on, and LLM libraries that report their calls to it, natively or through an add-on. For example, the developer's site used wagtail-ai, which makes its LLM calls through django-ai-core and any-llm; any-llm called Anthropic's Python library, and that library reported each call to OpenTelemetry, where this app picked it up.

## Where logs appear in the Wagtail admin
- **Reports → LLM calls** lists each call: who made it, when, the provider and model, tokens in and out, how long it took, whether it failed, and the page and feature it came from. It has totals, filters, sorting and CSV/XLSX export.

  ![The LLM calls report: totals above a sortable list of calls](https://raw.githubusercontent.com/Limitless-Horizons/wagtail-llm-log/main/docs/images/report.png)

- **An "LLM usage" tab** on a page's edit screen shows that page's totals.

  ![The LLM usage tab on a page's edit screen](https://raw.githubusercontent.com/Limitless-Horizons/wagtail-llm-log/main/docs/images/page-usage-tab.png)

- **An "LLM usage" tab on each person's account screen** shows their own totals.
- **Settings → LLM logging** sets how many days logs are kept.

The app doesn't call LLMs and doesn't care what does. It listens for the OpenTelemetry signals that LLM libraries emit, so it works the same whichever provider or feature made the call. It stores no prompt or answer text.

## Requirements

- Wagtail 7.4, 8.0 or 8.1, with the [Python and Django versions](https://docs.wagtail.org/en/stable/releases/upgrading.html#compatible-django-python-versions) each of them supports
- `wagtail.contrib.settings`, which comes with Wagtail
- `opentelemetry-sdk` 1.16 or later, installed with the package
- LLM libraries that report their calls to OpenTelemetry; see [Enable other AI providers](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/how-to.md#enable-other-ai-providers)

## Installation

1. Install the package:

   ```sh
   pip install wagtail-llm-log
   ```

2. Add it to `INSTALLED_APPS`, with `wagtail.contrib.settings`, and add its middleware after `AuthenticationMiddleware`:

   ```python
   INSTALLED_APPS = [
       # ...
       "wagtail.contrib.settings",
       "wagtail_llm_log",
       # ...
   ]

   MIDDLEWARE = [
       # ... after AuthenticationMiddleware
       "wagtail_llm_log.recording.LLMLogMiddleware",
   ]
   ```

3. Create its tables:

   ```sh
   python manage.py migrate
   ```

4. Switch OpenTelemetry on and add the app's listener, as the [tutorial](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/tutorial.md#2-switch-opentelemetry-on) shows.

## Docs

- [Tutorial](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/tutorial.md): install it and see your first log.
- [How-to](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/how-to.md): add the page tab, grant access, enable other AI providers, run the cleanup.
- [Reference](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/reference.md): fields, permission, settings, command.
- [Explanation](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/docs/explanation.md): how a call becomes a log, and what isn't logged.

## Links

- [Changelog](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/CHANGELOG.md)
- [Contributing](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/CONTRIBUTING.md)
- [Security policy](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/SECURITY.md)
- [Agents](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/AGENTS.md)

## License

BSD-3-Clause. See [LICENSE](https://github.com/Limitless-Horizons/wagtail-llm-log/blob/main/LICENSE).

Written with Claude.
