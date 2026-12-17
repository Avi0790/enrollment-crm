# Process maps

The "before" map is an assumed manual process, typical of an office working from a shared inbox and spreadsheets. It was not observed at a real school.

## Before

```mermaid
flowchart TD
    A[Student emails a PDF application] --> B[Clerk types it into a spreadsheet]
    B --> C{Already in the spreadsheet?}
    C -->|Clerk does not notice| D[Second row for the same person]
    C -->|No| E[One row]
    D --> F[Documents arrive by email]
    E --> F
    F --> G[Clerk matches each file to a row by hand]
    G --> H{All documents in?}
    H -->|No| I[Student calls to ask for status]
    I --> G
    H -->|Yes| J[Clerk emails a reviewer]
    J --> K[Reviewer decides by email]
    K --> L[Clerk updates the spreadsheet]
```

## After

```mermaid
flowchart TD
    subgraph Applicant
        A[Fills in the web form] 
        S[Checks status online]
    end
    subgraph System
        B{Same person, program and term?}
        C[Refuse with a clear message]
        D[Create applicant, application and document checklist]
        E[Send confirmation with reference number]
        F{Looks like another person on file?}
        G[Flag as possible duplicate]
        M{Last document in?}
        N[Move to Ready for Review and create a task]
    end
    subgraph Counselor
        H[Checks flagged records]
        I[Marks documents received]
        O[Starts the review]
    end
    subgraph Manager
        P[Admits, waitlists or denies]
    end
    A --> B
    B -->|Yes| C
    B -->|No| D --> E --> S
    D --> F -->|Yes| G --> H
    D --> I --> M -->|Yes| N --> O --> P
    M -->|No| I
```

## What changed and why

| Step | Before | After | Rule in the system |
|---|---|---|---|
| Data entry | Typed by a clerk | Typed once by the student | Web form checks, GPA and date validation rules |
| Repeat applications | Found by luck | Refused | Unique Application Key |
| Look-alike people | Found by luck | Flagged for a person to check | `ApplicationIntakeService` |
| Document tracking | Matched by hand | Checklist on each application | `Application_Document__c` |
| Handoff to review | An email | Automatic, with a task due in 5 days | `ApplicationDocumentTriggerHandler` |
| Decisions | Anyone with the spreadsheet | Managers only | `Make_Admission_Decision` permission |
| Status questions | Phone calls | Status page | REST `GET` endpoint |

## Application statuses

```mermaid
stateDiagram-v2
    [*] --> Submitted
    Submitted --> Ready: last document received
    Ready --> Review: counselor starts
    Review --> Admitted: manager
    Review --> Waitlisted: manager
    Review --> Denied: manager
    Waitlisted --> Admitted: manager
    Waitlisted --> Denied: manager
    Admitted --> Enrolled
    Denied --> [*]
    Enrolled --> [*]
    state "Ready for Review" as Ready
    state "Under Review" as Review
```

An application can be withdrawn from any status except Denied. Any other move is refused.
