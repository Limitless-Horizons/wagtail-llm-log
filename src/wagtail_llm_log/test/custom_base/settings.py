"""The test settings, with the base page model replaced."""

import dj_database_url

from wagtail_llm_log.test.settings import *  # noqa: F403
from wagtail_llm_log.test.settings import INSTALLED_APPS as _INSTALLED_APPS


# The page types of the usual test site subclass Wagtail's own Page, which
# this site does not have.
INSTALLED_APPS = [
    "wagtail_llm_log.test.custom_base.basepage",
    "wagtail_llm_log.test.custom_base.articles",
    *(app for app in _INSTALLED_APPS if app != "wagtail_llm_log.test"),
]

WAGTAIL_PAGE_MODEL = "basepage.BasePage"

LLM_LOG_TEST_PAGE_MODEL = "custom_base_articles.ArticlePage"

DATABASES = {
    "default": dj_database_url.config(
        default="sqlite:///test_wagtail_llm_log_custom_base.db"
    ),
}
