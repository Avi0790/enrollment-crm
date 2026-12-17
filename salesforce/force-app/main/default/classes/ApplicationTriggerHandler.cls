public with sharing class ApplicationTriggerHandler {
    /** One application per person, program and term. The field is unique, so the database enforces it. */
    public static void setKeys(List<Application__c> applications) {
        for (Application__c app : applications) {
            app.Application_Key__c = app.Applicant__c + '|' + app.Program__c + '|' + app.Term__c;
        }
    }

    public static void checkStatusChanges(List<Application__c> applications, Map<Id, Application__c> oldMap) {
        List<Application__c> changed = new List<Application__c>();
        Set<Id> needDocuments = new Set<Id>();
        for (Application__c app : applications) {
            if (app.Status__c == oldMap.get(app.Id).Status__c) continue;
            changed.add(app);
            if (app.Status__c == ApplicationRules.READY || ApplicationRules.DECISIONS.contains(app.Status__c)) {
                needDocuments.add(app.Id);
            }
        }
        if (changed.isEmpty()) return;

        Set<Id> incomplete = withMissingDocuments(needDocuments);
        Boolean mayDecide = FeatureManagement.checkPermission('Make_Admission_Decision');

        for (Application__c app : changed) {
            String before = oldMap.get(app.Id).Status__c;
            if (!ApplicationRules.canMove(before, app.Status__c)) {
                app.addError('An application cannot move from ' + before + ' to ' + app.Status__c + '.');
            } else if (incomplete.contains(app.Id)) {
                app.addError('Some required documents are still missing.');
            } else if (ApplicationRules.DECISIONS.contains(app.Status__c)) {
                if (!mayDecide) app.addError('Only an admissions manager can record a decision.');
                if (app.Decision_On__c == null) app.Decision_On__c = Date.today();
            } else if (app.Status__c == ApplicationRules.ENROLLED && app.Enrolled_On__c == null) {
                app.Enrolled_On__c = Date.today();
            }
        }
    }

    public static void createReviewTasks(List<Application__c> applications, Map<Id, Application__c> oldMap) {
        List<Task> tasks = new List<Task>();
        for (Application__c app : applications) {
            if (app.Status__c == ApplicationRules.READY && oldMap.get(app.Id).Status__c != ApplicationRules.READY) {
                tasks.add(new Task(
                    Subject = 'Review application ' + app.Name,
                    WhatId = app.Id,
                    OwnerId = app.OwnerId,
                    ActivityDate = Date.today().addDays(5),
                    Priority = 'Normal',
                    Status = 'Not Started'
                ));
            }
        }
        insert tasks;
    }

    /** Applications with no checklist yet, or with any document not received or waived. */
    private static Set<Id> withMissingDocuments(Set<Id> applicationIds) {
        Set<Id> missing = new Set<Id>(applicationIds);
        if (applicationIds.isEmpty()) return missing;
        Set<Id> open = new Set<Id>();
        for (Application_Document__c doc : [
            SELECT Application__c, Status__c FROM Application_Document__c WHERE Application__c IN :applicationIds
        ]) {
            missing.remove(doc.Application__c);
            if (!ApplicationRules.DOCUMENT_DONE.contains(doc.Status__c)) open.add(doc.Application__c);
        }
        missing.addAll(open);
        return missing;
    }
}
