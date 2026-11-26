import json
import sys
import time
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


def collect_comments(subreddit, cutoff, max_pages, headed=False):
    comments = []
    after = None
    seen_cursors = set()
    stop_reason = "page_limit"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not headed)
        try:
            page = browser.new_page()
            for page_number in range(max_pages):
                if page_number:
                    time.sleep(2)
                params = {"limit": 100, "raw_json": 1}
                if after:
                    params["after"] = after
                url = f"https://www.reddit.com/r/{subreddit}/comments.json?{urlencode(params)}"
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                if response is None or response.status != 200:
                    status = response.status if response else "no response"
                    raise RuntimeError(
                        f"Reddit returned {status}. Access may be blocked or rate-limited. "
                        "Stop and try later; this project does not bypass access controls. "
                        "Use --demo to test offline."
                    )
                try:
                    listing = json.loads(page.locator("body").inner_text())
                    children = listing["data"]["children"]
                    next_after = listing["data"].get("after")
                    if not isinstance(children, list):
                        raise TypeError("Expected a comment listing")
                except (ValueError, KeyError, TypeError) as error:
                    raise RuntimeError(
                        "Reddit did not return a public JSON listing (possibly a login "
                        "or access-check page). Use --demo or an authorized JSON export."
                    ) from error
                reached_cutoff = False
                for child in children:
                    if child.get("kind") != "t1":
                        continue
                    comment = child["data"]
                    if float(comment["created_utc"]) < cutoff.timestamp():
                        reached_cutoff = True
                    comments.append(comment)
                print(f"Fetched page {page_number + 1}: {len(children)} comments.", file=sys.stderr)
                if reached_cutoff:
                    stop_reason = "cutoff_reached"
                    break
                if not children or not next_after:
                    stop_reason = "listing_exhausted"
                    break
                if next_after in seen_cursors:
                    stop_reason = "repeated_cursor"
                    break
                seen_cursors.add(next_after)
                after = next_after
        finally:
            browser.close()
    return comments, stop_reason
