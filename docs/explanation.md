# Explanation

The purpose is to add Wagtail-idiomatic access to LLM usage. This involves a report of all LLM calls plus per-page and per-user views of LLM usage.

Assuming a Wagtail implementation with AI features that ultimately emit OpenTelemetry messages:
- Input: a finished OpenTelemetry span that carries the standard gen_ai.request.model field. The app reads the model, provider, token counts and error from the standard field names.
- Added by the app: who was signed in, which admin feature made the request, and which page was being edited, all taken from the Django request.
- Output: A Wagtail report, usage on the page and account screens, and a cleanup command.

## Example
A Wagtail website using the wagtail-ai package with an OpenAI account will, when this app is installed, have a filterable report of LLM usage plus per-page and per-user tracking.

## Where the record comes from

The app doesn't wrap or patch the code that calls the LLM. It listens to OpenTelemetry. Any LLM library that ultimately emits via OpenTelemetry will be captured. It is also service provider neutral.

## How a call becomes a log

The app has two parts.

- **The listener** is told about each finished call and holds on to it. It saves nothing.
- **The middleware** runs around every request. When the request ends, it saves what the listener is holding for that request, one log per call, adding who was signed in, the admin screen the request came from, and the name of the URL that handled it.

Saving waits for the end of the request because Django refuses database work where the listener runs.

## What "feature" means

The feature is the name of the URL the request was sent to. Each LLM-enabled feature has its own, so the name tells features apart with no work by the feature. The app attaches no meaning to the names and keeps no list of them. How finely features are told apart is up to each feature's author.

## What isn't logged

- **The text sent to the LLM and its answer.** The app reads neither.
- **Calls made outside a request,** such as from a scheduled job. There is no request to hold them for.
- **Calls whose library reports nothing** to OpenTelemetry.
- **Which field's button was pressed.** The log identifies the screen and the feature.

## Page models

A log points at the page that was being edited, whatever its page type. That includes page types built on a site's own base class.

Wagtail 8.0 lets a newly created site replace the base `Page` model with its own (the `WAGTAIL_PAGE_MODEL` setting, which Wagtail calls experimental). The app names the page model the way [Wagtail's guide for reusable apps](https://docs.wagtail.org/en/latest/extending/reusable_app_base_page.html) asks, and its tests run against such a site on Wagtail 8.0 and 8.1 as well as against an ordinary one.

## Known limits

- **The "LLM usage" tab fetches its figures each time a tab on the screen is opened,** not only when its own tab is.
- **The permission's name, "Can view LLM logs", is not translated.** Django stores permission names in the database in the language they were created in.

## One dependency to know about

OpenTelemetry marks its names for LLM calls as still in development. If they change, the app has to follow.
