# SPDX-FileCopyrightText: 2026 Ujan Ganguli and contributors
# SPDX-License-Identifier: MIT
"""Capture README screenshots from the live Streamlit app.

Run through the Screenshots workflow, or locally with Playwright installed:
    python scripts/capture_screenshots.py
"""

import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

APP_URL = os.environ.get("APP_URL", "https://quantv2.streamlit.app/")
OUT = Path("assets/screenshots")


def app_frame(page):
    page.wait_for_selector("iframe", timeout=120000)
    page.wait_for_timeout(3000)
    for selector in ("iframe[title='streamlitApp']", "iframe"):
        frame = page.frame_locator(selector).first
        heading = frame.get_by_text("Quantitative Strategy Engine v2").first
        try:
            heading.wait_for(state="visible", timeout=60000)
            return frame
        except Exception:
            continue
    raise RuntimeError("Streamlit app frame did not become ready")


def settle(page, ms=2500):
    page.wait_for_timeout(ms)


def shot(page, name):
    settle(page, 1500)
    path = OUT / name
    page.screenshot(path=str(path))
    size = path.stat().st_size
    print(f"captured {path} ({size} bytes)", flush=True)
    if size < 20000:
        raise RuntimeError(f"Screenshot {name} looks blank at {size} bytes")


def scroll_main(page, delta):
    page.mouse.move(1100, 500)
    page.mouse.wheel(0, delta)
    settle(page, 900)


def scroll_top(page):
    scroll_main(page, -20000)


def click_text(frame, text, exact=True):
    frame.get_by_text(text, exact=exact).first.click(timeout=60000)


def wait_text(frame, text, timeout=120000):
    try:
        target = frame.get_by_text(text, exact=False).first
        target.wait_for(state="visible", timeout=timeout)
    except Exception:
        print(f"continuing without seeing {text}", flush=True)


def run_strategy(page, frame, done_text):
    button = frame.get_by_role("button", name=re.compile("Run Strategy")).first
    button.click(timeout=60000)
    done = frame.get_by_text(done_text, exact=False).first
    done.wait_for(state="visible", timeout=300000)
    settle(page, 4000)


def open_tab(page, frame, index, filename):
    scroll_top(page)
    scroll_main(page, 1050)
    tabs = frame.get_by_role("tab")
    print(f"tabs: {tabs.all_inner_texts()}", flush=True)
    tabs.nth(index).click(timeout=60000, force=True)
    settle(page, 3000)
    shot(page, filename)


def capture(browser):
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.goto(APP_URL, wait_until="domcontentloaded", timeout=120000)
    wake = page.get_by_role("button", name=re.compile("get this app back up"))
    if wake.count():
        wake.first.click()
    frame = app_frame(page)
    frame.get_by_text("Single Stock", exact=True).first.wait_for(timeout=60000)
    settle(page, 3000)
    shot(page, "01-overview-controls.png")

    run_strategy(page, frame, "Price & Signals")
    scroll_top(page)
    shot(page, "02-backtest-summary.png")

    scroll_main(page, 1050)
    shot(page, "03-price-signals.png")
    open_tab(page, frame, 1, "04-equity-drawdown.png")
    open_tab(page, frame, 4, "05-factor-diagnostics.png")

    scroll_top(page)
    click_text(frame, "Print-Friendly Summary", exact=False)
    settle(page, 3500)
    shot(page, "06-print-friendly-summary.png")
    click_text(frame, "Print-Friendly Summary", exact=False)
    settle(page, 2500)

    click_text(frame, "Cross-Sectional")
    settle(page, 2500)
    run_strategy(page, frame, "Universe Ranking")
    scroll_top(page)
    scroll_main(page, 850)
    shot(page, "07-cross-sectional-ranking.png")

    scroll_top(page)
    click_text(frame, "Market News")
    wait_text(frame, "ARTICLES", timeout=180000)
    settle(page, 6000)
    scroll_top(page)
    shot(page, "08-market-news.png")

    click_text(frame, "Finance Glossary")
    wait_text(frame, "TERMS SHOWN")
    settle(page, 3000)
    scroll_top(page)
    shot(page, "09-finance-glossary.png")
    page.close()

    mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True)
    mobile.goto(APP_URL, wait_until="domcontentloaded", timeout=120000)
    app_frame(mobile)
    settle(mobile, 4000)
    shot(mobile, "10-mobile-overview.png")
    mobile.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            capture(browser)
        finally:
            browser.close()
    files = sorted(OUT.glob("*.png"))
    print(f"captured {len(files)} screenshots", flush=True)
    return 0 if len(files) >= 8 else 1


if __name__ == "__main__":
    sys.exit(main())
