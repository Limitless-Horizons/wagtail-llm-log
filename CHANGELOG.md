# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-10

### Added

- A log of each LLM call made during a request to a Wagtail site, taken from the OpenTelemetry signal the calling library emits: who made it, when, the provider and model, tokens in and out, how long it took, whether it failed, and the admin screen, page and feature it came from. No prompt or answer text is stored.
- **Reports → LLM calls**, with totals, filters, sorting and CSV/XLSX export, for people with the "Can view LLM logs" permission.
- An "LLM usage" tab for a page's edit screen, and one on each person's account screen.
- **Settings → LLM logging**, which sets how many days logs are kept, and the `expire_llm_logs` command, which deletes older ones.
- The package can be translated. `src/wagtail_llm_log/locale/` holds the message catalog, with `en` as the source. No translations are included yet.

[Unreleased]: https://github.com/Limitless-Horizons/wagtail-llm-log/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Limitless-Horizons/wagtail-llm-log/releases/tag/v0.1.0
