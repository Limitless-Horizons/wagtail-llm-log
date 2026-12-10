# Tutorial: your first LLM log

This takes a Wagtail site that already calls an LLM, for example through Wagtail AI with Anthropic, and ends with that call listed in the admin.

## 1. Install

Install the package, which brings `opentelemetry-sdk` with it:

```sh
pip install wagtail-llm-log
```

Then in settings:

```python
INSTALLED_APPS = [
    # ...
    "wagtail_llm_log",
    "wagtail.contrib.settings",
]

MIDDLEWARE = [
    # ... after AuthenticationMiddleware
    "wagtail_llm_log.recording.LLMLogMiddleware",
]
```

Run `python manage.py migrate`.

## 2. Switch OpenTelemetry on

The site does this once, at startup, in the `ready()` of one of its own apps:

```python
from django.apps import AppConfig


class MySiteConfig(AppConfig):
    name = "mysite"

    def ready(self):
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from wagtail_llm_log.recording import Listener

        # Use the provider that is already there, if something set one up.
        provider = trace.get_tracer_provider()
        if not isinstance(provider, TracerProvider):
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
        provider.add_span_processor(Listener())
```

OpenTelemetry allows one provider per process. This code adds the listener to the provider your site already has, and creates one only when there is none.

## 3. Make a call

Sign in to the admin as a superuser, edit a page and use an AI feature.

![A page's edit screen, with the Wagtail AI wand beside the title](images/page-edit.png)

Here the feature is Wagtail AI's wand beside a field. The "LLM usage" tab in the picture is one you add later; see "Next" below.

## 4. See it

Open **Reports → LLM calls**. The call is listed with your name, the model, the tokens and the page you were editing.

![The LLM calls report](images/report.png)

## 5. See your own usage

Open your account screen and choose the **LLM usage** tab. It shows the totals of your own calls, and needs no setup or permission.

![The LLM usage tab on the account screen](images/account-usage-tab.png)

## Next

- [Add the "LLM usage" tab to your page types](how-to.md#show-llm-usage-on-a-pages-edit-screen), to see what each page cost:

  ![The LLM usage tab on a page's edit screen](images/page-usage-tab.png)

- [Schedule the daily cleanup](how-to.md#delete-old-logs). Until you do, no log is ever deleted.

- [Change how long logs are kept](how-to.md#change-how-long-logs-are-kept), under **Settings → LLM logging**:

  ![The LLM logging setting](images/settings.png)
