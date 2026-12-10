from django.apps import AppConfig


class BasePageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    label = "basepage"
    name = "wagtail_llm_log.test.custom_base.basepage"
