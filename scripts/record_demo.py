"""Record a demo video of the web page.

Start the server first (uvicorn app.api:app), then:

    python scripts/record_demo.py                       # Playwright's Chromium
    python scripts/record_demo.py --channel msedge      # or an installed browser

Needs: pip install -r requirements-dev.txt, then `playwright install chromium ffmpeg`
(or only `playwright install ffmpeg` with --channel). Writes docs/demo.webm.
"""

import argparse
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SIZE = {"width": 1280, "height": 800}

STEPS = [
    ("1. A question the documents answer: the answer cites the page.",
     "How often must the Shariah committee meet?"),
    ("2. Partly covered: it answers what it can and says what is missing.",
     "What qualifications must a Shariah committee member have, and what is their salary?"),
    ("3. Not covered: it refuses instead of guessing.",
     "What is the minimum capital requirement for a conventional bank in Malaysia?"),
]


def caption(page: Page, text: str) -> None:
    """A banner at the top of the video. Only added during recording."""
    page.evaluate(
        """text => {
            let el = document.getElementById("demo-caption");
            if (!el) {
                el = document.createElement("div");
                el.id = "demo-caption";
                el.style.cssText = "position:fixed;top:0;left:0;right:0;padding:12px 20px;" +
                    "background:#1d1d1b;color:#fff;font:600 17px system-ui,sans-serif;" +
                    "text-align:center;z-index:10";
                document.body.append(el);
                document.body.style.paddingTop = "48px";
            }
            el.textContent = text;
        }""",
        text,
    )


def ask(page: Page, question: str) -> None:
    box = page.locator("#question")
    box.fill("")
    box.press_sequentially(question, delay=35)
    page.wait_for_timeout(500)
    page.click("#submit")
    page.wait_for_selector("#result .card", timeout=120_000)
    page.wait_for_timeout(5500)  # time to read the answer


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--channel", help="installed browser to use, e.g. msedge or chrome")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "demo.webm")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        context = browser.new_context(
            viewport=SIZE, record_video_dir=str(args.out.parent), record_video_size=SIZE,
            color_scheme="light",
        )
        page = context.new_page()
        page.goto(args.url)
        caption(page, "Islamic Banking Policy Assistant: answers from BNM policy documents")
        page.wait_for_timeout(2500)

        for text, question in STEPS:
            caption(page, text)
            ask(page, question)
            if page.locator("#result .card.error").count():
                raise SystemExit("The page showed an error: " + page.inner_text("#result"))

        video = page.video
        context.close()  # the video is written when the context closes
        video.save_as(args.out)  # before browser.close(), which ends the connection
        video.delete()
        browser.close()
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
