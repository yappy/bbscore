from typing import Any

from bs4 import BeautifulSoup


def parse_nomotoke(html: str) -> list[dict[str, Any]]:
    """Extract article titles and URLs from the Nomotoke top page."""
    soup = BeautifulSoup(html, "html.parser")
    articles: list[dict[str, Any]] = []

    for article in soup.select("#main article.post-list"):
        link = article.select_one('a[rel="bookmark"]')
        title_node = article.select_one(".entry-title")
        if link is None or title_node is None:
            continue

        url = link.get("href")
        title = title_node.get_text(" ", strip=True)
        if not isinstance(url, str) or not url or not title:
            continue

        articles.append({
            "title": title,
            "url": url,
        })

    return articles


def parse_nomotoke_body(html: str) -> str:
    """Extract readable text from the article body."""
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one("#main article .entry-content")
    if body is None:
        return ""

    excluded = ".add, .wp-embedded-content, script, style, iframe, noscript"
    for node in body.select(excluded):
        node.decompose()

    for node in body.select("br, p, div, blockquote, li, tr, h2, h3, h4"):
        node.insert_before("\n")
        node.insert_after("\n")
    for cell in body.select("th, td"):
        cell.insert_after(" ")

    lines = body.get_text().splitlines()
    return "\n".join(line.strip() for line in lines if line.strip())
