"""Browser helpers built on Playwright sync API."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

from playwright.sync_api import Browser, Page, sync_playwright


@dataclass
class PageSnapshot:
    url: str
    title: str
    text: str
    links: list[dict[str, str]] = field(default_factory=list)
    inputs: list[dict[str, str]] = field(default_factory=list)


def _visible_text(page: Page, limit: int = 4000) -> str:
    body = page.locator("body").inner_text(timeout=5000)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return body[:limit]


def snapshot(page: Page) -> PageSnapshot:
    links = page.eval_on_selector_all(
        "a[href]",
        "els => els.slice(0, 40).map(a => ({text: (a.innerText||'').trim().slice(0,80), href: a.href}))",
    )
    inputs = page.eval_on_selector_all(
        "input, textarea, select",
        """els => els.slice(0, 20).map(el => ({
            tag: el.tagName.toLowerCase(),
            type: el.type || '',
            name: el.name || '',
            id: el.id || '',
            placeholder: el.placeholder || ''
        }))""",
    )
    return PageSnapshot(
        url=page.url,
        title=page.title(),
        text=_visible_text(page),
        links=links,
        inputs=inputs,
    )


class BrowserSession:
    def __init__(self, headless: bool = True):
        self.headless = headless
        self._pw = None
        self.browser: Browser | None = None
        self.page: Page | None = None

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(headless=self.headless)
        self.page = self.browser.new_page()
        self.page.set_default_timeout(15000)
        return self

    def __exit__(self, *args: Any) -> None:
        if self.browser:
            self.browser.close()
        if self._pw:
            self._pw.stop()

    def goto(self, url: str) -> PageSnapshot:
        assert self.page
        self.page.goto(url, wait_until="domcontentloaded")
        return snapshot(self.page)

    def click_link_matching(self, pattern: str) -> PageSnapshot:
        assert self.page
        regex = re.compile(pattern, re.I)
        for link in self.page.locator("a[href]").all()[:50]:
            text = (link.inner_text() or "").strip()
            href = link.get_attribute("href") or ""
            if regex.search(text) or regex.search(href):
                link.click()
                self.page.wait_for_load_state("domcontentloaded")
                return snapshot(self.page)
        raise ValueError(f"no link matched /{pattern}/")

    def fill_form(self, fields: dict[str, str], submit: str | None = None) -> PageSnapshot:
        assert self.page
        for key, value in fields.items():
            loc = self.page.locator(
                f"input[name='{key}'], input[id='{key}'], textarea[name='{key}'], textarea[id='{key}']"
            )
            if loc.count() == 0:
                loc = self.page.get_by_placeholder(key)
            loc.first.fill(value)
        if submit:
            self.page.get_by_role("button", name=re.compile(submit, re.I)).click()
            self.page.wait_for_load_state("domcontentloaded")
        return snapshot(self.page)

    def extract_links(self, base_url: str) -> list[str]:
        assert self.page
        hrefs = self.page.eval_on_selector_all("a[href]", "els => els.map(a => a.href)")
        out: list[str] = []
        for h in hrefs:
            full = urljoin(base_url, h)
            if full.startswith("http"):
                out.append(full)
        return sorted(set(out))
