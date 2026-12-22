# MedRemind

**v0.1.0** — early open-source release from [NS Labs](https://nabeel-a.netlify.app).

Simple offline helper for families: track medicines with dose times and pill counts, print **today's reminder schedule**, flag **refills within N days**, and export a **plain-text caregiver summary**.

## Important disclaimer

**Not medical advice.** MedRemind does not diagnose, prescribe, or replace a doctor or pharmacist. Always follow the medicine label and instructions from a licensed clinician. Do not change doses based on this tool.

## Requirements

- Python 3.9+ (standard library only)

## Quick start

```bash
python medremind.py
# uses sample_medicines.json

python medremind.py -i sample_medicines.json --within-days 7 --summary caregiver.txt
python -m unittest discover -s tests -v
```

Example output:

```
MedRemind v0.1.0
========================================
DISCLAIMER: MedRemind is an organizational helper, not medical advice. ...

Today's schedule:
  08:00  Metformin  500 mg
  09:00  Amlodipine  5 mg
  09:00  Vitamin D  1000 IU
  20:00  Metformin  500 mg

Refills needed within 7 day(s): 2
  ! Amlodipine: 5 left (~5.0d)
  ! Metformin: 20 left (~10.0d)   # only if threshold covers it
```

## Input format (`sample_medicines.json`)

| Field | Meaning |
|---|---|
| `refill_within_days` | Default threshold for refill flags |
| `medicines[].name` | Medicine name |
| `medicines[].dose` | Dose label (free text, e.g. `500 mg`) |
| `medicines[].times` | List of `HH:MM` dose times (24h) |
| `medicines[].pills_remaining` | Current stock |
| `medicines[].pills_per_dose` | Pills consumed each dose (default 1) |
| `medicines[].notes` | Optional note for caregivers |

Days remaining ≈ `pills_remaining / (len(times) * pills_per_dose)`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Mark doses taken / skipped for the day and adjust stock automatically
- [ ] Multi-profile households (grandparents, kids) in one file
- [ ] Optional local notification hook (OS-dependent; still offline-first)
- [ ] Pharmacy refill request plain-text / WhatsApp draft
- [ ] Simple mobile-friendly web UI that never leaves the device

## License

MIT © 2026 Nabeel Mohammad A
