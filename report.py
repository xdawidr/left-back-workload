"""Build the coach charts and report from the database. Makes no API requests."""

import csv
from collections import Counter
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from load import PLAYER_ID, connect

ROOT = Path(__file__).resolve().parent
QUERY = ROOT / "sql" / "workload.sql"
EUROPE_QUERY = ROOT / "sql" / "after_europe.sql"
CHART = ROOT / "reports" / "workload_28d.png"
COVER = ROOT / "data" / "manual" / "left_back_cover.csv"
LEFT_BACK_CHART = ROOT / "reports" / "left_back_minutes.png"
REPORT = ROOT / "reports" / "left_back_report.pdf"

# The season's first match was on 16 July, so earlier windows are shorter than 28 days.
FIRST_FULL_WINDOW = date(2026, 8, 12)

# A descriptive line (almost seven full matches in four weeks), not a medical threshold.
REFERENCE_MINUTES = 600

HIGHLIGHT = "#2a78d6"
NEUTRAL = "#b5b3ac"
SHADE = "#f0efeb"
DATA_LINE = ("Data: public sources (Sofascore, Flashscore, 90minut, PZPN, club and press "
             "reports), collected by hand;\n"
             "minutes for four August matches derived from a season total.")

INK = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e1e0d9"


def fetch_workload():
    """Run sql/workload.sql unchanged and return its rows as dictionaries."""
    with connect() as connection:
        cursor = connection.execute(QUERY.read_text())
        names = [column.name for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


def fetch_after_europe():
    """Run sql/after_europe.sql unchanged; return {after_europe: (matches, points, per match)}."""
    with connect() as connection:
        rows = connection.execute(EUROPE_QUERY.read_text()).fetchall()
    return {after: (matches, points, average) for after, matches, points, average in rows}


def stretches_above(rows, limit):
    """Group consecutive appearances whose 28-day total is above the limit."""
    groups = groupby(rows, key=lambda row: row["minutes_28d"] > limit)
    return [list(group) for above, group in groups if above]


def draw_workload(axes, rows, size=10, small=8, crowded=False):
    """Draw the 28-day bars on the axes. Sizes are font sizes in points."""
    days = [row["match_date"] for row in rows]
    minutes = [row["minutes_28d"] for row in rows]
    # An incomplete window can only understate the total, so it counts if above the line.
    stretches = stretches_above(rows, REFERENCE_MINUTES)
    highest = max(minutes)

    left = days[0] - timedelta(days=3)
    right = days[-1] + timedelta(days=3)
    edge = FIRST_FULL_WINDOW - timedelta(hours=12)
    axes.axvspan(left, edge, color=SHADE, zorder=0)
    axes.text(left + (edge - left) / 2, highest * (1.33 if crowded else 1.12), "window not\ncomplete yet",
              ha="center", va="center", color=MUTED, fontsize=size)

    axes.bar(days, minutes, width=2.2, zorder=2,
             color=[HIGHLIGHT if value > REFERENCE_MINUTES else NEUTRAL
                   for value in minutes])

    # The query returns no team column; only U21 opponents end in "U21".
    for row in rows:
        if row["opponent"].endswith(" U21"):
            height, shift = row["minutes_28d"], 0
            # On the short chart, lift a label that the reference line would cross.
            if crowded and REFERENCE_MINUTES - 100 < height <= REFERENCE_MINUTES:
                height, shift = REFERENCE_MINUTES, 9  # and clear of the peak label
            axes.annotate("U21", (row["match_date"], height), xytext=(shift, 1 if crowded else 3),
                          textcoords="offset points", ha="center", va="bottom",
                          color=MUTED, fontsize=small)

    axes.axhline(REFERENCE_MINUTES, color=MUTED, linewidth=0.8, zorder=3)

    middles = [s[0]["match_date"] + (s[-1]["match_date"] - s[0]["match_date"]) / 2
               for s in stretches]
    for index, stretch in enumerate(stretches):
        first, last = stretch[0]["match_date"], stretch[-1]["match_date"]
        top = max(row["minutes_28d"] for row in stretch)
        align = "center"
        # On a narrow page, labels of stretches close together are pushed apart.
        if crowded and index + 1 < len(stretches) and (
                middles[index + 1] - middles[index]).days < 21:
            align = "right"
        elif crowded and index and (middles[index] - middles[index - 1]).days < 21:
            align = "left"
        axes.annotate(f"{top} min", (middles[index], top), xytext=(0, 6),
                      textcoords="offset points", ha=align, va="bottom",
                      color=INK, fontsize=size, fontweight="bold")

    axes.set_xlim(left, right)
    axes.set_ylim(0, highest * (1.48 if crowded else 1.2))
    axes.yaxis.set_major_locator(MultipleLocator(200))  # keeps lines off the labels
    axes.xaxis.set_major_locator(mdates.MonthLocator())
    axes.xaxis.set_major_formatter(mdates.DateFormatter("1 %b"))
    axes.set_xlabel(f"Match date ({days[0].year})", color=MUTED)
    axes.set_ylabel("Minutes in the last 28 days", color=MUTED)
    axes.tick_params(colors=MUTED, length=0, pad=6)
    axes.grid(axis="y", color=GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(NEUTRAL)

def workload_chart(rows):
    above = sum(row["minutes_28d"] > REFERENCE_MINUTES for row in rows)
    figure, axes = plt.subplots(figsize=(12, 6.4), dpi=160)
    figure.subplots_adjust(left=0.07, right=0.98, top=0.84, bottom=0.18)
    draw_workload(axes, rows)

    figure.text(0.012, 0.95,
                f"Gurgul had over {REFERENCE_MINUTES} minutes in 28 days "
                f"after {above} of his {len(rows)} matches",
                fontsize=17, fontweight="bold", color=INK)
    figure.text(0.012, 0.902,
                "Each bar is one match he played, for Lech or Poland U21: "
                "his minutes in the 28 days up to and including that day",
                fontsize=11, color=MUTED)
    figure.text(0.012, 0.022,
                f"{REFERENCE_MINUTES} is a descriptive line (almost seven full matches "
                "in four weeks), not a medical threshold. "
                "Lech and Poland U21 matches, no stoppage time.\n"
                + DATA_LINE,
                fontsize=9, color=MUTED, linespacing=1.6)

    CHART.parent.mkdir(exist_ok=True)
    figure.savefig(CHART)
    plt.close(figure)


def left_back_minutes():
    """Return ({player: minutes}, number of Lech matches, minutes available).

    Gurgul's minutes come from the database, the others from the cover CSV.
    Stops if any match does not add up to its full length.
    """
    with connect() as connection:
        matches = connection.execute(
            "SELECT match_date, extra_time, minutes "
            "FROM matches JOIN player_match_stats USING (match_id) "
            "WHERE player_id = %s AND team <> 'Poland U21'", (PLAYER_ID,)).fetchall()
    with COVER.open(newline="") as file:
        cover = list(csv.DictReader(file))

    totals = {"Gurgul": sum(minutes or 0 for _, _, minutes in matches)}
    covered = {day: minutes or 0 for day, _, minutes in matches}
    for row in cover:
        day, minutes = date.fromisoformat(row["match_date"]), int(row["minutes"])
        covered[day] += minutes  # a date without a Lech match raises KeyError
        totals[row["player"]] = totals.get(row["player"], 0) + minutes

    lengths = {day: 120 if extra_time else 90 for day, extra_time, _ in matches}
    wrong = {str(day): (covered[day], lengths[day])
             for day in lengths if covered[day] != lengths[day]}
    if wrong:
        raise SystemExit(f"minutes do not add up (found, expected): {wrong}")
    return totals, len(matches), sum(lengths.values())


def draw_left_back(axes, totals, available, size=11, room=1.18):
    players = sorted(totals, key=totals.get, reverse=True)
    minutes = [totals[player] for player in players]

    axes.barh(players, minutes, height=0.62,
              color=[HIGHLIGHT if player == "Gurgul" else NEUTRAL for player in players])
    for index, value in enumerate(minutes):
        axes.annotate(f"{value:,} min  ({value / available:.1%})", (value, index),
                      xytext=(6, 0), textcoords="offset points", va="center",
                      color=INK, fontsize=size, fontweight="bold")

    axes.invert_yaxis()  # most minutes on top
    axes.set_xlim(0, max(minutes) * room)  # room for the labels
    axes.tick_params(colors=INK, length=0, pad=8, labelsize=size)
    axes.set_xticks([])
    for side in ("top", "right", "bottom"):
        axes.spines[side].set_visible(False)
    axes.spines["left"].set_color(NEUTRAL)

def left_back_chart(totals, match_count, available):
    figure, axes = plt.subplots(figsize=(12, 5.4), dpi=160)
    figure.subplots_adjust(left=0.1, right=0.98, top=0.8, bottom=0.17)
    draw_left_back(axes, totals, available)

    figure.text(0.012, 0.93,
                f"Gurgul played {totals['Gurgul'] / available:.0%} "
                "of Lech's minutes",
                fontsize=17, fontweight="bold", color=INK)
    figure.text(0.012, 0.87,
                f"Lech's {match_count} matches in 2026/27, {available:,} minutes "
                "without stoppage time",
                fontsize=11, color=MUTED)
    figure.text(0.012, 0.025,
                "Lech matches only, no stoppage time.\n" + DATA_LINE,
                fontsize=9, color=MUTED, linespacing=1.6)

    LEFT_BACK_CHART.parent.mkdir(exist_ok=True)
    figure.savefig(LEFT_BACK_CHART)
    plt.close(figure)


def cover_appearances():
    """Return {deputy: matches in which they covered left-back}."""
    with COVER.open(newline="") as file:
        return Counter(row["player"] for row in csv.DictReader(file)
                       if int(row["minutes"]) > 0)


def findings(rows, totals, available, cover, europe):
    """The four findings, with every number taken from the data."""
    words = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    deputies = [player for player in totals if player != "Gurgul"]
    # The third finding's wording is only true if nobody covered twice.
    if any(cover[player] != 1 for player in deputies):
        raise SystemExit(f"rewrite finding 3: deputy appearances are {dict(cover)}")
    above = sum(row["minutes_28d"] > REFERENCE_MINUTES for row in rows)
    (after, _, after_average), (other, _, other_average) = europe[True], europe[False]
    # The fourth finding's wording is only true while there is no drop.
    if after_average < other_average:
        raise SystemExit(f"rewrite finding 4: {after_average} after Europe, {other_average} otherwise")
    return [
        f"Gurgul played {totals['Gurgul'] / available:.0%} of all Lech minutes. "
        f"{words[len(deputies)].capitalize()} deputies covered the other "
        f"{sum(totals[player] for player in deputies):,} at left-back.",
        f"Including Poland U21, he played {len(rows)} matches and "
        f"{sum(row['minutes'] for row in rows):,} minutes. After {above} of those matches "
        f"he had over {REFERENCE_MINUTES} minutes in 28 days.",
        "We do not know how Lech perform without him, because each deputy played there "
        "only once. That is a risk in itself.",
        "In league matches played up to 4 days after a European match, "
        f"Lech took {after_average:.2f} points per match ({after} matches) and "
        f"{other_average:.2f} in the other {other}. We see no drop so far, but the sample is "
        "small and opponents differ.",
    ]


TITLE = "Lech's left-back: who can share Gurgul's minutes?"
BYLINE = ("Dawid Rychliński · 25 December 2026 · "
          "Independent project, not affiliated with Lech Poznań")
FOOTNOTE = "*Sporting director Tomasz Rząsa, Przegląd Sportowy Onet, December 2026"
FOOTNOTE_URL = ("https://przegladsportowy.onet.pl/pilka-nozna/ekstraklasa/lecha-poznan-czeka-"
                "duza-strata-sportowa-dyrektor-mowi-wprost/tvskpsq")
RECOMMENDATION = (
    "Lech expect Moutinho back for the January camp, with Bartczak competing for the "
    "position.* Use the camp to see who can start, then plan in advance the matches in "
    "which Gurgul rests, beginning with weeks that include a European match. If neither "
    "player is ready after the camp, bring in a left-back on loan. If Gurgul leaves, Lech "
    "need a successor.")
LIMITATIONS = (
    "Public data only: no GPS, medical or training data. "
    f"Whether {REFERENCE_MINUTES} minutes is high compared with other left-backs has not "
    "been tested yet. This report does not assess fitness or the quality of any player.")

A4 = (595.28, 841.89)  # points
MARGIN = 40
BODY = 10.5  # font size of the running text
SMALL = 10   # the smallest font size anywhere on the page


def wrap(figure, text, size, width):
    """Split text into lines no wider than width points, as matplotlib draws them."""
    probe = figure.text(0, 0, "", fontsize=size)
    renderer = figure.canvas.get_renderer()

    def too_wide(line):
        probe.set_text(line)
        return probe.get_window_extent(renderer).width * 72 / figure.dpi > width

    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and too_wide(longer):
            lines.append(word)
        else:
            lines[-1] = longer
    probe.remove()
    return lines


def report_page(rows, totals, match_count, available, cover, europe):
    """Lay out the one-page A4 report, from the top down, and return the figure."""
    width, height = A4
    figure = plt.figure(figsize=(width / 72, height / 72), dpi=72)
    top = MARGIN  # distance from the top of the page, in points

    def write(text, size=BODY, color=INK, bold=False, indent=0, after=0, url=None):
        nonlocal top
        for line in wrap(figure, text, size, width - 2 * MARGIN - indent):
            figure.text((MARGIN + indent) / width, 1 - top / height, line, va="top",
                        fontsize=size, color=color, fontweight="bold" if bold else "normal", url=url)
            top += size * 1.35
        top += after

    def heading(text):
        write(text, size=12, bold=True, after=3)

    def chart(left, tall):
        nonlocal top
        axes = figure.add_axes((left / width, 1 - (top + tall) / height,
                                (width - left - MARGIN) / width, tall / height))
        top += tall
        return axes

    write(TITLE, size=17, bold=True, after=2)
    write(BYLINE, size=SMALL, color=MUTED, after=10)

    heading("Findings")
    for number, finding in enumerate(findings(rows, totals, available, cover, europe), 1):
        figure.text(MARGIN / width, 1 - top / height, f"{number}.", va="top", fontsize=BODY)
        write(finding, indent=16, after=3)
    top += 7

    heading("Recommendation")
    write(RECOMMENDATION, after=2)
    write(FOOTNOTE, size=SMALL, color=MUTED, after=10, url=FOOTNOTE_URL)

    heading(f"Minutes in Lech's {match_count} matches")
    draw_left_back(chart(MARGIN + 62, 80), totals, available, size=SMALL, room=1.36)
    top += 4
    write(f"{available:,} minutes without stoppage time. Gurgul: all his minutes. "
          "Deputies: minutes at left-back.", size=SMALL, color=MUTED, after=10)

    heading("Gurgul's minutes in the last 28 days, after each match he played")
    top += 4
    axes = chart(MARGIN + 36, 116)
    draw_workload(axes, rows, size=SMALL, small=SMALL, crowded=True)
    axes.set_ylabel("Minutes", color=MUTED, fontsize=SMALL, labelpad=2)
    axes.set_xlabel("")
    axes.tick_params(labelsize=SMALL, pad=3)
    top += 20  # date labels
    write(f"Lech and Poland U21 matches in {rows[0]['match_date'].year}, no stoppage time. "
          f"{REFERENCE_MINUTES} is a descriptive line, not a medical threshold.",
          size=SMALL, color=MUTED, after=10)

    heading("Limitations")
    write(LIMITATIONS, after=6)
    write(DATA_LINE, size=SMALL, color=MUTED)

    if top > height - MARGIN:
        raise SystemExit(f"the report does not fit on one page ({top:.0f} points)")
    return figure


def write_report(figure):
    # TrueType fonts stay selectable; no creation date, so reruns give the same file.
    with plt.rc_context({"pdf.fonttype": 42}):
        figure.savefig(REPORT, metadata={"Title": TITLE, "CreationDate": None})
    plt.close(figure)


def main():
    rows = fetch_workload()
    workload_chart(rows)
    print(f"saved {CHART.relative_to(ROOT)}")
    minutes = left_back_minutes()
    left_back_chart(*minutes)
    print(f"saved {LEFT_BACK_CHART.relative_to(ROOT)}")
    write_report(report_page(rows, *minutes, cover_appearances(),
                             fetch_after_europe()))
    print(f"saved {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
