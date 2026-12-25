-- Rest days between Gurgul's consecutive appearances, for Lech or Poland U21.
WITH appearances AS (
    SELECT
        m.match_date,
        m.competition,
        CASE WHEN m.home_team = s.team THEN m.away_team ELSE m.home_team END AS opponent,
        s.minutes
    FROM player_match_stats s
    JOIN matches m USING (match_id)
    WHERE s.appeared IS TRUE
)
SELECT
    match_date,
    competition,
    opponent,
    minutes,
    match_date - LAG(match_date) OVER (ORDER BY match_date) AS rest_days
FROM appearances
ORDER BY match_date;
