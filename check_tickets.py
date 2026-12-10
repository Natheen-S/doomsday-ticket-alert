import os
import re
import sys
import requests
from playwright.sync_api import sync_playwright

MOVIE_URL = "https://in.bookmyshow.com/movies/tiruppur/avengers-doomsday/ET00439706"
TARGET_DATE = "20261217"  # Thursday, Dec 17, 2026
THEATRE_NAME = "sri sakthi cinemas"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def send_alert(booking_url: str):
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=(
            "English MS INFVSN 2D at Sri Sakthi Cinemas (Thu 17 Dec) is OPEN! "
            "Tap to book your seats."
        ).encode("utf-8"),
        headers={
            "Title": "Avengers: Doomsday Tickets OPEN!",
            "Priority": "urgent",
            "Tags": "rotating_light,tickets",
            "Click": booking_url,
        },
        timeout=15,
    )


def main():
    send_alert(MOVIE_URL)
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
            # 1. Open Avengers: Doomsday (Tiruppur)
            page.goto(MOVIE_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(4000)

            body = page.inner_text("body").lower()
            if "access denied" in body or "cloudflare" in body:
                print("BLOCKED: BookMyShow blocked GitHub's cloud IP.")
                sys.exit(0)

            # 2. Click "Book tickets"
            book_btn = page.get_by_role("button", name=re.compile(r"book tickets", re.I)).first
            if book_btn.count() == 0:
                print("Book tickets button not available yet.")
                sys.exit(0)
            book_btn.click()
            page.wait_for_timeout(2000)

            # 3. Click "MS INFVSN 2D"
            fmt_btn = page.get_by_text(re.compile(r"MS\s*INFVSN\s*2D", re.I)).first
            if fmt_btn.count() == 0:
                print("MS INFVSN 2D format not listed yet.")
                sys.exit(0)
            fmt_btn.click()
            page.wait_for_timeout(4000)

            # 4. Jump straight to Thursday, Dec 17, 2026 (20261217)
            current_url = page.url
            if re.search(r"/\d{8}(?:$|\?)", current_url):
                target_url = re.sub(r"/\d{8}(?=$|\?)", f"/{TARGET_DATE}", current_url)
            else:
                target_url = f"{current_url.rstrip('/')}/{TARGET_DATE}"

            if target_url != current_url:
                page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(4000)

            # Make sure BookMyShow didn't redirect to another date (like Fri 18 Dec)
            if TARGET_DATE not in page.url:
                print(f"Thu 17 Dec not open yet (redirected to {page.url}).")
                sys.exit(0)

            showtimes_text = page.inner_text("body").lower()
            if THEATRE_NAME in showtimes_text:
                print("OPEN! Sri Sakthi Cinemas found for Thu 17 Dec (English MS INFVSN 2D).")
                send_alert(page.url)
            else:
                print("Thu 17 Dec is open, but Sri Sakthi Cinemas is not listed yet.")

        except Exception as e:
            print(f"Check error: {e}")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
