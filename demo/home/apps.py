from django.apps import AppConfig


class HomeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "home"

    def ready(self):
        # Switch OpenTelemetry on and add wagtail-llm-log's listener, so that
        # any LLM call a library reports during a request becomes a log.
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider

        from wagtail_llm_log.recording import Listener

        # Use the provider that is already there, if something set one up.
        provider = trace.get_tracer_provider()
        if not isinstance(provider, TracerProvider):
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
        provider.add_span_processor(Listener())
