# JetBrains Air CLI · access check

We used Air CLI 3.2.0 to verify the signed-in AI access available for the development session and to monitor the included quota before and after the coding task. We ran `air --version`, `air status --json` and `air limit --json`. The [allowlisted fields](status.json) omit account, subscription and machine identifiers.

Air reported that AI was available and its local proxy was stopped. Junie ran directly in its own CLI. We made no agent configuration changes and used no Air proxy or IDE session to run or approve edits. The two tools report usage at different scopes. Only the completed request's cost is attributed to that request.

This folder documents the workflow. The application and tests never read it.
