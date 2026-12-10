"""
A second test site, whose base page model replaces Wagtail's own.

Wagtail 8.0 lets a newly created project name its own base page model in the
WAGTAIL_PAGE_MODEL setting. The package's tests run against this site as well,
with `DJANGO_SETTINGS_MODULE=wagtail_llm_log.test.custom_base.settings`.

`basepage` follows Wagtail's guide and its project template:
https://docs.wagtail.org/en/latest/advanced_topics/customization/custom_base_page_models.html
https://github.com/wagtail/wagtail-custom-base-page-template
"""
