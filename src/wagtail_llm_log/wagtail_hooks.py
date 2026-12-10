from django.contrib.auth.models import Permission
from django.urls import include, path, reverse
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from .account import LLMUsageSettingsPanel
from .panels import VIEW_PERMISSION
from .views import LLMLogReportView, usage


@hooks.register("register_permissions")
def register_permissions():
    return Permission.objects.filter(
        content_type__app_label="wagtail_llm_log", codename="view_llmlog"
    )


@hooks.register("register_admin_urls")
def register_admin_urls():
    urls = [
        path("", LLMLogReportView.as_view(), name="report"),
        path(
            "results/",
            LLMLogReportView.as_view(results_only=True),
            name="report_results",
        ),
        path("usage/", usage, name="usage"),
    ]
    return [
        path(
            "reports/llm-calls/",
            include((urls, "wagtail_llm_log"), namespace="wagtail_llm_log"),
        )
    ]


class LLMLogReportMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.has_perm(VIEW_PERMISSION)


@hooks.register("register_reports_menu_item")
def register_report_menu_item():
    return LLMLogReportMenuItem(
        _("LLM calls"),
        reverse("wagtail_llm_log:report"),
        icon_name="history",
        order=900,
    )


@hooks.register("register_account_settings_panel")
def register_account_panel(request, user, profile):
    return LLMUsageSettingsPanel(request, user, profile)
