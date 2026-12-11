#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from nomotoke import parse_nomotoke, parse_nomotoke_body
from top import parse_top
from text import parse_text, print_text


TOP_URL = "https://baseball.yahoo.co.jp/npb/"
TEXT_URL_TEMPLATE = "https://baseball.yahoo.co.jp/npb/game/{gameid}/text"
NOMOTOKE_URL = "https://dnomotoke.com/"
NOMOTOKE_DEFAULT_LIMIT = 20
TIMEOUT_SEC = 10


def fetch_html(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": "bbscore/0.1",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urlopen(request, timeout=TIMEOUT_SEC) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset)


def process_top(src: Path | None, full: bool):
    if src is None:
        html = fetch_html(TOP_URL)
    else:
        html = src.read_text(encoding="utf-8")
    games = parse_top(html)

    if full:
        print(json.dumps(games, ensure_ascii=False, indent=2))
    else:
        for obj in games:
            print(
                f"{obj['game_id']} {obj['league']} "
                f"{obj['home_team']} - {obj['away_team']}"
            )


def process_text(src: Path | None, full: bool, long: bool, gameid: str | None):
    if src is None:
        if gameid is None:
            raise ValueError("gameid is required unless --src is specified")
        html = fetch_html(TEXT_URL_TEMPLATE.format(gameid=gameid))
    else:
        html = src.read_text(encoding="utf-8")
    game = parse_text(html)

    if full:
        print(json.dumps(game, ensure_ascii=False, indent=2))
    else:
        print_text(game, long)


def process_nomotoke(src: Path | None, full: bool, number: int | None = None):
    if src is None:
        html = fetch_html(NOMOTOKE_URL)
    else:
        html = src.read_text(encoding="utf-8")
    articles = parse_nomotoke(html)

    if number is not None:
        if not 1 <= number <= len(articles):
            raise SystemExit(
                f"Article number {number} is out of range "
                f"({len(articles)} articles)."
            )

        url = urljoin(NOMOTOKE_URL, articles[number - 1]["url"])
        try:
            body = parse_nomotoke_body(fetch_html(url))
        except OSError as exc:
            raise SystemExit(
                f"Could not fetch article {number}: {exc}"
            ) from exc
        if not body:
            raise SystemExit(
                f"Could not extract the body of article {number}: {url}"
            )
        print(body)
    elif full:
        print(json.dumps(articles, ensure_ascii=False, indent=2))
    else:
        for index, article in enumerate(articles[:NOMOTOKE_DEFAULT_LIMIT], start=1):
            print(f"[{index}] {article['title']} {article['url']}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog=argv[0],
    )

    def add_common_options(subparser: argparse.ArgumentParser) -> None:
        subparser.add_argument(
            "--src",
            type=Path,
            help="Path to HTML file to process. (as instead of web)",
        )
        subparser.add_argument(
            "--full",
            action="store_true",
            help="Enable full output.",
        )

    subparsers = parser.add_subparsers(required=True)

    top_parser = subparsers.add_parser(
        "top",
        help="Process the top page.",
    )
    add_common_options(top_parser)
    top_parser.set_defaults(
        command="top",
        handler=lambda args: process_top(args.src, args.full),
    )

    text_parser = subparsers.add_parser(
        "text",
        help="Process a text page.",
    )
    add_common_options(text_parser)
    text_parser.add_argument(
        "-l",
        "--long",
        action="store_true",
        help="Enable long output.",
    )
    text_parser.add_argument(
        "gameid",
        nargs="?",
        help="Game ID. Required unless --src is specified.",
    )
    text_parser.set_defaults(
        command="text",
        handler=lambda args: process_text(
            args.src,
            args.full,
            args.long,
            args.gameid,
        ),
    )

    nomotoke_parser = subparsers.add_parser(
        "nomotoke",
        help="List Nomotoke articles or display an article body.",
    )
    add_common_options(nomotoke_parser)
    nomotoke_parser.add_argument(
        "number",
        nargs="?",
        type=int,
        help="Article number from the list (starting at 1).",
    )
    nomotoke_parser.set_defaults(
        command="nomotoke",
        handler=lambda args: process_nomotoke(
            args.src, args.full, args.number
        ),
    )

    args = parser.parse_args(argv[1:])
    if args.command == "text" and args.src is None and args.gameid is None:
        text_parser.error("gameid is required unless --src is specified")

    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    args.handler(args)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
