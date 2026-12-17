// Triggers for automatic repo synchronization
function initTriggers() {
  // Remove existing trigger for syncRepoData (if any)
  var existing = ScriptApp.getProjectTriggers();
  for (var i = 0; i < existing.length; i++) {
    if (existing[i].getHandlerFunction() === 'syncRepoData') {
      ScriptApp.deleteTrigger(existing[i]);
    }
  }
  // Create a time‑driven trigger to run syncRepoData every hour
  ScriptApp.newTrigger('syncRepoData')
    .timeBased()
    .everyHours(1)
    .create();
  // Optional: you can also run on open to ensure menu is refreshed
  return 'Triggers initialized: syncRepoData will run hourly.';
}

// Optional manual trigger to force immediate sync
function manualSync() {
  return syncRepoData();
}
