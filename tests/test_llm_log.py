import contextvars
import threading

from datetime import timedelta
from io import StringIO
from unittest import mock

import swapper

from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import resolve, reverse
from django.utils import timezone
from opentelemetry.sdk.trace import TracerProvider
from wagtail.test.utils import WagtailTestUtils

from wagtail_llm_log.models import LLMLog, LLMLogSettings
from wagtail_llm_log.recording import Listener, LLMLogMiddleware


# A tracer of the tests' own, so they depend on no provider's library and on
# nothing the site switched on.
provider = TracerProvider()
provider.add_span_processor(Listener())
tracer = provider.get_tracer("tests")

CALL = {
    "gen_ai.provider.name": "acme",
    "gen_ai.request.model": "acme-large",
    "gen_ai.usage.input_tokens": 1204,
    "gen_ai.usage.output_tokens": 86,
}


def llm_call(**attributes):
    """What a provider's library does when it calls an LLM: reports a span."""
    with tracer.start_as_current_span("chat", attributes={**CALL, **attributes}):
        pass


def make_page(title, slug):
    """A page of the test site's own page type, under the root."""
    Page = swapper.load_model("wagtailcore", "Page")
    page_type = apps.get_model(settings.LLM_LOG_TEST_PAGE_MODEL)
    return Page.objects.get(depth=1).add_child(
        instance=page_type(title=title, slug=slug)
    )


def make_log(**fields):
    now = timezone.now()
    defaults = {
        "called_at": now,
        "answered_at": now,
        "seconds": 2.0,
        "provider": "acme",
        "model": "acme-large",
        "tokens_in": 100,
        "tokens_out": 10,
        "feature": "some_app:suggest",
    }
    return LLMLog.objects.create(**{**defaults, **fields})


class RecordingTests(WagtailTestUtils, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = cls.create_user("editor")
        cls.page = make_page("A page", "a-page")

    def request(self, view, referer=None, user=None):
        """Runs `view` as the site would: inside the middleware, with a signed-in person."""
        path = reverse("wagtailadmin_home")
        headers = {"Referer": referer} if referer else {}
        request = RequestFactory().get(path, headers=headers)
        request.user = user or self.user
        request.resolver_match = resolve(path)

        def get_response(request):
            view()
            return HttpResponse("the answer")

        return LLMLogMiddleware(get_response)(request)

    def test_a_call_is_saved_with_who_where_and_what(self):
        edit_url = reverse("wagtailadmin_pages:edit", args=[self.page.pk])
        self.request(llm_call, referer=f"https://testserver{edit_url}?token=secret")

        log = LLMLog.objects.get()
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.user_name, self.user.get_username())
        self.assertEqual((log.provider, log.model), ("acme", "acme-large"))
        self.assertEqual((log.tokens_in, log.tokens_out), (1204, 86))
        self.assertEqual(log.feature, "wagtailadmin_home")
        self.assertEqual(log.url, edit_url)  # the path only
        self.assertEqual(log.page_id, self.page.pk)
        self.assertEqual(log.outcome, "Answered")
        self.assertLessEqual(log.called_at, log.answered_at)
        self.assertAlmostEqual(
            log.seconds, (log.answered_at - log.called_at).total_seconds(), places=3
        )

    def test_a_failed_call_is_saved_with_its_kind_of_failure(self):
        self.request(lambda: llm_call(**{"error.type": "timeout"}))
        self.assertEqual(LLMLog.objects.get().outcome, "Failed: timeout")

    def test_each_call_in_a_request_is_saved(self):
        self.request(lambda: (llm_call(), llm_call()))
        self.assertEqual(LLMLog.objects.count(), 2)

    def test_a_call_made_on_another_thread_for_the_request_is_saved(self):
        def view():
            thread = threading.Thread(
                target=contextvars.copy_context().run, args=(llm_call,)
            )
            thread.start()
            thread.join()

        self.request(view)
        self.assertEqual(LLMLog.objects.count(), 1)

    def test_an_address_that_is_not_a_pages_edit_screen_has_no_page(self):
        self.request(llm_call, referer="https://testserver/admin/snippets/")
        log = LLMLog.objects.get()
        self.assertEqual(log.url, "/admin/snippets/")
        self.assertIsNone(log.page)

    def test_without_a_calling_address_the_requests_own_is_kept(self):
        self.request(llm_call)
        self.assertEqual(LLMLog.objects.get().url, reverse("wagtailadmin_home"))

    def test_a_request_with_no_llm_call_saves_nothing(self):
        def view():
            with tracer.start_as_current_span("something else"):
                pass

        self.request(view)
        self.assertFalse(LLMLog.objects.exists())

    def test_a_call_outside_a_request_is_not_saved(self):
        llm_call()
        self.assertFalse(LLMLog.objects.exists())

    def test_the_person_gets_their_answer_when_saving_fails(self):
        with mock.patch(
            "wagtail_llm_log.recording.save", side_effect=RuntimeError("no database")
        ):
            with self.assertLogs("wagtail_llm_log.recording", level="ERROR"):
                response = self.request(llm_call)
        self.assertEqual(response.content, b"the answer")

    def test_the_log_outlives_the_account_and_the_page(self):
        user = self.create_user("leaver")
        page = make_page("Gone", "gone")
        edit_url = reverse("wagtailadmin_pages:edit", args=[page.pk])
        self.request(llm_call, referer=edit_url, user=user)
        name = user.get_username()
        user.delete()
        page.delete()

        log = LLMLog.objects.get()
        self.assertIsNone(log.user)
        self.assertEqual(log.user_name, name)
        self.assertEqual(log.url, edit_url)


