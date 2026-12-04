---
description: Turn on runguard run recording for this repository (creates the .act/ ownership marker)
---
Enable runguard recording in the current project. runguard hooks only record when the project's act directory holds the runguard ownership marker; the hooks never create it themselves. Follow these steps in order and stop at the first problem.

1. **Check Python.** Run `python --version` with the shell tool. If it fails or reports a version below 3.8, tell the user that the runguard hooks need Python 3.8 or later on PATH, and stop.
2. **Find the directory.** The project root is the current working directory. The act directory is `.act` under the root, unless the user has set the `RUNGUARD_DIR` environment variable to another relative name (check it with the shell tool, for example `python -c "import os;print(os.environ.get('RUNGUARD_DIR') or '.act')"`). Use that name in the steps below.
3. **Check what is there. Never overwrite or delete anything.**
   - If the act directory does not exist, create it.
   - If `runguard.json` already exists inside it: read it. If it contains `"owner": "runguard"`, tell the user that runguard is already enabled and skip to step 5. Otherwise tell the user the directory belongs to something else and suggest setting `RUNGUARD_DIR` to another name, then stop.
   - If the directory exists with other files but no `runguard.json`, do not touch those files. Ask the user whether runguard may add its marker to this directory or whether they prefer another `RUNGUARD_DIR`, and continue only after they agree.
4. **Write the marker.** Create `runguard.json` in the act directory with exactly this content (put the current UTC time in ISO 8601 form in `createdAt`):

   ```json
   {"owner": "runguard", "schemaVersion": 1, "createdAt": "2026-01-01T00:00:00Z"}
   ```

5. **Ask about .gitignore.** Run records stay local and should not be committed. Ask the user whether to add the act directory (for example `.act/`) to the repository's `.gitignore`. Only edit `.gitignore` if they say yes; append one line and keep the rest of the file unchanged.
6. **Report.** Tell the user in one or two lines, in the user's language: where the marker is, that recording starts with the next tool call (the session line appears at the next session start), that `RUNGUARD=off` turns all runguard hooks off and `RUNGUARD_GATE=off` turns off only the shell safety gate (both take effect after restarting the session), and that deleting `runguard.json` turns recording off again.
