# Power BI report

`python -m reporting.build` writes four files to `reporting/powerbi/`. They hold no names, emails or birth dates.

## Model

Load the four files and set these relationships, all one-to-many with single-direction filters:

- `dim_program[program_code]` to `fact_application[program_code]`
- `dim_term[term_code]` to `fact_application[term_code]`
- `fact_application[application_id]` to `fact_document[application_id]`

Sort `dim_term[term]` by `dim_term[start_date]`.

## Measures

```dax
Applications = COUNTROWS(fact_application)
Offers = CALCULATE([Applications], fact_application[status] IN {"Admitted", "Enrolled"})
Enrolled = CALCULATE([Applications], fact_application[status] = "Enrolled")
Decisions = CALCULATE([Applications], NOT ISBLANK(fact_application[decision_on]))
Admit Rate = DIVIDE([Offers], [Decisions])
Yield = DIVIDE([Enrolled], [Offers])
Seats Filled = DIVIDE([Enrolled], SUM(dim_program[seats]) * DISTINCTCOUNT(fact_application[term_code]))
Median Days to Decision =
    MEDIANX(
        FILTER(fact_application, NOT ISBLANK(fact_application[decision_on])),
        DATEDIFF(fact_application[submitted_on], fact_application[decision_on], DAY)
    )
Waiting on Documents =
    CALCULATE(DISTINCTCOUNT(fact_document[application_id]), fact_document[status] = "Requested", fact_application[status] = "Submitted")
```

## Pages

1. **Overview:** cards for Applications, Offers, Enrolled and Yield. Clustered columns of Applications and Enrolled by term. Slicers for term and level.
2. **Programs:** bar chart of Seats Filled by program, and a table with Applications, Admit Rate, Yield and Median Days to Decision.
3. **Work queue:** Waiting on Documents by document type, and applications by status for the current term.

Check the totals against the SQL views before sharing. The current term has no enrollments yet, so leave it out when you compare yield.
