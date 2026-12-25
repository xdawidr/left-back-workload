-- Lech's league points after a European match up to 4 days earlier vs other league matches.
WITH lech AS (
    SELECT
        match_date,
        competition,
        CASE WHEN home_team = 'Lech'
             THEN home_goals - away_goals ELSE away_goals - home_goals END AS goal_diff
    FROM matches
    WHERE 'Lech' IN (home_team, away_team)
), with_previous AS (
    SELECT
        *,
        LAG(competition) OVER w AS prev_competition,
        match_date - LAG(match_date) OVER w AS rest_days
    FROM lech
    WINDOW w AS (ORDER BY match_date)
)
SELECT
    (prev_competition LIKE 'UEFA%' AND rest_days <= 4) AS after_europe,
    COUNT(*) AS matches,
    SUM(CASE WHEN goal_diff > 0 THEN 3 WHEN goal_diff = 0 THEN 1 ELSE 0 END) AS points,
    ROUND(AVG(CASE WHEN goal_diff > 0 THEN 3 WHEN goal_diff = 0 THEN 1 ELSE 0 END), 2) AS points_per_match
FROM with_previous
WHERE competition = 'Ekstraklasa'
GROUP BY 1
ORDER BY 1 DESC;
