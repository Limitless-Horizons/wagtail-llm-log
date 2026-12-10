from django import forms
from django.utils.translation import gettext_lazy as _
from wagtail.admin.views.account import BaseSettingsPanel, SettingsTab

from .panels import user_usage


# After Wagtail's own Profile (100) and Notifications (200) tabs.
llm_usage_tab = SettingsTab("llm_usage", _("LLM usage"), order=300)


class LLMUsageSettingsPanel(BaseSettingsPanel):
    """A person's own LLM usage, on their account screen."""

    name = "llm_usage"
    title = _("LLM usage")
    tab = llm_usage_tab
    order = 600
    template_name = "wagtail_llm_log/usage_panel.html"

    def get_form(self):
        # The account screen asks every panel for a form; this one has nothing to fill in.
        return forms.Form(prefix=self.name)

    def get_context_data(self):
        return user_usage(self.user)