class ReportTests(WagtailTestUtils, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.viewer = cls.create_user("viewer")
        cls.viewer.user_permissions.add(
            Permission.objects.get(codename="access_admin"),
            Permission.objects.get(codename="view_llmlog"),
        )
        cls.editor = cls.create_user("editor")
        cls.editor.user_permissions.add(Permission.objects.get(codename="access_admin"))
        cls.page = make_page("Page Y", "page-y")
        cls.other_page = make_page("Page Z", "page-z")
        make_log(
            page=cls.page,
            user=cls.viewer,
            user_name="viewer",
            feature="app:a",
            tokens_in=100,
            tokens_out=10,
        )
        make_log(
            page=cls.page,
            user=cls.editor,
            user_name="editor",
            feature="app:b",
            tokens_in=200,
            tokens_out=20,
        )
        make_log(
            page=cls.other_page,
            user=cls.editor,
            user_name="editor",
            feature="app:b",
            error="timeout",
        )
        cls.url = reverse("wagtail_llm_log:report")

    def test_the_permission_is_the_only_one_and_reads_as_planned(self):
        permissions = Permission.objects.filter(
            content_type__app_label="wagtail_llm_log", content_type__model="llmlog"
        )
        self.assertEqual([p.name for p in permissions], ["Can view LLM logs"])

    def test_without_the_permission_there_is_no_report_and_no_menu_item(self):
        self.client.force_login(self.editor)
        self.assertRedirects(self.client.get(self.url), reverse("wagtailadmin_home"))
        self.assertNotContains(self.client.get(reverse("wagtailadmin_home")), self.url)

    def test_with_the_permission_the_report_lists_the_calls_and_their_totals(self):
        self.client.force_login(self.viewer)
        self.assertContains(self.client.get(reverse("wagtailadmin_home")), self.url)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["object_list"]), 3)
        self.assertEqual(
            response.context["totals"],
            {"calls": 3, "seconds": 6.0, "tokens_in": 400, "tokens_out": 40},
        )
        self.assertContains(response, "Failed: timeout")

    def test_filtering_by_a_page_a_feature_or_a_user_gives_its_cost(self):
        self.client.force_login(self.viewer)
        for query, calls, tokens_in in [
            ({"page": self.page.pk}, 2, 300),
            ({"feature": "app:b"}, 2, 300),
            ({"user": self.editor.pk}, 2, 300),
            ({"page": self.page.pk, "feature": "app:b"}, 1, 200),
            ({"outcome": "failed"}, 1, 100),
        ]:
            with self.subTest(query=query):
                totals = self.client.get(
                    reverse("wagtail_llm_log:report_results"), query
                ).context["totals"]
                self.assertEqual(
                    (totals["calls"], totals["tokens_in"]), (calls, tokens_in)
                )

    def test_sorting_by_tokens(self):
        self.client.force_login(self.viewer)
        response = self.client.get(self.url, {"ordering": "-tokens_in"})
        self.assertEqual(response.context["object_list"][0].tokens_in, 200)

    def test_the_export_has_every_column(self):
        self.client.force_login(self.viewer)
        response = self.client.get(self.url, {"export": "csv", "feature": "app:a"})
        header, row = response.getvalue().decode().strip().splitlines()
        self.assertEqual(
            header,
            "Called,Answered,User,Provider,Model,Tokens in,Tokens out,Seconds,Outcome,URL,Page,Feature",
        )
        self.assertIn("viewer,acme,acme-large,100,10,2.0,Answered,,Page Y,app:a", row)


