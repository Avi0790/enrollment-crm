-- Admit rate = offers / applications with a decision. Yield = enrolled / offers.
CREATE VIEW v_funnel_by_term AS
SELECT t.term,
       COUNT(*) AS applications,
       SUM(a.status IN ('Admitted', 'Enrolled')) AS offers,
       SUM(a.status = 'Enrolled') AS enrolled,
       ROUND(100.0 * SUM(a.status IN ('Admitted', 'Enrolled')) / NULLIF(SUM(a.decision_on IS NOT NULL), 0), 1) AS admit_rate_pct,
       ROUND(100.0 * SUM(a.status = 'Enrolled') / NULLIF(SUM(a.status IN ('Admitted', 'Enrolled')), 0), 1) AS yield_pct
FROM fact_application a JOIN dim_term t USING (term_code)
GROUP BY t.term_code ORDER BY t.start_date;

CREATE VIEW v_seats_by_program AS
SELECT t.term, p.program, p.seats, COUNT(*) AS applications, SUM(a.status = 'Enrolled') AS enrolled,
       ROUND(100.0 * SUM(a.status = 'Enrolled') / p.seats, 1) AS seats_filled_pct,
       RANK() OVER (PARTITION BY a.term_code ORDER BY 1.0 * SUM(a.status = 'Enrolled') / p.seats DESC) AS rank_in_term
FROM fact_application a JOIN dim_program p USING (program_code) JOIN dim_term t USING (term_code)
GROUP BY a.term_code, a.program_code ORDER BY t.start_date, rank_in_term;

CREATE VIEW v_days_to_decision AS
WITH d AS (
    SELECT term_code, program_code, julianday(decision_on) - julianday(submitted_on) AS days,
           ROW_NUMBER() OVER (PARTITION BY term_code, program_code ORDER BY julianday(decision_on) - julianday(submitted_on)) AS n,
           COUNT(*) OVER (PARTITION BY term_code, program_code) AS total
    FROM fact_application WHERE decision_on IS NOT NULL)
SELECT t.term, p.program, MAX(d.total) AS decisions,
       ROUND(AVG(CASE WHEN n IN ((total + 1) / 2, (total + 2) / 2) THEN days END), 1) AS median_days
FROM d JOIN dim_term t USING (term_code) JOIN dim_program p USING (program_code)
GROUP BY d.term_code, d.program_code ORDER BY t.start_date, median_days DESC;

-- What is holding up applications right now
CREATE VIEW v_missing_documents AS
SELECT d.type AS missing_document, COUNT(*) AS applications_waiting
FROM fact_document d JOIN fact_application a USING (application_id)
WHERE a.status = 'Submitted' AND d.status = 'Requested'
GROUP BY d.type ORDER BY applications_waiting DESC;
