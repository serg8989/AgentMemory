# Dashboard checks

Point `AGENTMEMORY_HOME` at a new temporary directory before starting the UI.

- Start with **Try demo**. Verify the five sample entries appear.
- Clear the selection, include one decision and compare the downloaded file with the preview.
- Create a second project. Verify the preview contains no entries from the demo.
- Save a task containing literal HTML tags and non-Latin text. Confirm the tags appear as text.
- Edit the task, search for it, complete it and verify it leaves the preview.
- Reopen it, reload the page and check that the edit persisted.
- Delete the task. Switch language and verify the controls fit a narrow viewport.
- Stop the server and launch it again. The previous private URL should no longer work.
