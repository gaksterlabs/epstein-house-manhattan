"""Small batch CLI; stdout stays concise even for large URL lists."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys

from . import __version__
from .adapters import ADAPTERS, adapter_for
from .download import organize, run
from .lot_files import rename_lot_images
from .network import Network
from .sources import read_sources


def nonnegative(value):
    number = float(value)
    if not 0 <= number <= 300:
        raise argparse.ArgumentTypeError("Choose a finite number from 0 to 300")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(prog="auction-images", description="Download known auction-lot galleries without an AI service.")
    parser.add_argument("--version", action="version", version=f"auction-images {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("adapters", help="List registered site adapters")
    commands.add_parser("install-browser", help="Install optional Chromium in this tool's Playwright environment")
    organize_command = commands.add_parser("organize", help="Group existing downloads by lot without network access")
    organize_command.add_argument("--output", type=Path, default=Path("auction-downloads"))
    organize_command.add_argument("--rename-lot-images", action="store_true",
                                  help="Rename Millea Bros images recursively and export lot notes and URLs")
    inspect = commands.add_parser("inspect", help="Extract a saved page to JSON without network access")
    inspect.add_argument("url")
    inspect.add_argument("--html", type=Path, required=True)
    download = commands.add_parser("download", help="Fetch a Markdown/text URL list; resume the same output directory")
    download.add_argument("input", type=Path)
    download.add_argument("--output", type=Path, default=Path("auction-downloads"))
    download.add_argument("--site", choices=[a.name for a in ADAPTERS], action="append")
    download.add_argument("--limit", type=int, help="Process at most this many unique URLs")
    download.add_argument("--delay", type=nonnegative, default=1.0, help="Minimum seconds between requests (default: 1)")
    download.add_argument("--timeout", type=nonnegative, default=30.0)
    download.add_argument("--retries", type=int, choices=range(0, 6), default=2)
    download.add_argument("--browser", action="store_true", help="Use optional headless Chromium and its image request session")
    args = parser.parse_args(argv)
    try:
        if args.command == "adapters":
            for adapter in ADAPTERS:
                print(f"{adapter.name}: {', '.join(sorted(adapter.hosts))}")
        elif args.command == "install-browser":
            import importlib.util
            if importlib.util.find_spec("playwright") is None:
                raise ValueError("Install auction-images with the [browser] extra first")
            return subprocess.call([sys.executable, "-m", "playwright", "install", "chromium"])
        elif args.command == "organize":
            if args.rename_lot_images:
                lots, renamed, skipped, report_path = rename_lot_images(
                    args.output, emit=lambda message: print(message, file=sys.stderr))
                print(f"Exported {lots} lots to {report_path}")
                print(f"Renamed {renamed} images across the folder tree. Skipped {skipped} lot folders.")
                return int(bool(skipped))
            manifest = organize(args.output)
            print(f"Organized {sum(bool(item.get('folder')) for item in manifest['items'].values())} lot folders in {args.output.resolve()}")
        elif args.command == "inspect":
            adapter = adapter_for(args.url)
            if not adapter:
                raise ValueError("No adapter for this lot URL")
            print(json.dumps(asdict(adapter.extract(args.url, args.html.read_text(encoding="utf-8-sig"))), indent=2))
        else:
            if args.timeout <= 0 or (args.limit is not None and args.limit <= 0):
                parser.error("--timeout and --limit must be positive")
            sources = read_sources(args.input.read_text(encoding="utf-8-sig"))
            if args.site:
                sources = [s for s in sources if (a := adapter_for(s.url)) and a.name in args.site]
            if args.limit:
                sources = sources[:args.limit]
            if not sources:
                raise ValueError("No matching URLs in input")
            print(f"Processing {len(sources)} unique URLs; output: {args.output.resolve()}", flush=True)
            with Network(args.timeout, args.delay, args.retries, args.browser) as network:
                counts = run(sources, args.output, network, emit=lambda message: print(message, flush=True))
            print(" | ".join(f"{key}: {value}" for key, value in sorted(counts.items())))
            print(f"Report: {(args.output / 'report.csv').resolve()}")
            return 1 if any(key != "complete" for key in counts) else 0
        return 0
    except KeyboardInterrupt:
        print("Interrupted. Re-run with the same output directory to resume.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
