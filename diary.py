"""Versatile diary management with configurable mood colors.

This module provides a :class:`Diary` class that supports day, week, month,
and year entries.  Each entry stores the mood name and the color that should be
used to visualise that mood.  The palette is configurable at runtime and saved
alongside the diary entries in JSON so that command line usage feels
lightweight but still persistent between runs.

Example usage from the command line::

    python diary.py add --period daily --date 2024-07-06 \
        --title "Morning pages" --content "Sketched ideas" --mood energised

    python diary.py palette energised "#FFAA00"

    python diary.py list --period weekly

The module can also be imported and used programmatically.
"""

from __future__ import annotations

import argparse
import calendar
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional


class Period(Enum):
    """Supported diary frequencies."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"

    @classmethod
    def from_string(cls, value: str) -> "Period":
        try:
            return cls(value.lower())
        except ValueError as exc:  # pragma: no cover - defensive clause
            valid = ", ".join(p.value for p in cls)
            raise argparse.ArgumentTypeError(f"Unknown period '{value}'. Choose from: {valid}") from exc


@dataclass
class DiaryEntry:
    """A single diary entry for a specific period."""

    period: Period
    start: date
    end: date
    title: str
    content: str
    mood: str
    color: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "period": self.period.value,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "title": self.title,
            "content": self.content,
            "mood": self.mood,
            "color": self.color,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "DiaryEntry":
        return cls(
            period=Period.from_string(data["period"]),
            start=datetime.strptime(data["start"], "%Y-%m-%d").date(),
            end=datetime.strptime(data["end"], "%Y-%m-%d").date(),
            title=data["title"],
            content=data["content"],
            mood=data["mood"],
            color=data["color"],
        )


def _period_range(period: Period, anchor: date) -> tuple[date, date]:
    """Return the start and end date for a period anchored around ``anchor``."""

    if period is Period.DAILY:
        return anchor, anchor
    if period is Period.WEEKLY:
        start = anchor - timedelta(days=anchor.weekday())
        end = start + timedelta(days=6)
        return start, end
    if period is Period.MONTHLY:
        start = anchor.replace(day=1)
        _, last = calendar.monthrange(anchor.year, anchor.month)
        end = start.replace(day=last)
        return start, end
    if period is Period.YEARLY:
        start = anchor.replace(month=1, day=1)
        end = anchor.replace(month=12, day=31)
        return start, end
    raise ValueError(f"Unsupported period: {period}")  # pragma: no cover - defensive clause


@dataclass
class Diary:
    """In-memory representation of the diary with persistence helpers."""

    entries: List[DiaryEntry] = field(default_factory=list)
    palette: Dict[str, str] = field(default_factory=lambda: {"default": "#6b7280"})
    storage_path: Optional[Path] = None

    def set_mood_color(self, mood: str, color: str) -> None:
        """Register or update the colour used for a mood label."""

        mood = mood.strip() or "default"
        self.palette[mood] = color
        self._persist()

    def add_entry(
        self,
        *,
        period: Period,
        anchor_date: date,
        title: str,
        content: str,
        mood: str = "default",
    ) -> DiaryEntry:
        start, end = _period_range(period, anchor_date)
        color = self.palette.get(mood, self.palette.get("default", "#6b7280"))
        entry = DiaryEntry(period=period, start=start, end=end, title=title, content=content, mood=mood, color=color)
        self.entries.append(entry)
        self._persist()
        return entry

    def list_entries(self, period: Optional[Period] = None) -> Iterator[DiaryEntry]:
        for entry in sorted(self.entries, key=lambda e: (e.start, e.period.value)):
            if period is None or entry.period is period:
                yield entry

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------
    @classmethod
    def load(cls, path: Path) -> "Diary":
        path = Path(path)
        if not path.exists():
            return cls(storage_path=path)

        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        entries = [DiaryEntry.from_dict(item) for item in payload.get("entries", [])]
        palette = payload.get("palette", {"default": "#6b7280"})
        return cls(entries=entries, palette=palette, storage_path=path)

    def _persist(self) -> None:
        if self.storage_path is None:
            return

        payload = {
            "entries": [entry.to_dict() for entry in self.entries],
            "palette": self.palette,
        }
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with self.storage_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Date must be in YYYY-MM-DD format") from exc


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Versatile diary helper")
    parser.add_argument(
        "--storage",
        default=".diary.json",
        type=Path,
        help="Path to the JSON file used for persistence (default: .diary.json)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new diary entry")
    add_parser.add_argument("--period", required=True, choices=[p.value for p in Period], help="Entry frequency")
    add_parser.add_argument("--date", required=True, type=_parse_date, help="Anchor date in YYYY-MM-DD format")
    add_parser.add_argument("--title", required=True, help="Title for the entry")
    add_parser.add_argument("--content", required=True, help="Body of the entry")
    add_parser.add_argument("--mood", default="default", help="Mood label for the entry")

    list_parser = subparsers.add_parser("list", help="List existing entries")
    list_parser.add_argument(
        "--period",
        choices=[p.value for p in Period],
        help="Filter entries by period",
    )

    palette_parser = subparsers.add_parser("palette", help="Configure mood colours")
    palette_parser.add_argument("mood", help="Mood label to configure")
    palette_parser.add_argument("color", help="Colour value, e.g. #ff00aa or 'teal'")

    subparsers.add_parser("ideas", help="Show creative prompts for diary usage")

    return parser


def _handle_add(diary: Diary, args: argparse.Namespace) -> None:
    entry = diary.add_entry(
        period=Period.from_string(args.period),
        anchor_date=args.date,
        title=args.title,
        content=args.content,
        mood=args.mood,
    )
    print(
        f"Added {entry.period.value} entry '{entry.title}' spanning {entry.start} to {entry.end} "
        f"with mood '{entry.mood}' ({entry.color})."
    )


def _handle_list(diary: Diary, args: argparse.Namespace) -> None:
    period = Period.from_string(args.period) if args.period else None
    entries = list(diary.list_entries(period))
    if not entries:
        print("No entries recorded yet.")
        return

    for entry in entries:
        print(
            f"[{entry.period.value}] {entry.start} – {entry.end} | {entry.title}\n"
            f"Mood: {entry.mood} ({entry.color})\n{entry.content}\n"
        )


def _handle_palette(diary: Diary, args: argparse.Namespace) -> None:
    diary.set_mood_color(args.mood, args.color)
    print(f"Mood '{args.mood}' updated to use colour {args.color}.")


IDEAS: List[str] = [
    "Pair weekly entries with a theme song to set the tone for the week.",
    "Use monthly entries to review progress towards long-term goals and adjust the mood colours accordingly.",
    "Reserve yearly entries for storytelling – write the headline for your year and the colour that best represents it.",
]


def _handle_ideas(_: Diary, __: argparse.Namespace) -> None:
    print("Creative prompts for using your diary:")
    for idea in IDEAS:
        print(f"- {idea}")


def main(argv: Optional[Iterable[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    diary = Diary.load(args.storage)

    handlers = {
        "add": _handle_add,
        "list": _handle_list,
        "palette": _handle_palette,
        "ideas": _handle_ideas,
    }

    handlers[args.command](diary, args)


if __name__ == "__main__":
    main()
