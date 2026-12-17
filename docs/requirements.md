# Requirements

Each requirement points to what builds it, the automated test and the UAT case.

| ID | Requirement | Built in | Automated test | UAT |
|---|---|---|---|---|
| R1 | A student can apply online | `portal/app.py`, `ApplicationRestResource` | `test_application_gets_reference_checklist_and_email`, `restEndpointReturnsTheRightCodes` | 01, 02 |
| R2 | The student gets a confirmation email with a reference number | `ApplicationIntakeService` | `test_application_gets_reference_checklist_and_email` (local copy) | 03 |
| R3 | The student can check status with reference and email, and nobody else's | `findStatus` | `test_status_needs_the_matching_email`, `restEndpointReturnsTheRightCodes` | 04, 05 |
| R4 | The same application cannot be entered twice | `Application_Key__c` | `sameApplicationTwiceIsRefused` | 06 |
| R5 | A look-alike person is flagged and not merged | `ApplicationIntakeService` | `sameNameAndBirthDateIsFlaggedNotMerged` | 07 |
| R6 | When the last document arrives, the application moves to review and a task is created | `ApplicationDocumentTriggerHandler` | `lastDocumentMovesApplicationToReviewAndCreatesTask` | 08, 09 |
| R7 | Steps cannot be skipped | `ApplicationRules` | `missingDocumentsAndSkippedStepsAreBlocked` | 10 |
| R8 | Only managers record decisions | `Make_Admission_Decision` | `managerCanDecideAndCounselorCannot` | 11, 12 |
| R9 | Analysts can read but not change | `Enrollment_Analyst` permission set | `everyRoleCanOpenStudentsFromThePortalAndTheOldFiles` (reading only) | 13 |
| R10 | Closed terms take no applications | `findOpenTerm` | `badInputIsRefused` | 14 |
| R11 | Old records are loaded once, with every row accounted for | `etl/clean.py` | `test_every_row_is_accounted_for` | 15, 16 |
| R12 | Reports show the funnel, seats filled, days to decision and missing documents | `reporting/`, Salesforce reports | `test_reports_agree_with_the_data` | 17, 18 |

## Left out of this version

- File uploads. Staff mark documents as received.
- Reapplying to the same program and term after withdrawing. The unique key blocks it, so staff reopen the case by hand.
- Application fees.
