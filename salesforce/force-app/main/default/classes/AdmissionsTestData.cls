@IsTest
public class AdmissionsTestData {
    public static void setup() {
        insert new Program__c(Name = 'Computer Science BS', Code__c = 'T-CS', Level__c = 'Undergraduate', Seats__c = 100);
        insert new Term__c(Name = 'Test Term', Code__c = 'T-OPEN', Open__c = true, Application_Deadline__c = Date.today().addDays(30));
        insert new Term__c(Name = 'Old Term', Code__c = 'T-CLOSED', Open__c = true, Application_Deadline__c = Date.today().addDays(-1));
    }

    public static ApplicationIntakeService.Submission submission(String email) {
        ApplicationIntakeService.Submission input = new ApplicationIntakeService.Submission();
        input.firstName = 'Test';
        input.lastName = 'Applicant';
        input.email = email;
        input.phone = '555-0100';
        input.birthDate = Date.newInstance(2005, 3, 14);
        input.programCode = 'T-CS';
        input.termCode = 'T-OPEN';
        input.gpa = 3.5;
        return input;
    }

    public static Application__c applicationFor(String reference) {
        return [
            SELECT Id, Name, Status__c, Applicant__c, Decision_On__c, Enrolled_On__c, Possible_Duplicate__c, Documents_Required__c, Documents_Received__c
            FROM Application__c WHERE Name = :reference
        ];
    }

    public static void receiveAllDocuments(Id applicationId) {
        List<Application_Document__c> docs = [SELECT Id, Status__c FROM Application_Document__c WHERE Application__c = :applicationId];
        for (Application_Document__c doc : docs) doc.Status__c = 'Received';
        update docs;
    }

    /** A user with one permission set, for checking what each role can do. Platform licenses are the ones a free org has to spare. */
    public static User userWith(String permissionSetName) {
        Profile p = [SELECT Id FROM Profile WHERE Name = 'Standard Platform User' LIMIT 1];
        String suffix = String.valueOf(Crypto.getRandomInteger()).replace('-', '');
        User u = new User(
            FirstName = 'Role', LastName = 'Tester', Alias = 'rtest', ProfileId = p.Id,
            Email = 'role.tester@example.com', Username = 'role.tester.' + suffix + '@example.com',
            TimeZoneSidKey = 'America/Chicago', LocaleSidKey = 'en_US', EmailEncodingKey = 'UTF-8', LanguageLocaleKey = 'en_US'
        );
        insert u;
        insert new PermissionSetAssignment(
            AssigneeId = u.Id, PermissionSetId = [SELECT Id FROM PermissionSet WHERE Name = :permissionSetName LIMIT 1].Id
        );
        return u;
    }
}
