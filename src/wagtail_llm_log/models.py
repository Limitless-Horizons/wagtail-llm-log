import swapper

from django.conf import settings
from django.db import models
from django.db.models import Count, Sum
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting


# Wagtail 8 lets a site replace the base Page model; swapper names whichever
# one is in use. (Wagtail calls its setting WAGTAIL_PAGE_MODEL.)
swapper.set_app_prefix("wagtailcore", "wagtail")
PAGE_MODEL = swapper.get_model_name("wagtailcore", "Page")


class LLMLogQuerySet(models.QuerySet):
    def totals(self):
        """The cost of these calls: how many, how long, tokens in and out."""
        totals = self.aggregate(
            calls=Count("pk"),
            seconds=Sum("seconds"),
            tokens_in=Sum("tokens_in"),
            tokens_out=Sum("tokens_out"),
        )
        return {name: value or 0 for name, value in totals.items()}


class LLMLog(models.Model):
    """One call to an LLM. Rows are written by the middleware and never edited."""

    called_at = models.DateTimeField(_("called"), db_index=True)
    answered_at = models.DateTimeField(_("answered"))
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    # Kept as text too, so the name outlives the account.
    user_name = models.CharField(_("user"), max_length=255, blank=True)
    provider = models.CharField(max_length=255, blank=True)
    model = models.CharField(max_length=255)
    tokens_in = models.PositiveIntegerField(null=True)
    tokens_out = models.PositiveIntegerField(null=True)
    seconds = models.FloatField()
    error = models.CharField(max_length=255, blank=True)
    url = models.CharField(_("URL"), max_length=2000, blank=True)
    page = models.ForeignKey(
        PAGE_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    feature = models.CharField(max_length=255, blank=True, db_index=True)

    objects = LLMLogQuerySet.as_manager()

    class Meta:
        verbose_name = _("LLM log")
        verbose_name_plural = _("LLM logs")
        ordering = ["-called_at"]
        # Nobody adds, changes or deletes a log by hand.
        default_permissions = ()
        # Stored in the database when the app is installed, so not marked for translation.
        permissions = [("view_llmlog", "Can view LLM logs")]

    def __str__(self):
        return f"{self.model} at {self.called_at:%Y-%m-%d %H:%M:%S}"

    @property
    def outcome(self):
        # One phrase, so a translation can place the error where its language wants it.
        return (
            gettext("Failed: %(error)s") % {"error": self.error}
            if self.error
            else gettext("Answered")
        )


@register_setting(icon="history")
class LLMLogSettings(BaseGenericSetting):
    retention_days = models.PositiveIntegerField(
        _("keep LLM logs for"),
        default=365,
        help_text=_(
            "Days an LLM log is kept; 0 keeps logs forever. Older logs are deleted when the "
            "expire_llm_logs command runs, so schedule it to run daily."
        ),
    )

    panels = [FieldPanel("retention_days")]

    class Meta:
        verbose_name = _("LLM logging")
