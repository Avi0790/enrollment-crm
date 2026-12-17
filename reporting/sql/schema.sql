-- Reporting tables. No names, emails or birth dates: reports don't need them.
CREATE TABLE dim_program (program_code TEXT PRIMARY KEY, program TEXT NOT NULL, department TEXT, level TEXT, seats INTEGER);
CREATE TABLE dim_term (term_code TEXT PRIMARY KEY, term TEXT NOT NULL, start_date TEXT, deadline TEXT);
CREATE TABLE fact_application (
    application_id TEXT PRIMARY KEY, applicant_id TEXT NOT NULL,
    program_code TEXT NOT NULL REFERENCES dim_program, term_code TEXT NOT NULL REFERENCES dim_term,
    status TEXT NOT NULL, gpa REAL, submitted_on TEXT NOT NULL, decision_on TEXT, enrolled_on TEXT);
CREATE TABLE fact_document (
    document_id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES fact_application,
    type TEXT NOT NULL, status TEXT NOT NULL, received_on TEXT);
