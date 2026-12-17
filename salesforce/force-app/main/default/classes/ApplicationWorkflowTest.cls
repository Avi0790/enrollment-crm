@IsTest
private class ApplicationWorkflowTest {
    @TestSetup
    static void setup() {
        AdmissionsTestData.setup();
    }

    private static Application__c newApplication() {
        return AdmissionsTestData.applicationFor(ApplicationIntakeService.submit(AdmissionsTestData.submission('flow@example.com')).reference);
    }

    private static String tryMove(Application__c app, String status) {
        Database.SaveResult result = Database.update(new Application__c(Id = app.Id, Status__c = status), false);
        return result.isSuccess() ? null : result.getErrors()[0].getMessage();
    }

    @IsTest
    static void lastDocumentMovesApplicationToReviewAndCreatesTask() {
        Application__c app = newApplication();
        Application_Document__c oneDoc = [SELECT Id FROM Application_Document__c WHERE Application__c = :app.Id LIMIT 1];
        update new Application_Document__c(Id = oneDoc.Id, Status__c = 'Waived');
        Assert.areEqual('Submitted', AdmissionsTestData.applicationFor(app.Name).Status__c);

        AdmissionsTestData.receiveAllDocuments(app.Id);
        Assert.areEqual('Ready for Review', AdmissionsTestData.applicationFor(app.Name).Status__c);
        Assert.areEqual(1, [SELECT COUNT() FROM Task WHERE WhatId = :app.Id AND Subject LIKE 'Review application%']);
    }

    @IsTest
    static void missingDocumentsAndSkippedStepsAreBlocked() {
        Application__c app = newApplication();
        Assert.isTrue(tryMove(app, 'Ready for Review').contains('documents'));
        Assert.isTrue(tryMove(app, 'Admitted').contains('cannot move'));
    }

    @IsTest
    static void managerCanDecideAndCounselorCannot() {
        User counselor = AdmissionsTestData.userWith('Admissions_Counselor');
        User manager = AdmissionsTestData.userWith('Admissions_Manager');
        System.runAs(new User(Id = UserInfo.getUserId())) {
            Application__c app = newApplication();
            AdmissionsTestData.receiveAllDocuments(app.Id);

            System.runAs(counselor) {
                Assert.isNull(tryMove(app, 'Under Review'));
                Assert.isTrue(tryMove(app, 'Admitted').contains('manager'));
            }
            System.runAs(manager) {
                Assert.isNull(tryMove(app, 'Admitted'));
                Assert.isNull(tryMove(app, 'Enrolled'));
            }
            app = AdmissionsTestData.applicationFor(app.Name);
            Assert.areEqual(Date.today(), app.Decision_On__c);
            Assert.areEqual(Date.today(), app.Enrolled_On__c);
        }
    }

    @IsTest
    static void everyRoleCanOpenStudentsFromThePortalAndTheOldFiles() {
        List<User> staff = new List<User>{
            AdmissionsTestData.userWith('Admissions_Counselor'),
            AdmissionsTestData.userWith('Admissions_Manager'),
            AdmissionsTestData.userWith('Enrollment_Analyst')
        };
        System.runAs(new User(Id = UserInfo.getUserId())) {
            newApplication();
            insert new Contact(FirstName = 'Old', LastName = 'Record', Email = 'old@example.com', Applicant_Id__c = 'T-1');
            for (User person : staff) {
                System.runAs(person) {
                    Assert.areEqual(2, [
                        SELECT Id FROM Contact WHERE Email IN ('flow@example.com', 'old@example.com') WITH USER_MODE
                    ].size(), person.LastName + ' should see both students');
                }
            }
        }
    }

    @IsTest
    static void twoHundredApplicationsAtOnce() {
        Program__c program = [SELECT Id FROM Program__c LIMIT 1];
        Term__c term = [SELECT Id FROM Term__c WHERE Code__c = 'T-OPEN'];
        List<Contact> people = new List<Contact>();
        for (Integer i = 0; i < 200; i++) people.add(new Contact(FirstName = 'Bulk', LastName = 'Person' + i, Email = 'bulk' + i + '@example.com'));
        // allowSave: an org's own duplicate rules should not decide whether this test passes
        Database.DMLOptions options = new Database.DMLOptions();
        options.DuplicateRuleHeader.allowSave = true;
        Database.insert(people, options);
        List<Application__c> apps = new List<Application__c>();
        for (Contact person : people) {
            apps.add(new Application__c(Applicant__c = person.Id, Program__c = program.Id, Term__c = term.Id, Status__c = 'Submitted', Source__c = 'Legacy Import'));
        }
        insert apps;
        List<Application_Document__c> docs = new List<Application_Document__c>();
        for (Application__c app : apps) {
            for (String type : ApplicationRules.REQUIRED_DOCUMENTS) {
                docs.add(new Application_Document__c(Application__c = app.Id, Type__c = type, Status__c = 'Received'));
            }
        }
        Test.startTest();
        insert docs;
        Test.stopTest();
        Assert.areEqual(200, [SELECT COUNT() FROM Application__c WHERE Status__c = 'Ready for Review']);
    }
}
