"""Rich terminal presentation; all mutation remains in operations.py."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn
from rich.table import Table
from rich.text import Text

from . import __version__
from .files import pdf_files
from .operations import apply_rename, apply_split, check_collisions, inspect_pdf, undo_plans
from .reports import RunLog, default_report

COLOURS = {"READY": "cyan", "CORRECT": "green", "RENAMED": "green", "SPLIT": "green",
           "SKIP": "dim", "REVIEW": "yellow", "ERROR": "red", "NOT_APPLIED": "yellow"}


def parser():
    root = argparse.ArgumentParser(prog="efta", description="Read page stamps; safely rename or split EFTA PDFs.")
    root.add_argument("--version", action="version", version=f"efta {__version__}")
    commands = root.add_subparsers(dest="command", required=True)
    for name, description in [("rename", "Correct single-page PDF filenames."),
                              ("split", "Create a complete folder of canonically named pages."),
                              ("undo", "Restore filenames using a rename journal and content hashes.")]:
        command = commands.add_parser(name, help=description, description=description)
        command.add_argument("source", type=Path, help="Rename journal" if name == "undo" else "PDF directory")
        command.add_argument("--apply", action="store_true", help="Apply changes (default: preview only)")
        if name != "undo":
            command.add_argument("--recursive", action="store_true", help="Include subdirectories; never follow links")
        command.add_argument("--report", type=Path, help="New CSV report path (parent directory must exist)")
        command.add_argument("--color", choices=["auto", "always", "never"], default="auto")
        command.add_argument("--no-color", action="store_const", const="never", dest="color")
        command.add_argument("--verbose", action="store_true", help="Show every result in the terminal")
    return root


def show_results(console, plans, verbose, root):
    def display(path):
        if path is None:
            return ""
        try:
            return str(path.relative_to(root))
        except ValueError:
            return str(path)

    table = Table(title="EFTA results", expand=True)
    for name in ["Status", "Source", "Destination", "Pages", "Details"]:
        table.add_column(name, overflow="fold")
    for index, plan in enumerate(plans):
        if not verbose and index >= 30 and plan.status not in {"REVIEW", "ERROR"}:
            continue
        table.add_row(Text(plan.status, style=COLOURS.get(plan.status, "white")),
                      Text(display(plan.source)), Text(display(plan.destination)),
                      str(plan.page_count or ""), Text(plan.reason))
    console.print(table)
    if not verbose and len(plans) > 30:
        console.print("Showing the first 30 files and all review/errors. Full results are in the CSV.", style="dim")
    counts = Counter(plan.status for plan in plans)
    console.print(" | ".join(f"{status}: {count:,}" for status, count in sorted(counts.items())), markup=False)


def main(argv=None):
    args = parser().parse_args(argv)
    console = Console(force_terminal=True if args.color == "always" else
                      False if args.color == "never" else None,
                      color_system="truecolor" if args.color == "always" else "auto",
                      legacy_windows=False if args.color == "always" else None,
                      no_color=True if args.color == "never" else False if args.color == "always" else None)
    plans, log = [], None
    interrupted = False
    try:
        console.print(f"EFTA {args.command} {'APPLY' if args.apply else 'PREVIEW'}", style="bold cyan")
        if args.command == "undo":
            plans = undo_plans(args.source.absolute())
            report_root = args.source.absolute().parent
        else:
            sources = pdf_files(args.source, args.recursive)
            report_root = args.source.absolute()
            console.print(f"Directory: {report_root}", markup=False, soft_wrap=True)
            with Progress(SpinnerColumn(), TextColumn("{task.description}", markup=False), BarColumn(),
                          MofNCompleteColumn(), console=console) as progress:
                task = progress.add_task("Inspecting PDFs", total=len(sources))
                for source in sources:
                    progress.update(task, description=f"Inspecting {source.name}")
                    plans.append(inspect_pdf(source, args.command))
                    progress.advance(task)
            check_collisions(plans)
        log = RunLog(args.report or default_report(report_root))
        log.write("run", command=args.command, apply=args.apply, tool_version=__version__)
        try:
            if args.apply:
                with Progress(SpinnerColumn(), TextColumn("{task.description}", markup=False),
                              BarColumn(), MofNCompleteColumn(), console=console) as progress:
                    ready = [p for p in plans if p.status == "READY"]
                    task = progress.add_task("Applying verified changes", total=len(ready))
                    for plan in ready:
                        progress.update(task, description=f"Applying {plan.source.name}")
                        try:
                            (apply_split if plan.operation == "split" else apply_rename)(plan, log)
                        except Exception as error:
                            # A failed completion log must not conceal a committed operation.
                            if plan.status in {"RENAMED", "SPLIT"}:
                                plan.reason += f" Completion journal failed: {error}"
                                raise
                            plan.status, plan.reason = "ERROR", f"{type(error).__name__}: {error}"
                        progress.advance(task)
        except KeyboardInterrupt:
            interrupted = True
            console.print("Interrupted. Completed operations are recorded; rerun to review remaining files.", style="yellow")
        finally:
            if args.apply:
                for plan in plans:
                    if plan.status == "READY":
                        plan.status, plan.reason = "NOT_APPLIED", "Run stopped before this operation."
            log.report(plans)
        show_results(console, plans, args.verbose, report_root)
        console.print(f"Report: {log.path}", markup=False, soft_wrap=True)
        console.print(f"Journal: {log.journal_path}", markup=False, soft_wrap=True)
        if not args.apply:
            console.print("Preview only. Add --apply to perform READY operations. PDFs were not changed.", style="cyan")
        if not plans:
            console.print("No PDF inputs found.", style="yellow")
        if interrupted:
            return 130
        return 1 if any(p.status in {"REVIEW", "ERROR", "NOT_APPLIED"} for p in plans) else 0
    except KeyboardInterrupt:
        console.print("Interrupted before applying changes.", style="yellow")
        return 130
    except Exception as error:
        console.print(f"Error: {type(error).__name__}: {error}", style="red", markup=False)
        if log:
            console.print(f"Consult report {log.path} and journal {log.journal_path}.", markup=False)
        return 2
    finally:
        if log:
            log.close()


if __name__ == "__main__":
    sys.exit(main())
