trigger ApplicationDocumentTrigger on Application_Document__c (before insert, before update, after insert, after update) {
    if (Trigger.isBefore) ApplicationDocumentTriggerHandler.setReceivedDate(Trigger.new);
    if (Trigger.isAfter) ApplicationDocumentTriggerHandler.advanceCompleteApplications(Trigger.new);
}
