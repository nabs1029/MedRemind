#!/usr/bin/env python3
"""MedRemind — medicine reminders and refill flags for families.

v0.1.0 — early version. Scheduling helper only.

DISCLAIMER: Not medical advice. Not a substitute for a doctor, pharmacist,
or labeled prescription instructions. Always follow guidance from a licensed
clinician. Do not change doses based on this tool.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


VERSION = "0.1.0"

DISCLAIMER = (
    "DISCLAIMER: MedRemind is an organizational helper, not medical advice. "
    "It does not diagnose, prescribe, or replace a clinician or pharmacist. "
    "Follow the medicine label and your doctor's instructions."
)


@dataclass
class Medicine:
    name: str
    dose: str
    times: List[str]  # "HH:MM" 24h
    pills_remaining: int
    pills_per_dose: float
    notes: str = ""

    def doses_per_day(self) -> int:
        return len(self.times)

    def pills_per_day(self) -> float:
        return self.doses_per_day() * float(self.pills_per_dose)

    def days_remaining(self) -> Optional[float]:
        daily = self.pills_per_day()
        if daily <= 0:
            return None
        return self.pills_remaining / daily


@dataclass
class Reminder:
    at: time
    medicine: str
    dose: str
    pills_per_dose: float
    notes: str = ""


@dataclass
class RefillFlag:
    medicine: str
    pills_remaining: int
    pills_per_day: float
    days_remaining: float
    threshold_days: int


def _parse_hhmm(value: str) -> time:
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid time {value!r}; expected HH:MM")
    hour, minute = int(parts[0]), int(parts[1])
    return time(hour, minute)


def load_medicines(path: Path) -> List[Medicine]:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_list = data["medicines"] if isinstance(data, dict) else data
    medicines: List[Medicine] = []
    for raw in raw_list:
        times = [str(t) for t in raw["times"]]
        for t in times:
            _parse_hhmm(t)  # validate
        med = Medicine(
            name=str(raw["name"]),
            dose=str(raw["dose"]),
            times=times,
            pills_remaining=int(raw["pills_remaining"]),
            pills_per_dose=float(raw.get("pills_per_dose", 1)),
            notes=str(raw.get("notes", "")),
        )
        if med.pills_remaining < 0:
            raise ValueError(f"pills_remaining for {med.name!r} must be >= 0")
        if med.pills_per_dose <= 0:
            raise ValueError(f"pills_per_dose for {med.name!r} must be > 0")
        if not med.times:
            raise ValueError(f"{med.name!r} needs at least one dose time")
        medicines.append(med)
    if not medicines:
        raise ValueError("At least one medicine is required")
    return medicines


def todays_schedule(medicines: Sequence[Medicine]) -> List[Reminder]:
    reminders: List[Reminder] = []
    for med in medicines:
        for t in med.times:
            reminders.append(
                Reminder(
                    at=_parse_hhmm(t),
                    medicine=med.name,
                    dose=med.dose,
                    pills_per_dose=med.pills_per_dose,
                    notes=med.notes,
                )
            )
    reminders.sort(key=lambda r: (r.at.hour, r.at.minute, r.medicine))
    return reminders


def refill_flags(
    medicines: Sequence[Medicine],
    within_days: int,
) -> List[RefillFlag]:
    if within_days < 0:
        raise ValueError("within_days must be >= 0")
    flags: List[RefillFlag] = []
    for med in medicines:
        days = med.days_remaining()
        if days is None:
            continue
        if days <= within_days:
            flags.append(
                RefillFlag(
                    medicine=med.name,
                    pills_remaining=med.pills_remaining,
                    pills_per_day=med.pills_per_day(),
                    days_remaining=round(days, 2),
                    threshold_days=within_days,
                )
            )
    flags.sort(key=lambda f: f.days_remaining)
    return flags


def caregiver_summary(
    medicines: Sequence[Medicine],
    within_days: int,
    for_day: Optional[date] = None,
) -> str:
    day = for_day or date.today()
    schedule = todays_schedule(medicines)
    flags = refill_flags(medicines, within_days)
    lines = [
        f"MedRemind caregiver summary — {day.isoformat()}",
        f"(v{VERSION})",
        "",
        DISCLAIMER,
        "",
        "Today's reminder schedule:",
    ]
    if not schedule:
        lines.append("  (none)")
    for r in schedule:
        note = f" — {r.notes}" if r.notes else ""
        lines.append(
            f"  {r.at.strftime('%H:%M')}  {r.medicine}  {r.dose}  "
            f"({r.pills_per_dose:g} pill/dose){note}"
        )
    lines.append("")
    lines.append(f"Refill flags (within {within_days} day(s)):")
    if not flags:
        lines.append("  None — stocks look OK for the threshold window.")
    for f in flags:
        lines.append(
            f"  ! {f.medicine}: {f.pills_remaining} pills left "
            f"(~{f.days_remaining} day(s) at {f.pills_per_day:g}/day)"
        )
    lines.append("")
    lines.append("Medicines tracked:")
    for med in medicines:
        days = med.days_remaining()
        days_s = f"{days:.1f}d" if days is not None else "n/a"
        lines.append(
            f"  - {med.name}: {med.dose}; times {', '.join(med.times)}; "
            f"{med.pills_remaining} pills (~{days_s})"
        )
    lines.append("")
    return "\n".join(lines)


def print_report(medicines: Sequence[Medicine], within_days: int) -> None:
    print(f"MedRemind v{VERSION}")
    print("=" * 40)
    print(DISCLAIMER)
    print()
    schedule = todays_schedule(medicines)
    print("Today's schedule:")
    for r in schedule:
        print(f"  {r.at.strftime('%H:%M')}  {r.medicine}  {r.dose}")
    print()
    flags = refill_flags(medicines, within_days)
    print(f"Refills needed within {within_days} day(s): {len(flags)}")
    for f in flags:
        print(
            f"  ! {f.medicine}: {f.pills_remaining} left (~{f.days_remaining}d)"
        )
    if not flags:
        print("  (none)")
    print()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="medremind",
        description="Medicine reminders, refill flags, and caregiver summary.",
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=Path("sample_medicines.json"),
        help="JSON medicines file (default: sample_medicines.json)",
    )
    parser.add_argument(
        "--within-days",
        type=int,
        default=None,
        help="Flag refills when stock lasts this many days or fewer",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="Write plain-text caregiver summary to this path",
    )
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.version:
        print(VERSION)
        return 0

    data = json.loads(args.input.read_text(encoding="utf-8"))
    medicines = load_medicines(args.input)
    within = (
        args.within_days
        if args.within_days is not None
        else int(data.get("refill_within_days", 7) if isinstance(data, dict) else 7)
    )

    print_report(medicines, within)
    summary = caregiver_summary(medicines, within)
    if args.summary:
        args.summary.write_text(summary, encoding="utf-8")
        print(f"Wrote caregiver summary: {args.summary}")
    else:
        print("--- Caregiver summary ---")
        print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
