"""provider-reconcile CLI — reconcile a directory against fresh feeds."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .__version__ import __version__
from .io_sources import load
from .model import ProviderRecord
from .pipeline import run
from .report import to_json, to_markdown


def _trust(pairs: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for p in pairs or []:
        if "=" in p:
            k, v = p.split("=", 1)
            try:
                out[k.strip()] = float(v)
            except ValueError:
                pass
    return out


def _emit(report, as_json: bool, out: str) -> int:
    text = to_json(report) if as_json else to_markdown(report)
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(text)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    records: list[ProviderRecord] = []
    for spec in args.sources:
        # "source_name:path" or just "path"
        if ":" in spec and not spec[1:3] == ":\\":
            name, _, path = spec.partition(":")
        else:
            name, path = "", spec
        records.extend(load(path, source=name))
    report = run(records, trust=_trust(args.trust), master=args.master or None,
                 threshold=args.threshold)
    return _emit(report, args.json, args.out)


def build_demo_records() -> list[ProviderRecord]:
    """Current directory ('directory') vs two fresh feeds; messy on purpose."""
    return [
        # --- current directory (master) ---
        ProviderRecord(npi="1234567890", first="Jane", last="Smith", specialty="Cardiology",
                       practice="Sunrise Cardiology", phone="(305) 555-0100",
                       address="100 Ocean Drive", city="Miami", state="FL", zip="33139",
                       source="directory", last_seen="2025-01-01"),
        ProviderRecord(npi="2223334445", first="John", last="Doe", specialty="Family Practice",
                       practice="Bayside Family Care", phone="(786) 555-0200",
                       address="50 Bay Street, Suite 3", city="Miami", state="FL", zip="33131",
                       source="directory", last_seen="2025-01-01"),
        # --- fresh feed: NPI registry ---
        ProviderRecord(npi="1234567890", first="Jane", last="Smith", specialty="Cardiovascular Disease",
                       practice="Sunrise Heart Center", phone="(305) 555-0199",
                       address="100 Ocean Dr", city="Miami", state="FL", zip="33139",
                       source="npi_registry", last_seen="2026-05-01"),
        ProviderRecord(npi="2223334445", first="John", last="Doe", specialty="Family Medicine",
                       practice="Bayside Family Care", phone="(786) 555-0200",
                       address="50 Bay Street, Suite 7", city="Miami", state="FL", zip="33131",
                       source="npi_registry", last_seen="2026-05-01"),
        # --- fresh feed: insurer roster (note: a duplicate spelling of Jane) ---
        ProviderRecord(npi="1234567890", first="Jane A.", last="Smith", specialty="Cardiology",
                       practice="Sunrise Heart Center", phone="(305) 555-0199",
                       address="100 Ocean Dr", city="Miami", state="FL", zip="33139",
                       source="insurer_roster", last_seen="2026-04-15"),
    ]


def cmd_demo(args: argparse.Namespace) -> int:
    records = build_demo_records()
    report = run(records, trust={"npi_registry": 1.3, "insurer_roster": 1.0, "directory": 1.0},
                 master="directory")
    return _emit(report, args.json, args.out)


def cmd_version(_: argparse.Namespace) -> int:
    print(f"provider-reconcile {__version__}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="provider-reconcile",
                                description="Reconcile a provider directory against fresh feeds and propose updates")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command")

    pr = sub.add_parser("run", help="Reconcile sources (CSV/JSON), e.g. directory:dir.csv npi:feed.csv")
    pr.add_argument("sources", nargs="+", help="Each is 'sourcename:path' (or just a path)")
    pr.add_argument("--master", default="", help="Source name treated as the current directory")
    pr.add_argument("--trust", nargs="*", default=[], help="Per-source weights, e.g. npi=1.3 insurer=1.0")
    pr.add_argument("--threshold", type=float, default=0.82, help="Fuzzy match threshold")
    pr.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    pr.add_argument("--out", default="", help="Write the report to this path")
    pr.set_defaults(func=cmd_run)

    pd = sub.add_parser("demo", help="Run a built-in messy 3-source example (no files needed)")
    pd.add_argument("--json", action="store_true")
    pd.add_argument("--out", default="")
    pd.set_defaults(func=cmd_demo)

    sub.add_parser("version", help="Print version").set_defaults(func=cmd_version)
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if not getattr(args, "command", None):
        parser.print_help()
        sys.exit(0)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
