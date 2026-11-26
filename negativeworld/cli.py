import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError

from . import __doc__ as package_doc
from .analysis import analyze_comments
from .collector import collect_comments
from .demo import demo_comments
from .report import save_results


def parse_args():
    parser = argparse.ArgumentParser(description=package_doc)
    parser.add_argument("--subreddit", default="reddevils")
    parser.add_argument("--player", default="Dalot")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--max-pages", type=int, default=10, help="100 comments/page; coverage is not guaranteed")
    parser.add_argument("--threshold", type=float, default=-0.05, help="Negative VADER compound cutoff (-1 to below 0)")
    parser.add_argument("--headed", action="store_true", help="Show Chromium while collecting")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="Use synthetic examples, not live Reddit data")
    source.add_argument("--input", type=Path, help="Analyze a JSON array of previously collected comments")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_]{2,21}", args.subreddit):
        parser.error("--subreddit must be a community name, such as reddevils, not a URL")
    args.player = args.player.strip()
    if not args.player or args.days < 1 or args.max_pages < 1 or not -1 <= args.threshold < 0:
        parser.error("Provide a player, positive days/max-pages, and a threshold from -1 to below 0")
    return args


def main():
    args = parse_args()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=args.days)
    source = "demo" if args.demo else "file" if args.input else "reddit"
    output = args.output or Path("output") / source
    try:
        if args.demo:
            comments, stop_reason = demo_comments(now), "synthetic_data"
        elif args.input:
            comments = json.loads(args.input.read_text(encoding="utf-8-sig"))
            stop_reason = "input_file"
        else:
            comments, stop_reason = collect_comments(args.subreddit, cutoff, args.max_pages, args.headed)
        if not isinstance(comments, list):
            raise ValueError("Input must be a JSON array of comment objects")
        rows = analyze_comments(comments, args.player, cutoff, now, args.threshold)
        report = save_results(output, rows, {
            "source": source, "subreddit": args.subreddit, "player": args.player,
            "window_start_utc": cutoff.isoformat(), "window_end_utc": now.isoformat(),
            "threshold": args.threshold, "comments_fetched": len(comments),
            "stop_reason": stop_reason, "coverage": "Sample only; complete seven-day coverage is not guaranteed.",
        })
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, PlaywrightError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Source: {source} | r/{args.subreddit} | {args.player} | last {args.days} days (UTC)")
    print(f"Mentions analyzed: {report['mentions_analyzed']}")
    print(f"Negative: {report['negative_count']} ({report['negative_percentage']}% of analyzed mentions)")
    print(f"Collection stopped: {stop_reason}. Coverage is not guaranteed.")
    print(f"Reports: {output.resolve()}")
    if not rows:
        print("No matching comments in the collected sample; this does not prove there were no mentions.")
    return 0
