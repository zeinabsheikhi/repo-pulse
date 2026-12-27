"""
repo-pulse | ریپو-پالس
────────────────────────────────────────────
رصد آمار ریپوهای گیت‌هاب و ذخیره تاریخچه روزانه.

نحوه کار:
    ۱. extract    →  دریافت لیست ریپوها از GitHub API
    ۲. transform  →  تمیزکاری و محاسبه آمار
    ۳. load       →  ذخیره در فایل CSV
    ۴. گزارش     →  چاپ جدول در ترمینال

اجرا:
    python track.py
"""

import csv
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

# کنسول ویندوز پیش‌فرض cp1252 است و نمی‌تواند فارسی/ایموجی چاپ کند
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ── تنظیمات ──────────────────────────────────
USERNAME = "zeinabsheikhi"          # نام کاربری گیت‌هاب
DATA_DIR = Path("data")             # پوشه ذخیره‌سازی
# ─────────────────────────────────────────────

GITHUB_API = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated"


# ── مرحله ۱: جمع‌آوری (extract) ──────────────
def fetch_repos() -> list[dict]:
    """لیست ریپوهای عمومی رو از GitHub API می‌گیره."""
    request = urllib.request.Request(
        GITHUB_API,
        headers={
            "User-Agent": "repo-pulse",          # گیت‌هاب بدون این هدر رو رد می‌کنه
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"GitHub پاسخ {response.status} داد")
        return json.load(response)


# ── مرحله ۲: پاک‌سازی (transform) ────────────
def summarize(repos: list[dict]) -> list[dict]:
    """از هر ریپو فقط فیلدهای موردنیاز رو استخراج و مرتب می‌کنه."""
    rows = [
        {
            "name": repo.get("name") or "-",
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "language": repo.get("language") or "-",
            "private": "بله" if repo.get("private") else "خیر",
            "updated": (repo.get("updated_at") or "")[:10],   # فقط تاریخ
        }
        for repo in repos
    ]
    # بیشترین ستاره اول
    rows.sort(key=lambda r: r["stars"], reverse=True)
    return rows


# ── مرحله ۳: ذخیره (load) ────────────────────
def save_csv(rows: list[dict], today: str) -> Path:
    """آمار امروز رو به فایل CSV اضافه می‌کنه (تاریخچه انباشته می‌شه)."""
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"pulse_{today}.csv"
    fields = ["name", "stars", "forks", "language", "private", "updated"]
    with path.open("w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig = باز شدن درست در Excel
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


# ── مرحله ۴: گزارش ───────────────────────────
def print_report(rows: list[dict], path: Path, today: str) -> None:
    """جدول خلاصه رو در ترمینال چاپ می‌کنه."""
    total_stars = sum(r["stars"] for r in rows)
    total_forks = sum(r["forks"] for r in rows)

    print(f"\n📊 آمار گیت‌هاب — {today}")
    print("─" * 56)
    print(f"{'ریپو':<26}{'ستاره':>6}{'فورک':>6}  زبان")
    print("─" * 56)
    for r in rows:
        print(f"{r['name']:<26}{r['stars']:>6}{r['forks']:>6}  {r['language']}")
    print("─" * 56)
    print(f"{'جمع کل':<20}{total_stars:>6}{total_forks:>6}   ({len(rows)} ریپو)")
    print(f"📁 ذخیره شد: {path}\n")


# ── اجرای اصلی ───────────────────────────────
def main() -> None:
    today = date.today().isoformat()          # مثل 2026-12-27
    print("⏳ در حال دریافت آمار از گیت‌هاب...")

    repos = fetch_repos()                     # ۱. جمع‌آوری
    rows = summarize(repos)                   # ۲. پاک‌سازی
    path = save_csv(rows, today)              # ۳. ذخیره
    print_report(rows, path, today)           # ۴. گزارش


if __name__ == "__main__":
    main()
