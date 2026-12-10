"""How a call becomes a log.

The listener is told about each finished LLM call by OpenTelemetry and holds
it for the request in progress. The middleware saves what was held when the
request ends, because Django refuses database work where the listener runs.
"""

import logging

from contextvars import ContextVar
from datetime import UTC, datetime
from urllib.parse import urlsplit

import swapper

from django.urls import Resolver404, resolve
from opentelemetry.sdk.trace import SpanProcessor

from .models import LLMLog


logger = logging.getLogger(__name__)

# OpenTelemetry's names for what an LLM call reports.
MODEL = "gen_ai.request.model"
PROVIDER = "gen_ai.provider.name"
PROVIDER_FORMER = "gen_ai.system"
TOKENS_IN = "gen_ai.usage.input_tokens"
TOKENS_OUT = "gen_ai.usage.output_tokens"
ERROR = "error.type"

PAGE_EDIT = "wagtailadmin_pages:edit"

# The calls of the request in progress; None outside a request.
_held = ContextVar("wagtail_llm_log_held", default=None)


class Listener(SpanProcessor):
    """Holds each finished LLM call for the request it was made in."""

    def __init__(self):
        self._requests = {}

    def on_start(self, span, parent_context=None):
        held = _held.get()
        if held is not None:
            self._requests[span.context.span_id] = held

    def on_end(self, span):
        held = self._requests.pop(span.context.span_id, None)
        if held is not None and MODEL in (span.attributes or {}):
            held.append(span)


class LLMLogMiddleware:
    """Saves an LLM log for each call made during a request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        held = []
        token = _held.set(held)
        try:
            return self.get_response(request)
        finally:
            _held.reset(token)
            if held:
                try:
                    save(held, request)
                except Exception:
                    # The person still gets their answer.
                    logger.exception("Could not save %d LLM log(s)", len(held))


def save(spans, request):
    user = getattr(request, "user", None)
    if user is not None and not user.is_authenticated:
        user = None
    match = request.resolver_match
    url = urlsplit(request.headers.get("Referer", "")).path or request.path
    common = {
        "user": user,
        "user_name": user.get_username() if user else "",
        "feature": match.view_name if match else "",
        "url": url[:2000],
        "page_id": _page_id(url),
    }
    LLMLog.objects.bulk_create(LLMLog(**common, **_from_span(span)) for span in spans)


def _from_span(span):
    attributes = span.attributes
    return {
        "called_at": _time(span.start_time),
        "answered_at": _time(span.end_time),
        "seconds": (span.end_time - span.start_time) / 1e9,
        "provider": str(
            attributes.get(PROVIDER) or attributes.get(PROVIDER_FORMER) or ""
        ),
        "model": str(attributes[MODEL]),
        "tokens_in": attributes.get(TOKENS_IN),
        "tokens_out": attributes.get(TOKENS_OUT),
        "error": str(attributes.get(ERROR) or ""),
    }


def _time(nanoseconds):
    return datetime.fromtimestamp(nanoseconds / 1e9, tz=UTC)


def _page_id(path):
    """The page being edited, when the address is a page's edit screen."""
    try:
        match = resolve(path)
    except Resolver404:
        return None
    if match.view_name != PAGE_EDIT:
        return None
    Page = swapper.load_model("wagtailcore", "Page")
    return (
        Page.objects.filter(pk=match.kwargs.get("page_id"))
        .values_list("pk", flat=True)
        .first()
    )
