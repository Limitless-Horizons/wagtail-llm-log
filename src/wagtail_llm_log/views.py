import django_filters
import swapper

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.admin.filters import DateRangePickerWidget, WagtailFilterSet
from wagtail.admin.ui.tables import Column, NumberColumn
from wagtail.admin.views.reports import ReportView
from wagtail.permission_policies import ModelPermissionPolicy

from .models import LLMLog
from .panels import VIEW_PERMISSION, page_usage, user_usage


def _used(field):
    """The values of a column that appear in the logs, as filter choices."""

    def choices():
        values = (
            LLMLog.objects.exclude(**{field: ""})
            .order_by(field)
            .values_list(field, flat=True)
            .distinct()
        )
        return [(value, value) for value in values]

    return choices


def _users(request):
    User = get_user_model()
    return User.objects.filter(pk__in=LLMLog.objects.values("user")).order_by(
        User.USERNAME_FIELD
    )


def _pages(request):
    Page = swapper.load_model("wagtailcore", "Page")
    return Page.objects.filter(pk__in=LLMLog.objects.values("page")).order_by("title")


class LLMLogFilterSet(WagtailFilterSet):
    called_at = django_filters.DateFromToRangeFilter(
        label=_("Date"), widget=DateRangePickerWidget
    )
    user = django_filters.ModelChoiceFilter(label=_("User"), queryset=_users)
    page = django_filters.ModelChoiceFilter(label=_("Page"), queryset=_pages)
    feature = django_filters.ChoiceFilter(label=_("Feature"), choices=_used("feature"))
    provider = django_filters.ChoiceFilter(
        label=_("Provider"), choices=_used("provider")
    )
    model = django_filters.ChoiceFilter(label=_("Model"), choices=_used("model"))
    outcome = django_filters.ChoiceFilter(
        label=_("Outcome"),
        choices=[("answered", _("Answered")), ("failed", _("Failed"))],
        method="filter_outcome",
    )

    class Meta:
        model = LLMLog
        fields = []

    def filter_outcome(self, queryset, name, value):
        return (
            queryset.filter(error="")
            if value == "answered"
            else queryset.exclude(error="")
        )


def _time(field):
    def value(log):
        return timezone.localtime(getattr(log, field)).strftime("%Y-%m-%d %H:%M:%S")

    return value


class LLMLogReportView(ReportView):
    model = LLMLog
    # Wagtail 8 finds the policy from `model`; Wagtail 7.4 has to be told,
    # and without one it lets everyone in.
    permission_policy = ModelPermissionPolicy(LLMLog)
    permission_required = "view"
    page_title = _("LLM calls")
    header_icon = "history"
    results_template_name = "wagtail_llm_log/report_results.html"
    index_url_name = "wagtail_llm_log:report"
    index_results_url_name = "wagtail_llm_log:report_results"
    filterset_class = LLMLogFilterSet
    default_ordering = "-called_at"
    verbose_name_plural = _("LLM logs")

    columns = [
        Column(
            "called_at",
            label=_("Called"),
            accessor=_time("called_at"),
            sort_key="called_at",
        ),
        Column(
            "answered_at",
            label=_("Answered"),
            accessor=_time("answered_at"),
            sort_key="answered_at",
        ),
        Column("user_name", label=_("User"), sort_key="user_name"),
        Column("provider", label=_("Provider"), sort_key="provider"),
        Column("model", label=_("Model"), sort_key="model"),
        NumberColumn("tokens_in", label=_("Tokens in"), sort_key="tokens_in"),
        NumberColumn("tokens_out", label=_("Tokens out"), sort_key="tokens_out"),
        Column(
            "seconds",
            label=_("Seconds"),
            accessor=lambda log: f"{log.seconds:.1f}",
            sort_key="seconds",
        ),
        Column("outcome", label=_("Outcome"), sort_key="error"),
        Column("url", label=_("URL"), sort_key="url"),
        Column("page", label=_("Page"), accessor="page.title", sort_key="page__title"),
        Column("feature", label=_("Feature"), sort_key="feature"),
    ]

    list_export = [
        "called_at",
        "answered_at",
        "user_name",
        "provider",
        "model",
        "tokens_in",
        "tokens_out",
        "seconds",
        "outcome",
        "url",
        "page.title",
        "feature",
    ]
    export_headings = {
        "called_at": _("Called"),
        "answered_at": _("Answered"),
        "user_name": _("User"),
        "tokens_in": _("Tokens in"),
        "tokens_out": _("Tokens out"),
        "url": _("URL"),
        "page.title": _("Page"),
    }

    def get_base_queryset(self):
        return super().get_base_queryset().select_related("page")

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        # Of every row the filters leave, not only the rows on this screen.
        context["totals"] = self.object_list.totals()
        return context


def usage(request):
    """The figures of a usage tab, as they are now. The tab fetches them each time it is opened.

    With `page`, that page's usage, for people who may view LLM logs; without, the person's own.
    """
    page_id = request.GET.get("page")
    if page_id is None:
        context = user_usage(request.user)
    elif not request.user.has_perm(VIEW_PERMISSION):
        raise PermissionDenied
    elif not page_id.isdigit():
        raise Http404
    else:
        context = page_usage(int(page_id))
    return render(request, "wagtail_llm_log/usage.html", context)
