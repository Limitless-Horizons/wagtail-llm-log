"""The page type the tests edit: one built on a site's own base class."""

from wagtail.models import Page


class SitePage(Page):
    """
    A site's own page model, the way a Wagtail 7 site has one and most
    Wagtail 8 sites do: a base class that subclasses Wagtail's `Page`.
    """

    class Meta:
        abstract = True


class ArticlePage(SitePage):
    pass
