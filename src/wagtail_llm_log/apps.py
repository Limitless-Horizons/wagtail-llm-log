from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class WagtailLLMLogConfig(AppConfig):
    name = "wagtail_llm_log"
    verbose_name = _("LLM log")
    default_auto_field = "django.db.models.BigAutoField"
