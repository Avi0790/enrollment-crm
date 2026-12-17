trigger ApplicationTrigger on Application__c (before insert, before update, after update) {
    if (Trigger.isBefore && Trigger.isInsert) ApplicationTriggerHandler.setKeys(Trigger.new);
    if (Trigger.isBefore && Trigger.isUpdate) {
        ApplicationTriggerHandler.setKeys(Trigger.new);
        ApplicationTriggerHandler.checkStatusChanges(Trigger.new, Trigger.oldMap);
    }
    if (Trigger.isAfter && Trigger.isUpdate) ApplicationTriggerHandler.createReviewTasks(Trigger.new, Trigger.oldMap);
}
