/**
 * Keeps every student under one account. Salesforce shows a contact without an account only to its
 * owner and to administrators, so admissions staff could not open students that someone else created.
 */
public without sharing class ApplicantAccount {
    public static final String ACCOUNT_NAME = 'Applicants';

    public static Id getId() {
        List<Account> found = [SELECT Id FROM Account WHERE Name = :ACCOUNT_NAME ORDER BY CreatedDate LIMIT 1];
        if (!found.isEmpty()) return found[0].Id;
        Account home = new Account(Name = ACCOUNT_NAME);
        insert home;
        return home.Id;
    }

    /** For students loaded from the old files. Other contacts are left alone. */
    public static void fill(List<Contact> people) {
        List<Contact> missing = new List<Contact>();
        for (Contact person : people) {
            if (person.AccountId == null && person.Applicant_Id__c != null) missing.add(person);
        }
        if (missing.isEmpty()) return;
        Id home = getId();
        for (Contact person : missing) person.AccountId = home;
    }
}
