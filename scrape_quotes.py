"""Playwrightでquotes.toscrape.com/js（JS描画ページ）から名言・著者名を収集する。"""

import logging
import random
import sys
import time
from datetime import date
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

BASE_URL = "https://quotes.toscrape.com/js"
ROBOTS_URL = "https://quotes.toscrape.com/robots.txt"
USER_AGENT = "python-automation-quotes-scraper/1.0"
NAV_TIMEOUT_MS = 15000
DELAY_RANGE = (1, 3)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def load_robots_parser() -> RobotFileParser:
    """robots.txtを読み込む。取得できない場合はアクセス許可として扱う。"""
    parser = RobotFileParser()
    parser.set_url(ROBOTS_URL)
    try:
        parser.read()
    except OSError as exc:
        logger.warning("robots.txtの取得に失敗したため、アクセス制限なしとして続行します: %s", exc)
    return parser


def parse_quotes(page) -> list[dict]:
    quotes = []
    for block in page.locator(".quote").all():
        text = block.locator(".text").inner_text().strip()
        author = block.locator(".author").inner_text().strip()
        quotes.append({"text": text, "author": author})
    return quotes


def scrape_all_quotes(page, robots: RobotFileParser) -> tuple[list[dict], bytes]:
    all_quotes: list[dict] = []
    screenshot_bytes: bytes | None = None
    next_url = BASE_URL
    page_num = 1

    while next_url:
        if not robots.can_fetch(USER_AGENT, next_url):
            logger.error("robots.txtにより %s へのアクセスが禁止されています。処理を終了します。", next_url)
            sys.exit(1)

        logger.info("ページ %d を取得中: %s", page_num, next_url)
        try:
            page.goto(next_url, timeout=NAV_TIMEOUT_MS, wait_until="networkidle")
            page.wait_for_selector(".quote", timeout=NAV_TIMEOUT_MS)
        except (PlaywrightTimeoutError, PlaywrightError) as exc:
            logger.error("%s への接続に失敗しました: %s", next_url, exc)
            sys.exit(1)

        if page_num == 1:
            screenshot_bytes = page.screenshot(full_page=True)

        quotes = parse_quotes(page)
        all_quotes.extend(quotes)
        logger.info("ページ %d: %d 件取得（累計 %d 件）", page_num, len(quotes), len(all_quotes))

        next_link = page.locator("li.next > a")
        next_url = urljoin(next_url, next_link.get_attribute("href")) if next_link.count() > 0 else None
        page_num += 1

        if next_url:
            wait = random.uniform(*DELAY_RANGE)
            time.sleep(wait)

    return all_quotes, screenshot_bytes


def save_as_markdown(quotes: list[dict]) -> str:
    filename = f"quotes_{date.today().strftime('%Y%m%d')}.md"
    lines = [
        "# quotes.toscrape.com/js 名言一覧",
        "",
        f"取得日: {date.today().isoformat()}",
        f"取得件数: {len(quotes)}件",
        "",
        "| 名言 | 著者 |",
        "| --- | --- |",
    ]
    for quote in quotes:
        text = quote["text"].replace("|", "\\|")
        author = quote["author"].replace("|", "\\|")
        lines.append(f"| {text} | {author} |")

    with open(filename, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return filename


def main() -> None:
    robots = load_robots_parser()

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=False)
        except PlaywrightError as exc:
            logger.error("ブラウザの起動に失敗しました: %s", exc)
            sys.exit(1)

        try:
            context = browser.new_context(user_agent=USER_AGENT)
            page = context.new_page()
            quotes, screenshot_bytes = scrape_all_quotes(page, robots)
        finally:
            browser.close()

    md_filename = save_as_markdown(quotes)

    png_filename = f"quotes_{date.today().strftime('%Y%m%d')}.png"
    with open(png_filename, "wb") as f:
        f.write(screenshot_bytes)

    logger.info(
        "完了しました。%d 件を %s に、スクリーンショットを %s に保存しました。",
        len(quotes), md_filename, png_filename,
    )


if __name__ == "__main__":
    main()
