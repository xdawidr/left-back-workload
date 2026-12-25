-- Gurgul's minutes and appearances in the 28 days up to and including each match.
WITH appearances AS (
    SELECT
        m.match_date,
        CASE WHEN m.home_team = s.team THEN m.away_team ELSE m.home_team END AS opponent,
        s.minutes
    FROM player_match_stats s
    JOIN matches m USING (match_id)
    WHERE s.appeared IS TRUE
)
SELECT
    match_date,
    opponent,
    minutes,
    SUM(minutes) OVER last_28_days AS minutes_28d,
    COUNT(*)     OVER last_28_days AS appearances_28d
FROM appearances
WINDOW last_28_days AS (
    ORDER BY match_date
    RANGE BETWEEN INTERVAL '27 days' PRECEDING AND CURRENT ROW
)
ORDER BY match_date;
