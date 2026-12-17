"""KST time-window utilities for World Steel Tribune.

Production schedule:
- Runs every Saturday at 09:42 KST (Asia/Seoul) via GitHub Actions (off-peak cron to finish before 10:00 KST).
- Collects news published after the previous Saturday at 09:30 KST (~15-min overlap buffer, zero gaps).

Test mode (--test-week):
- Collects news published within the last 7 days from current KST time.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")


@dataclass(frozen=True)
class TimeWindow:
    start_kst: datetime
    end_kst: datetime

    @property
    def start_iso(self) -> str:
        return self.start_kst.isoformat(timespec="seconds")

    @property
    def end_iso(self) -> str:
        return self.end_kst.isoformat(timespec="seconds")

    @property
    def display_range_ko(self) -> str:
        return (
            f"{self.start_kst.strftime('%Y.%m.%d (%a) %H:%M')} KST ~ "
            f"{self.end_kst.strftime('%Y.%m.%d (%a) %H:%M')} KST"
        )


def compute_weekly_window(
    now: datetime | None = None,
    test_week: bool = False,
    days: int = 7,
) -> TimeWindow:
    """Compute the KST publication window.

    Args:
        now: Reference timestamp (defaults to current KST time).
        test_week: If True, use a rolling `days`-day window ending at `now`.
        days: Number of days for test_week mode (default 7).

    Returns:
        TimeWindow with start_kst and end_kst in Asia/Seoul.
    """
    now_kst = (now.astimezone(KST) if now else datetime.now(KST))

    if test_week:
        start_kst = now_kst - timedelta(days=days)
        return TimeWindow(start_kst=start_kst, end_kst=now_kst)

    # Find the previous Saturday at 09:30 KST.
    # Python weekday(): Monday=0, ..., Saturday=5, Sunday=6.
    days_since_saturday = (now_kst.weekday() - 5) % 7
    candidate_sat = (now_kst - timedelta(days=days_since_saturday)).replace(
        hour=9, minute=30, second=0, microsecond=0
    )

    # If today is Saturday at or after 09:30 (e.g., Saturday 09:42 publish run),
    # "previous Saturday 09:30" is 7 days prior so we capture the full past week.
    if days_since_saturday == 0 and now_kst >= candidate_sat:
        start_kst = candidate_sat - timedelta(days=7)
    elif candidate_sat > now_kst:
        start_kst = candidate_sat - timedelta(days=7)
    else:
        start_kst = candidate_sat

    return TimeWindow(start_kst=start_kst, end_kst=now_kst)
