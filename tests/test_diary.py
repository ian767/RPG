from datetime import date
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from diary import Diary, Period, _period_range


def test_period_range_daily():
    anchor = date(2024, 7, 6)
    start, end = _period_range(Period.DAILY, anchor)
    assert start == end == anchor


def test_period_range_weekly():
    anchor = date(2024, 7, 6)  # Saturday
    start, end = _period_range(Period.WEEKLY, anchor)
    assert start == date(2024, 7, 1)
    assert end == date(2024, 7, 7)


def test_add_entry_uses_palette(tmp_path):
    storage = tmp_path / "diary.json"
    diary = Diary.load(storage)
    diary.set_mood_color("calm", "#00aaff")
    entry = diary.add_entry(
        period=Period.MONTHLY,
        anchor_date=date(2024, 7, 6),
        title="July reflections",
        content="Planned the summer.",
        mood="calm",
    )
    assert entry.color == "#00aaff"

    loaded = Diary.load(storage)
    loaded_entry = next(loaded.list_entries())
    assert loaded_entry.color == "#00aaff"
    assert loaded.palette["calm"] == "#00aaff"
