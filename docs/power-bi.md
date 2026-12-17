# Power BI report

`python -m reporting.build` writes four files to `reporting/powerbi/`. They hold no names, emails or birth dates. The report was built in the Power BI service. Power Query reads the four files from this repository and sets the data types.

![Overview page](images/powerbi-overview.png)

## Model

![Star schema](images/powerbi-model.png)

Load the four files and set these relationships, all one-to-many with single-direction filters:

- `dim_program[program_code]` to `fact_application[program_code]`
- `dim_term[term_code]` to `fact_application[term_code]`
- `fact_application[application_id]` to `fact_document[application_id]`

Sort `dim_term[term]` by `dim_term[start_date]`.

Power Query also adds `days_to_decision` to `fact_application`: the days from `submitted_on` to `decision_on`, blank when there is no decision.

## Measures

```dax
Applications = COUNTROWS(fact_application)
Offers = CALCULATE([Applications], fact_application[status] IN {"Admitted", "Enrolled"})
Enrolled = CALCULATE([Applications], fact_application[status] = "Enrolled")
Decisions = CALCULATE([Applications], NOT ISBLANK(fact_application[decision_on]))
Admit Rate = DIVIDE([Offers], [Decisions])
Yield = DIVIDE([Enrolled], [Offers])
Seats Filled = DIVIDE([Enrolled], SUM(dim_program[seats]) * DISTINCTCOUNT(fact_application[term_code]))
Median Days to Decision = MEDIAN(fact_application[days_to_decision])
Waiting on Documents =
    CALCULATE(DISTINCTCOUNT(fact_document[application_id]), fact_document[status] = "Requested", fact_application[status] = "Submitted")
```

## Pages

1. **Overview:** cards for Applications, Offers, Enrolled and Yield. Applications and Enrolled by term. Admit Rate and Yield by term. Slicers for term and level.
2. **Programs:** Seats Filled by program, and a table with Applications, Admit Rate, Yield and Median Days to Decision. Filtered to the three finished terms.
3. **Work queue:** applications by status and Waiting on Documents by document type. Filtered to the current term, Fall 2027.

The current term has no enrollments yet, so the rate charts leave it out.

![Programs page](images/powerbi-programs.png)

![Work queue page](images/powerbi-work-queue.png)

## Check

The measures were run in DAX query view and compared with the SQL views. All matched.

| Term | Applications | Offers | Enrolled | Decisions |
|---|---|---|---|---|
| Fall 2024 | 1,553 | 925 | 552 | 1,390 |
| Fall 2025 | 1,677 | 972 | 558 | 1,515 |
| Fall 2026 | 1,757 | 1,028 | 608 | 1,577 |
| Fall 2027 | 542 | 51 | 0 | 70 |
| Total | 5,529 | 2,976 | 1,718 | 4,552 |
