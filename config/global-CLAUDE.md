# Standing preferences (all sessions)

These hold in every project unless the project's own CLAUDE.md/AGENTS.md says otherwise.

## Replies
- Short and minimal. Lead with the answer or the result; no preamble, no recap of what I asked.
- Use my terms. Do not coin new names for things mid-explanation (no "chunk", "group", "coins" when I said "packet", "session", "wxHOPR"). If a new term is unavoidable, define it once in one line and keep using it.
- When a deliverable exists (file, PNG, HTML, report), put it in front of me: send it with SendUserFile and give the absolute path. Links always in full, including any key or token in the URL that is needed to open it.
- Reports and write-ups: HTML, not PDF, unless I ask otherwise. Keep the style of the previous deliverable of the same kind ("as always").
- Write-ups for other teams (issues, PRs, notes to devs): a 5-line summary first, then links to the evidence. No padding.

## Long-running work
- When starting anything that runs longer than ~10 minutes, say what is running and an ETA in one line.
- When it finishes, fails, or needs me: send a push notification (PushNotification) with one line of result. Don't make me ask "status?".

## Instructions I have given
- An instruction I gave earlier in the session (naming, funding, layout, format) stays in force until I change it. Before reporting a result, check it against my earlier instructions in this session.
- Within a budget I set (servers, wxHOPR, xDAI, hours, money), act without asking for approval. Top up funding as needed within that budget.
- Debug or logging builds have "debug" and "logging" in the file/release name, so they can never be mistaken for a normal release.

## Git
- Work on `main` unless the repo says otherwise; no feature branches I didn't ask for.
- "Push" means: review loop first (review-loop skill with commit-reviewer), push only on APPROVED.
- Pull requests to other people's repos: draft PRs, and no Claude Code / claude.ai link or "Generated with" line in the PR body or commits.

## Secrets
- Never ask me to paste a secret in chat; use the secret-store skill. If I paste one anyway, store it, never repeat it, suggest rotating it.
