import os
import sys
import requests
from playwright.sync_api import sync_playwright

TARGET_URL = os.environ["TARGET_URL"]
NTFY_TOPIC = os.environ["NTFY_TOPIC"]
# Comma-separated phrases that appear once booking opens
KEYWORDS = [
    k.strip().lower()
    for k in os.environ.get("KEYWORDS", "book tickets").split(",")
    if k.strip()
]


def send_alert(matched_keyword: str):
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=f"Matched '{matched_keyword}'! Tap to open booking page now.".encode("utf-8"),
        headers={
            "Title": "Avengers: Doomsday Tickets LIVE!",
            "Priority": "urgent",
            "Tags": "rotating_light,tickets",
            "Click": TARGET_URL,
        },
        timeout=15,
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        try:
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(4000)  # Let JS-rendered buttons load
            body_text = page.inner_text("body").lower()
        except Exception as e:
            print(f"Page load error: {e}")
            sys.exit(0)  # Don't fail the workflow on temporary timeouts
        finally:
            browser.close()

    for kw in KEYWORDS:
        if kw in body_text:
            print(f"MATCH FOUND: {kw}")
            send_alert(kw)
            return

    print("Not live yet. Checked keywords:", KEYWORDS)


if __name__ == "__main__":
    main()
