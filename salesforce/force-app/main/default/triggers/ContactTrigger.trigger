trigger ContactTrigger on Contact (before insert, before update) {
    ApplicantAccount.fill(Trigger.new);
}
