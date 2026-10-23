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
