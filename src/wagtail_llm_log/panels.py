from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import ObjectList, Panel

from .models import LLMLog


VIEW_PERMISSION = "wagtail_llm_log.view_llmlog"


def report_url(**filters):
    query = "&".join(f"{name}={value}" for name, value in filters.items())
    return f"{reverse('wagtail_llm_log:report')}?{query}"


def page_usage(page_id):
    """What a page's usage tab shows. A page not yet saved has no calls."""
    logs = LLMLog.objects.filter(page_id=page_id) if page_id else LLMLog.objects.none()
    usage_url = reverse("wagtail_llm_log:usage")
    return {
        "totals": logs.totals(),
        "report_url": report_url(page=page_id) if page_id else "",
        "refresh_url": f"{usage_url}?page={page_id}" if page_id else usage_url,
    }


def user_usage(user):
    """What a person's own usage tab shows. The list of calls is for people who may view LLM logs."""
    return {
        "totals": LLMLog.objects.filter(user=user).totals(),
        "report_url": report_url(user=user.pk)
        if user.has_perm(VIEW_PERMISSION)
        else "",
        "refresh_url": reverse("wagtail_llm_log:usage"),
    }


class LLMUsagePanel(Panel):
    """The cost of the LLM calls made from a page's edit screen."""

    class BoundPanel(Panel.BoundPanel):
        template_name = "wagtail_llm_log/usage_panel.html"

        def get_context_data(self, parent_context=None):
            context = super().get_context_data(parent_context)
            context.update(page_usage(self.instance.pk))
            return context


def llm_usage_tab():
    """A tab for a page type's edit screen, shown to people who may view LLM logs."""
    return ObjectList(
        [LLMUsagePanel()], heading=_("LLM usage"), permission=VIEW_PERMISSION
    )
