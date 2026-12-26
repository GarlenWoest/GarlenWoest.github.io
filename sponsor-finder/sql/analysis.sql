-- name: top_employers
-- Top 25 sponsors, with each one's share of all filings and a running total.
WITH per_employer AS (
    SELECT employer_id, COUNT(*) AS filings, SUM(is_new_hire) AS new_hires
    FROM filings
    GROUP BY employer_id
)
SELECT RANK() OVER (ORDER BY p.filings DESC) AS place,
       e.display_name AS employer,
       p.filings,
       p.new_hires,
       ROUND(100.0 * p.filings / SUM(p.filings) OVER (), 2) AS pct_of_all,
       ROUND(100.0 * SUM(p.filings) OVER (ORDER BY p.filings DESC, p.employer_id) / SUM(p.filings) OVER (), 1) AS running_pct
FROM per_employer p
JOIN employers e USING (employer_id)
ORDER BY p.filings DESC, p.employer_id
LIMIT 25;

-- name: pay_by_family
-- Median pay per job family. SQLite has no MEDIAN, so take the middle row (or the middle two).
WITH ordered AS (
    SELECT family, wage,
           ROW_NUMBER() OVER (PARTITION BY family ORDER BY wage) AS n,
           COUNT(*) OVER (PARTITION BY family) AS total
    FROM filings
)
SELECT family,
       MAX(total) AS filings,
       ROUND(AVG(wage)) AS median_pay
FROM ordered
WHERE n IN ((total + 1) / 2, (total + 2) / 2)
GROUP BY family
ORDER BY filings DESC;

-- name: level_share
-- Share of filings at wage level II or higher (more entries in the new weighted lottery).
SELECT family,
       COUNT(wage_level) AS with_level,
       ROUND(100.0 * SUM(wage_level IN ('II', 'III', 'IV')) / COUNT(wage_level), 1) AS pct_level_2_plus
FROM filings
GROUP BY family
ORDER BY pct_level_2_plus DESC;

-- name: states
-- Filings by state, and how many of them are for new hires.
SELECT RANK() OVER (ORDER BY COUNT(*) DESC) AS place,
       state,
       COUNT(*) AS filings,
       COUNT(DISTINCT employer_id) AS employers,
       ROUND(100.0 * AVG(is_new_hire), 1) AS pct_new_hire
FROM filings
GROUP BY state
ORDER BY filings DESC
LIMIT 15;

-- name: best_for_new_hires
-- Employers that mostly file for new people, not only extensions. At least 50 filings.
SELECT e.display_name AS employer,
       COUNT(*) AS filings,
       SUM(f.is_new_hire) AS new_hires,
       ROUND(100.0 * AVG(f.is_new_hire), 1) AS pct_new_hire
FROM filings f
JOIN employers e USING (employer_id)
GROUP BY f.employer_id
HAVING COUNT(*) >= 50
ORDER BY pct_new_hire DESC, filings DESC
LIMIT 15;
