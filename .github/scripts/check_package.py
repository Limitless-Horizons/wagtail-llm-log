"""Checks an installed wagtail-llm-log package has everything it needs."""

import sys

from importlib.metadata import version
from importlib.resources import files


package = files("wagtail_llm_log")
if "/site-packages/" not in str(package):
    sys.exit(f"Not the installed package: {package}")

missing = [
    path
    for path in (
        "templates/wagtail_llm_log/report_results.html",
        "templates/wagtail_llm_log/totals.html",
        "templates/wagtail_llm_log/usage.html",
        "templates/wagtail_llm_log/usage_panel.html",
        "management/commands/expire_llm_logs.py",
        "migrations/0001_initial.py",
    )
    if not package.joinpath(path).is_file()
]
if missing:
    sys.exit(f"Missing from the package: {', '.join(missing)}")

# Django reads compiled message catalogs only, so each .po needs its .mo.
catalogs = [
    language.joinpath("LC_MESSAGES/django.po")
    for language in package.joinpath("locale").iterdir()
]
if not catalogs:
    sys.exit("No message catalogs in the package")
uncompiled = [str(po) for po in catalogs if not po.with_name("django.mo").is_file()]
if uncompiled:
    sys.exit(f"Not compiled: {', '.join(uncompiled)}")

print(f"wagtail-llm-log {version('wagtail-llm-log')}: package complete")
