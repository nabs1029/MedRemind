#!/usr/bin/env python3
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import time
from pathlib import Path

import medremind as mr


def sample_meds() -> list[mr.Medicine]:
    return [
        mr.Medicine("Metformin", "500 mg", ["08:00", "20:00"], 20, 1, "With food"),
        mr.Medicine("Amlodipine", "5 mg", ["09:00"], 5, 1, "BP"),
        mr.Medicine("Vitamin D", "1000 IU", ["09:00"], 40, 1, ""),
    ]


class MedRemindTests(unittest.TestCase):
    def test_todays_schedule_sorted(self):
        schedule = mr.todays_schedule(sample_meds())
        times = [r.at for r in schedule]
        self.assertEqual(times, sorted(times))
        self.assertEqual(schedule[0].medicine, "Metformin")
        self.assertEqual(schedule[0].at, time(8, 0))
        self.assertEqual(len(schedule), 4)

    def test_refill_flags_threshold(self):
        flags = mr.refill_flags(sample_meds(), within_days=7)
        names = {f.medicine for f in flags}
        self.assertIn("Amlodipine", names)  # 5 pills / 1 per day = 5 days
        self.assertNotIn("Vitamin D", names)  # 40 days
        # Metformin: 20 pills / 2 per day = 10 days -> outside 7
        self.assertNotIn("Metformin", names)
        flags10 = mr.refill_flags(sample_meds(), within_days=10)
        self.assertIn("Metformin", {f.medicine for f in flags10})

    def test_caregiver_summary_contains_disclaimer(self):
        text = mr.caregiver_summary(sample_meds(), within_days=7)
        self.assertIn("Not medical advice", text)
        self.assertIn("Today's reminder schedule", text)
        self.assertIn("Amlodipine", text)

    def test_cli_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            inp = tdir / "meds.json"
            out = tdir / "summary.txt"
            payload = {
                "refill_within_days": 7,
                "medicines": [
                    {
                        "name": "TestMed",
                        "dose": "10 mg",
                        "times": ["07:30"],
                        "pills_remaining": 3,
                        "pills_per_dose": 1,
                    }
                ],
            }
            inp.write_text(json.dumps(payload), encoding="utf-8")
            code = mr.main(["-i", str(inp), "--summary", str(out)])
            self.assertEqual(code, 0)
            body = out.read_text(encoding="utf-8")
            self.assertIn("TestMed", body)
            self.assertIn("DISCLAIMER", body)


if __name__ == "__main__":
    unittest.main()
