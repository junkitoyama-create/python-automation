"""books.toscrape.com から書籍タイトル・価格・在庫状況を収集し、Markdownで保存する。"""

import logging
import random
import sys
import time
from datetime import date
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import truststore

truststore.inject_into_ssl()  # 社内プロキシ(Zscaler等)のルート証明書もOS証明書ストア経由で信頼する

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
ROBOTS_URL = urljoin(BASE_URL, "robots.txt")
USER_AGENT = "python-automation-book-scraper/1.0"
REQUEST_TIMEOUT = 10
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


def fetch(session: requests.Session, url: str, robots: RobotFileParser) -> BeautifulSoup:
    if not robots.can_fetch(USER_AGENT, url):
        logger.error("robots.txtにより %s へのアクセスが禁止されています。処理を終了します。", url)
        sys.exit(1)

    try:
        response = session.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.exceptions.RequestException as exc:
        logger.error("%s への接続に失敗しました: %s", url, exc)
        sys.exit(1)

    response.encoding = response.apparent_encoding
    return BeautifulSoup(response.text, "html.parser")


def parse_books(soup: BeautifulSoup) -> list[dict]:
    books = []
    for article in soup.select("article.product_pod"):
        title = article.h3.a["title"].strip()
        price = article.select_one("p.price_color").get_text(strip=True)
        stock = article.select_one("p.instock.availability").get_text(strip=True)
        books.append({"title": title, "price": price, "stock": stock})
    return books


def scrape_all_books() -> list[dict]:
    robots = load_robots_parser()
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    all_books: list[dict] = []
    next_url = BASE_URL
    page_num = 1

    while next_url:
        logger.info("ページ %d を取得中: %s", page_num, next_url)
        soup = fetch(session, next_url, robots)
        books = parse_books(soup)
        all_books.extend(books)
        logger.info("ページ %d: %d 件取得（累計 %d 件）", page_num, len(books), len(all_books))

        next_link = soup.select_one("li.next > a")
        next_url = urljoin(next_url, next_link["href"]) if next_link else None
        page_num += 1

        if next_url:
            wait = random.uniform(*DELAY_RANGE)
            time.sleep(wait)

    return all_books


def save_as_markdown(books: list[dict]) -> str:
    filename = f"books_{date.today().strftime('%Y%m%d')}.md"
    lines = [
        "# books.toscrape.com 書籍一覧",
        "",
        f"取得日: {date.today().isoformat()}",
        f"取得件数: {len(books)}件",
        "",
        "| タイトル | 価格 | 在庫状況 |",
        "| --- | --- | --- |",
    ]
    for book in books:
        title = book["title"].replace("|", "\\|")
        lines.append(f"| {title} | {book['price']} | {book['stock']} |")

    with open(filename, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return filename


def main() -> None:
    books = scrape_all_books()
    filename = save_as_markdown(books)
    logger.info("完了しました。%d 件を %s に保存しました。", len(books), filename)


if __name__ == "__main__":
    main()
