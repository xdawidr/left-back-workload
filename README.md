# Lech's left-back: who can share Gurgul's minutes?

A workload study of Michał Gurgul (Lech Poznań), 2026/27 season up to 17 December 2026.
Independent project, not affiliated with the club.

![Gurgul's minutes in the last 28 days](reports/workload_28d.png)

## Findings

1. Gurgul played 93% of all Lech minutes. Three deputies covered the other 208 at left-back.
2. With Poland U21, he played 34 matches and 2,912 minutes. After 8 of them he had over
   600 minutes in 28 days.
3. We do not know how Lech perform without him. Each deputy played there only once.
4. In league matches played up to 4 days after a European match, Lech took 2.30 points
   per match (10 matches) and 2.13 in the other 8. No drop so far, but the sample is small.

## Recommendation

Use the January camp to see who can start. Then plan Gurgul's rest matches in advance.
See [the one-page coach report](reports/left_back_report.pdf).

## Approach

I defined the question and the rules, collected the data by hand from public sources, and
checked some matches in a second source. Automated tests guard the key numbers.
Tools: PostgreSQL, SQL, Python, Docker, Claude Code.

## How to run

Copy `.env.example` to `.env` and set a database password. Then:

```sh
docker compose up -d --wait
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python load.py
.venv/bin/python report.py
.venv/bin/python -m unittest
```

## Structure

`data/` CSV files · `sql/` schema and queries · `load.py` loader · `report.py` charts and
report · `reports/` output · `tests/` checks

## Data sources

Sofascore, Flashscore, 90minut, PZPN, club and press reports. Minutes for four August
matches were derived from a published season total.

## Limitations

Public data only: no GPS, medical or training data. No stoppage time. No comparison with
other left-backs yet. 600 minutes is not a medical threshold.

## Next steps

Comparison with European left-backs, a Grafana panel, an AI assistant.
