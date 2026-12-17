public with sharing class ApplicationDocumentTriggerHandler {
    public static void setReceivedDate(List<Application_Document__c> documents) {
        for (Application_Document__c doc : documents) {
            if (doc.Status__c == 'Received' && doc.Received_On__c == null) doc.Received_On__c = Date.today();
        }
    }

    /** When the last document arrives, move the application to Ready for Review. */
    public static void advanceCompleteApplications(List<Application_Document__c> documents) {
        Set<Id> applicationIds = new Set<Id>();
        for (Application_Document__c doc : documents) {
            if (ApplicationRules.DOCUMENT_DONE.contains(doc.Status__c)) applicationIds.add(doc.Application__c);
        }
        if (applicationIds.isEmpty()) return;

        List<Application__c> ready = new List<Application__c>();
        for (Application__c app : [
            SELECT Id, (SELECT Type__c, Status__c FROM Documents__r)
            FROM Application__c
            WHERE Id IN :applicationIds AND Status__c = :ApplicationRules.SUBMITTED
        ]) {
            Set<String> done = new Set<String>();
            Boolean open = false;
            for (Application_Document__c doc : app.Documents__r) {
                if (ApplicationRules.DOCUMENT_DONE.contains(doc.Status__c)) done.add(doc.Type__c);
                else open = true;
            }
            if (!open && done.containsAll(ApplicationRules.REQUIRED_DOCUMENTS)) {
                ready.add(new Application__c(Id = app.Id, Status__c = ApplicationRules.READY));
            }
        }
        update ready;
    }
}
