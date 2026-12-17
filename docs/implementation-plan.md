# Implementation plan

| Phase | Work | Done when |
|---|---|---|
| 1. Discover | Process maps, requirements | Each requirement has a test case |
| 2. Build | Objects, rules, roles, API, portal | Automated tests pass |
| 3. Move data | Clean the old files, load a sample, check counts | Every row is loaded, joined or listed in `rejects.csv` |
| 4. Test | UAT with each role, fix, test again | Sign-off in the UAT plan |
| 5. Train | 30 minutes per role, using their UAT cases | Each person has finished their cases alone |
| 6. Go live | Checklist below | First real application arrives |
| 7. Support | Daily check for two weeks | No High defects for two weeks |

## Go-live checklist

- [ ] Backup of the old files, stored read-only
- [ ] Contact duplicate rule off for the load, then on again
- [ ] Programs, terms, contacts, applications and documents loaded in that order
- [ ] Counts match `data/clean/report.json`
- [ ] Records in `check_by_hand.csv` reviewed
- [ ] Email deliverability set to All email
- [ ] Each user has one role, checked by signing in
- [ ] One test application sent through the portal, then deleted
- [ ] Old form switched off

**Going back:** the old form stays available for two weeks. Loaded records all have an External Id, so they can be found and removed in one step.

## Risks

| Risk | What we do |
|---|---|
| Two different people are joined | Joined records are listed in `matches.csv`. Twins and shared emails go to `check_by_hand.csv` and are never joined automatically. |
| Confirmation emails do not arrive | `Confirmation Sent On` stays empty when sending fails, so a list view can find them |
| Salesforce is down when a student applies | The portal shows a clear message and saves nothing halfway |