class UsageRefreshTests(WagtailTestUtils, TestCase):
    """A usage tab fetches its figures again each time it is opened."""

    @classmethod
    def setUpTestData(cls):
        cls.viewer = cls.create_user("viewer")
        cls.viewer.user_permissions.add(
            Permission.objects.get(codename="access_admin"),
            Permission.objects.get(codename="view_llmlog"),
        )
        cls.editor = cls.create_user("editor")
        cls.editor.user_permissions.add(Permission.objects.get(codename="access_admin"))
        cls.page = make_page("Page Y", "page-y")
        make_log(page=cls.page, user=cls.viewer, tokens_in=1234)
        make_log(user=cls.editor, tokens_in=5678)
        cls.url = reverse("wagtail_llm_log:usage")

    def test_a_pages_figures_include_a_call_made_since_the_screen_loaded(self):
        self.client.force_login(self.viewer)
        self.assertContains(self.client.get(self.url, {"page": self.page.pk}), "1,234")
        make_log(page=self.page, tokens_in=1000)
        response = self.client.get(self.url, {"page": self.page.pk})
        self.assertContains(response, "2,234")
        self.assertContains(response, f"page={self.page.pk}")

    def test_a_pages_figures_are_for_people_who_may_view_llm_logs(self):
        self.client.force_login(self.editor)
        # Wagtail's admin answers "permission denied" by sending the person to its home screen.
        response = self.client.get(self.url, {"page": self.page.pk})
        self.assertRedirects(response, reverse("wagtailadmin_home"))

    def test_without_a_page_the_figures_are_the_persons_own(self):
        self.client.force_login(self.editor)
        response = self.client.get(self.url)
        self.assertContains(response, "5,678")
        self.assertNotContains(response, "1,234")
        self.assertNotContains(response, "See each call")

    def test_the_tab_knows_where_to_fetch_its_figures(self):
        self.client.force_login(self.editor)
        response = self.client.get(reverse("wagtailadmin_account"))
        self.assertContains(response, f'data-w-swap-src-value="{self.url}"')


class AccountPanelTests(WagtailTestUtils, TestCase):
    def test_a_person_sees_their_own_usage_and_nobody_elses(self):
        user = self.create_user("editor")
        user.user_permissions.add(Permission.objects.get(codename="access_admin"))
        make_log(user=user, tokens_in=1234)
        make_log(user=self.create_user("other"), tokens_in=5678)
        self.client.force_login(user)

        response = self.client.get(reverse("wagtailadmin_account"))
        self.assertContains(response, "LLM usage")
        # Their usage has a tab of its own, beside Profile and Notifications.
        self.assertContains(response, 'id="tab-llm_usage"')
        self.assertContains(response, "1,234")
        self.assertNotContains(response, "5,678")
        # The list of calls is for people who may view LLM logs.
        self.assertNotContains(response, "See each call")


class CleanupTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command("expire_llm_logs", *args, stdout=out)
        return out.getvalue().strip()

    def test_logs_older_than_the_retention_period_are_deleted(self):
        settings = LLMLogSettings.load()
        self.assertEqual(settings.retention_days, 365)
        settings.retention_days = 30
        settings.save()
        make_log(called_at=timezone.now() - timedelta(days=31))
        kept = make_log(called_at=timezone.now() - timedelta(days=29))

        self.assertEqual(self.run_command("--dry-run"), "would delete: llm_logs=1")
        self.assertEqual(LLMLog.objects.count(), 2)
        self.assertEqual(self.run_command(), "deleted: llm_logs=1")
        self.assertEqual(list(LLMLog.objects.all()), [kept])

    def test_a_period_of_zero_keeps_logs_forever(self):
        settings = LLMLogSettings.load()
        settings.retention_days = 0
        settings.full_clean()
        settings.save()
        old = make_log(called_at=timezone.now() - timedelta(days=5000))

        for args in ((), ("--dry-run",)):
            self.assertEqual(
                self.run_command(*args),
                "nothing deleted: logs are kept forever (the retention period is 0)",
            )
        self.assertEqual(list(LLMLog.objects.all()), [old])
