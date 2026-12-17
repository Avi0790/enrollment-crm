/** The admissions process in one place: statuses, allowed moves and required documents. */
public with sharing class ApplicationRules {
    public static final String SUBMITTED = 'Submitted';
    public static final String READY = 'Ready for Review';
    public static final String UNDER_REVIEW = 'Under Review';
    public static final String WAITLISTED = 'Waitlisted';
    public static final String ADMITTED = 'Admitted';
    public static final String DENIED = 'Denied';
    public static final String ENROLLED = 'Enrolled';
    public static final String WITHDRAWN = 'Withdrawn';

    public static final Set<String> DECISIONS = new Set<String>{ WAITLISTED, ADMITTED, DENIED };
    public static final Set<String> DOCUMENT_DONE = new Set<String>{ 'Received', 'Waived' };
    public static final List<String> REQUIRED_DOCUMENTS = new List<String>{
        'Transcript', 'Personal Statement', 'Recommendation Letter'
    };

    private static final Map<String, Set<String>> NEXT = new Map<String, Set<String>>{
        SUBMITTED => new Set<String>{ READY, WITHDRAWN },
        READY => new Set<String>{ UNDER_REVIEW, WITHDRAWN },
        UNDER_REVIEW => new Set<String>{ WAITLISTED, ADMITTED, DENIED, WITHDRAWN },
        WAITLISTED => new Set<String>{ ADMITTED, DENIED, WITHDRAWN },
        ADMITTED => new Set<String>{ ENROLLED, WITHDRAWN },
        DENIED => new Set<String>(),
        ENROLLED => new Set<String>{ WITHDRAWN },
        WITHDRAWN => new Set<String>()
    };

    public static Boolean canMove(String fromStatus, String toStatus) {
        return NEXT.containsKey(fromStatus) && NEXT.get(fromStatus).contains(toStatus);
    }
}
