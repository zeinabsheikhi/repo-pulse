"""
تست‌های مرحله ۲ — repo-pulse
────────────────────────────────────────────
این فایل به برنامه اصلی دست نمی‌زند؛ فقط رفتارش را آزمایش می‌کند.

اجرا:
    python -m pytest            # همه تست‌ها
    python -m pytest -v         # با نام هر تست
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import track


# ── تست‌های summarize (پاک‌سازی) ─────────────

def test_summarize_keeps_only_needed_fields():
    """فقط فیلدهای موردنیاز باید ماندگار شوند."""
    repos = [{"name": "repo-a", "stargazers_count": 3, "forks_count": 1,
              "language": "Python", "private": False,
              "updated_at": "2026-12-27T10:00:00Z",
              "description": "باید حذف شود"}]
    row = track.summarize(repos)[0]
    assert "description" not in row
    assert row["name"] == "repo-a"


def test_summarize_sorts_by_stars_desc():
    """ریپوی پرارزش‌تر (بیشترین ستاره) باید اول باشد."""
    repos = [
        {"name": "کم", "stargazers_count": 1, "forks_count": 0},
        {"name": "زیاد", "stargazers_count": 10, "forks_count": 0},
        {"name": "متوسط", "stargazers_count": 5, "forks_count": 0},
    ]
    names = [r["name"] for r in track.summarize(repos)]
    assert names == ["زیاد", "متوسط", "کم"]


def test_summarize_handles_missing_values():
    """ریپوی ناقص نباید کرش کند (دفاع در برابر داده خراب)."""
    row = track.summarize([{}])[0]
    assert row["name"] == "-"
    assert row["stars"] == 0
    assert row["forks"] == 0
    assert row["language"] == "-"


def test_summarize_private_flag():
    """پرچم خصوصی/عمومی باید به فارسی تبدیل شود."""
    rows = track.summarize([
        {"name": "a", "private": True},
        {"name": "b", "private": False},
    ])
    assert rows[0]["private"] == "بله"
    assert rows[1]["private"] == "خیر"


# ── تست‌های save_csv (ذخیره) ────────────────

def test_save_csv_creates_file(tmp_path):
    """فایل CSV باید ساخته شود و سربرگ درست داشته باشد."""
    track.DATA_DIR = tmp_path          # به‌جای data/ از پوشه موقت تست استفاده می‌کنیم
    path = track.save_csv([{"name": "x", "stars": 0, "forks": 0,
                             "language": "-", "private": "خیر",
                             "updated": "2026-12-27"}], "2026-12-27")
    assert path.exists()
    with path.open(encoding="utf-8-sig") as f:
        header = next(csv.reader(f))
    assert header == ["name", "stars", "forks", "language", "private", "updated"]


def test_save_csv_row_count(tmp_path):
    """تعداد ردیف‌های ذخیره‌شده باید برابر تعداد ریپوها باشد."""
    track.DATA_DIR = tmp_path
    rows = track.summarize([{"name": f"r{i}", "stargazers_count": i} for i in range(4)])
    path = track.save_csv(rows, "2026-12-27")
    with path.open(encoding="utf-8-sig") as f:
        saved = list(csv.DictReader(f))
    assert len(saved) == 4
