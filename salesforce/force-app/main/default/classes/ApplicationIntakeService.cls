/**
 * Takes applications from the portal and answers status questions.
 * Runs without sharing on purpose: the portal user must find an existing applicant even when
 * someone else owns the record, or duplicates would slip through. Callers only get back
 * the few fields in StatusResult.
 */
public without sharing class ApplicationIntakeService {
    public class IntakeException extends Exception {}
    public class DuplicateApplicationException extends Exception {}

    public class Submission {
        public String firstName;
        public String lastName;
        public String email;
        public String phone;
        public Date birthDate;
        public String programCode;
        public String termCode;
        public Decimal gpa;
    }

    public class DocumentStatus {
        public String type;
        public String status;
    }

    public class StatusResult {
        public String reference;
        public String program;
        public String term;
        public String status;
        public Date submittedOn;
        public List<DocumentStatus> documents = new List<DocumentStatus>();
    }

    public static StatusResult submit(Submission input) {
        checkRequired(input);
        Program__c program = findProgram(input.programCode);
        Term__c term = findOpenTerm(input.termCode);
        String email = input.email.trim().toLowerCase();

        Savepoint start = Database.setSavepoint();
        Application__c app;
        Contact applicant;
        try {
            // Same email means the same person. Same name and birth date with another email might be,
            // so that one is only flagged for staff to check.
            List<Contact> sameEmail = [SELECT Id, LastName, Birthdate FROM Contact WHERE Email = :email ORDER BY CreatedDate LIMIT 1];
            Boolean possibleDuplicate = false;
            if (sameEmail.isEmpty()) {
                String lastName = input.lastName.trim();
                possibleDuplicate = ![
                    SELECT Id FROM Contact WHERE LastName = :lastName AND Birthdate = :input.birthDate LIMIT 1
                ].isEmpty();
                applicant = new Contact(
                    FirstName = input.firstName.trim(), LastName = lastName, Email = email,
                    Phone = input.phone, Birthdate = input.birthDate, AccountId = ApplicantAccount.getId()
                );
                // Salesforce's standard duplicate rule would reject a look-alike outright. We flag it instead.
                Database.DMLOptions options = new Database.DMLOptions();
                options.DuplicateRuleHeader.allowSave = true;
                options.optAllOrNone = true;
                Database.insert(applicant, options);
            } else {
                applicant = sameEmail[0];
                // A shared family email: keep the link but ask staff to check it.
                possibleDuplicate = applicant.Birthdate != null && applicant.Birthdate != input.birthDate;
            }

            app = new Application__c(
                Applicant__c = applicant.Id, Program__c = program.Id, Term__c = term.Id,
                Status__c = ApplicationRules.SUBMITTED, Source__c = 'Web Portal', GPA__c = input.gpa,
                Submitted_On__c = Date.today(), Possible_Duplicate__c = possibleDuplicate
            );
            if (program.Counselor__c != null) app.OwnerId = program.Counselor__c;
            insert app;

            List<Application_Document__c> checklist = new List<Application_Document__c>();
            for (String type : ApplicationRules.REQUIRED_DOCUMENTS) {
                checklist.add(new Application_Document__c(Application__c = app.Id, Type__c = type, Status__c = 'Requested'));
            }
            insert checklist;
        } catch (DmlException e) {
            Database.rollback(start);
            if (e.getDmlType(0) == StatusCode.DUPLICATE_VALUE) {
                throw new DuplicateApplicationException('You have already applied to this program for this term.');
            }
            throw e;
        }

        app = load(app.Id);
        sendConfirmation(app);
        return toResult(app);
    }

    /** Returns null when the reference and email do not belong together. */
    public static StatusResult findStatus(String reference, String email) {
        if (String.isBlank(reference) || String.isBlank(email)) return null;
        String cleanEmail = email.trim().toLowerCase();
        String cleanReference = reference.trim().toUpperCase();
        List<Application__c> found = [
            SELECT Id FROM Application__c WHERE Name = :cleanReference AND Applicant__r.Email = :cleanEmail LIMIT 1
        ];
        return found.isEmpty() ? null : toResult(load(found[0].Id));
    }

    private static void checkRequired(Submission input) {
        if (input == null || String.isBlank(input.firstName) || String.isBlank(input.lastName)
            || String.isBlank(input.email) || input.birthDate == null) {
            throw new IntakeException('First name, last name, email and birth date are required.');
        }
        if (input.gpa != null && (input.gpa < 0 || input.gpa > 4)) {
            throw new IntakeException('GPA must be between 0.00 and 4.00.');
        }
    }

    private static Program__c findProgram(String code) {
        List<Program__c> found = [SELECT Id, Counselor__c FROM Program__c WHERE Code__c = :code AND Code__c != null LIMIT 1];
        if (found.isEmpty()) throw new IntakeException('Unknown program.');
        return found[0];
    }

    private static Term__c findOpenTerm(String code) {
        List<Term__c> found = [
            SELECT Id FROM Term__c
            WHERE Code__c = :code AND Code__c != null AND Open__c = TRUE
            AND (Application_Deadline__c = NULL OR Application_Deadline__c >= TODAY) LIMIT 1
        ];
        if (found.isEmpty()) throw new IntakeException('This term is not open for applications.');
        return found[0];
    }

    private static Application__c load(Id applicationId) {
        return [
            SELECT Id, Name, Status__c, Submitted_On__c, Applicant__c, Applicant__r.FirstName, Program__r.Name, Term__r.Name,
                (SELECT Type__c, Status__c FROM Documents__r ORDER BY Type__c)
            FROM Application__c WHERE Id = :applicationId
        ];
    }

    /** A mail problem must not lose the application, so it is logged and the date stays empty. */
    private static void sendConfirmation(Application__c app) {
        Messaging.SingleEmailMessage mail = new Messaging.SingleEmailMessage();
        mail.setTargetObjectId(app.Applicant__c);
        mail.setSaveAsActivity(true);
        mail.setSubject('We received your application (' + app.Name + ')');
        mail.setPlainTextBody(
            'Hi ' + app.Applicant__r.FirstName + ',\n\nWe received your application to ' + app.Program__r.Name
            + ' for ' + app.Term__r.Name + '.\nYour reference number is ' + app.Name + '.\n\nWe still need: '
            + String.join(ApplicationRules.REQUIRED_DOCUMENTS, ', ')
            + '.\nUse your reference number and email to check your status at any time.\n\nAdmissions Office'
        );
        try {
            List<Messaging.SendEmailResult> sent = Messaging.sendEmail(new List<Messaging.SingleEmailMessage>{ mail }, false);
            if (sent[0].isSuccess()) {
                update new Application__c(Id = app.Id, Confirmation_Sent_On__c = Datetime.now());
            } else {
                System.debug(LoggingLevel.ERROR, 'Confirmation not sent for ' + app.Name + ': ' + sent[0].getErrors());
            }
        } catch (Exception e) {
            System.debug(LoggingLevel.ERROR, 'Confirmation not sent for ' + app.Name + ': ' + e.getMessage());
        }
    }

    private static StatusResult toResult(Application__c app) {
        StatusResult result = new StatusResult();
        result.reference = app.Name;
        result.program = app.Program__r.Name;
        result.term = app.Term__r.Name;
        result.status = app.Status__c;
        result.submittedOn = app.Submitted_On__c;
        for (Application_Document__c doc : app.Documents__r) {
            DocumentStatus item = new DocumentStatus();
            item.type = doc.Type__c;
            item.status = doc.Status__c;
            result.documents.add(item);
        }
        return result;
    }
}
