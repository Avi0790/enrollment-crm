@IsTest
private class ApplicationIntakeTest {
    @TestSetup
    static void setup() {
        AdmissionsTestData.setup();
    }

    @IsTest
    static void submitCreatesApplicantApplicationAndChecklist() {
        ApplicationIntakeService.StatusResult result = ApplicationIntakeService.submit(AdmissionsTestData.submission('New.Person@Example.com'));
        Application__c app = AdmissionsTestData.applicationFor(result.reference);
        Assert.areEqual('Submitted', app.Status__c);
        Assert.areEqual(3, app.Documents_Required__c);
        Assert.areEqual(0, app.Documents_Received__c);
        Assert.isFalse(app.Possible_Duplicate__c);
        Assert.areEqual(1, [SELECT COUNT() FROM Contact WHERE Email = 'new.person@example.com']);
    }

    @IsTest
    static void sameApplicationTwiceIsRefused() {
        ApplicationIntakeService.submit(AdmissionsTestData.submission('a@example.com'));
        try {
            ApplicationIntakeService.submit(AdmissionsTestData.submission('A@example.com'));
            Assert.fail('The second application should be refused');
        } catch (ApplicationIntakeService.DuplicateApplicationException e) {
            Assert.isTrue(e.getMessage().contains('already applied'));
        }
        Assert.areEqual(1, [SELECT COUNT() FROM Application__c]);
        Assert.areEqual(1, [SELECT COUNT() FROM Contact WHERE Email = 'a@example.com']);
    }

    @IsTest
    static void sameNameAndBirthDateIsFlaggedNotMerged() {
        ApplicationIntakeService.submit(AdmissionsTestData.submission('a@example.com'));
        ApplicationIntakeService.StatusResult second = ApplicationIntakeService.submit(AdmissionsTestData.submission('b@example.com'));
        Assert.isTrue(AdmissionsTestData.applicationFor(second.reference).Possible_Duplicate__c);
        Assert.areEqual(2, [SELECT COUNT() FROM Contact WHERE LastName = 'Applicant']);
    }

    @IsTest
    static void badInputIsRefused() {
        ApplicationIntakeService.Submission closed = AdmissionsTestData.submission('a@example.com');
        closed.termCode = 'T-CLOSED';
        ApplicationIntakeService.Submission unknown = AdmissionsTestData.submission('a@example.com');
        unknown.programCode = null;
        ApplicationIntakeService.Submission highGpa = AdmissionsTestData.submission('a@example.com');
        highGpa.gpa = 4.5;
        ApplicationIntakeService.Submission noName = AdmissionsTestData.submission('a@example.com');
        noName.lastName = ' ';
        for (ApplicationIntakeService.Submission input : new List<ApplicationIntakeService.Submission>{ closed, unknown, highGpa, noName }) {
            try {
                ApplicationIntakeService.submit(input);
                Assert.fail('Should be refused');
            } catch (ApplicationIntakeService.IntakeException e) {
                Assert.isNotNull(e.getMessage());
            }
        }
        Assert.areEqual(0, [SELECT COUNT() FROM Application__c]);
    }

    private static Integer call(String method, String uri, String body, String email) {
        RestContext.request = new RestRequest();
        RestContext.response = new RestResponse();
        RestContext.request.httpMethod = method;
        RestContext.request.requestURI = uri;
        if (body != null) RestContext.request.requestBody = Blob.valueOf(body);
        if (email != null) RestContext.request.addHeader('x-applicant-email', email);
        if (method == 'POST') ApplicationRestResource.submit();
        else ApplicationRestResource.status();
        return RestContext.response.statusCode;
    }

    @IsTest
    static void restEndpointReturnsTheRightCodes() {
        String base = '/admissions/v1/applications';
        String body = JSON.serialize(AdmissionsTestData.submission('rest@example.com'));
        Assert.areEqual(201, call('POST', base, body, null));
        Map<String, Object> created = (Map<String, Object>) JSON.deserializeUntyped(RestContext.response.responseBody.toString());
        String reference = (String) created.get('reference');

        Assert.areEqual(409, call('POST', base, body, null));
        Assert.areEqual(400, call('POST', base, 'not json', null));
        Assert.areEqual(400, call('POST', base, '{}', null));
        Assert.areEqual(200, call('GET', base + '/' + reference, null, 'REST@example.com'));
        Assert.areEqual(404, call('GET', base + '/' + reference, null, 'someone.else@example.com'));
        Assert.areEqual(404, call('GET', base + '/' + reference, null, null));
    }
}
