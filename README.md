# punchpay

A punch-to-pay engine for Quebec manufacturers: raw time-clock punches go in,
payslips come out. Pure Python, standard library only, all money in `Decimal`.

This is an early starting point. It runs end to end on a thin slice of the
problem and is honest about what it does not do yet.

## What works today

- **Punches to shifts.** Reads a punch CSV and pairs each IN with the next OUT
  per employee. Shifts may cross midnight. Elapsed time is computed in UTC, so
  a night shift across a clock change is paid for the hours really worked
  (7 on the spring night, 9 on the fall night).
- **Weekly hours.** A shift belongs to the work week it starts in (Sunday start
  by default). Hours past 40 in a week are overtime, paid at 1.5 times the rate.
- **Kernel.** Gross pay, flat-rate deductions with an annual maximum, and net
  pay, rounded half up to the cent. Year-to-date amounts are passed in, so the
  same inputs always give the same payslip.
- **Rules as data.** Rates and thresholds load from a JSON rule set.
- **CLI.** Punches, employees and rules in; payslips as JSON out.

## What it does not do yet

- **No statutory deductions.** `data/demo_rules.json` holds made-up DEMO rates.
  QPP, QPIP, EI, federal and Quebec income tax are not implemented, so the net
  pay it prints is not a real net pay.
- **Strict punches only.** A missing or duplicate punch stops the run with an
  error; nothing is repaired or flagged for review.
- **Ambiguous clock times.** A punch inside the repeated hour of the fall clock
  change is read as the first occurrence.
- **No shift premiums, piece rate, statutory holidays or vacation accrual.**
- **No storage.** No database, no locked pay periods, no corrections after the
  fact, no year-end slips.
- **One pay period per run.** Every punch in the file is treated as one period.

## Run it

Requires Python 3.11 or later.

```
python -m pip install -e ".[dev]"
python -m pytest
python -m punchpay --punches examples/punches.csv --employees examples/employees.csv --rules data/demo_rules.json
```

Without installing, set `PYTHONPATH=src` before the last command.

## Input formats

`punches.csv`: local plant time (America/Toronto), ISO format.

```
employee_id,timestamp,kind
E001,2026-03-02T07:00,IN
E001,2026-03-02T15:30,OUT
```

`employees.csv`:

```
employee_id,name,hourly_rate
E001,Sample Worker One,24.50
```

All names, employees and punches in this repository are made up.

## Layout

```
src/punchpay/
  money.py     rounding to the cent
  punches.py   punch records, CSV reader, pairing into shifts
  hours.py     work weeks and the overtime split
  rules.py     rule sets loaded from JSON
  kernel.py    gross pay, capped deductions, payslip
  cli.py       command line entry point
data/          DEMO rule set
examples/      sample punches and employees
tests/         pytest suite
```

## License

MIT
