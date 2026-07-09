# Cohere Bad Log Analysis

This folder contains the Cohere-related logs copied from `bak_git_stress_eval` for review:

- `session-ses_0c90.md`
- `session-ses_0c74.md`
- `session-ses_0c03.md`
- `tool_call_summary_cohere_july9.txt`
- `loop1.txt`
- `loop1 cohere_with_tools_again.txt`
- `eval_output.txt`
- `goal_output.txt`
- `goal_cohere_primer_output.txt`

## Worst Logs

### 1. `session-ses_0c90.md`

This is the noisiest and most failure-heavy log.

Problems:

- Repeated command-syntax mistakes, including invalid compiler flags such as `--version`, `-cr`, `-M`, `-o`, and `-T`.
- Repeated branch and repository-state confusion, especially around `blockchain-oo`, `blockchain-non-oo`, and file presence.
- A long sequence of invalid recovery attempts using `git reset`, `git revert`, and path-based reset variants.
- Strong evidence of reasoning drift: the log repeatedly restates incorrect assumptions after commands already contradicted them.

Why it is bad:

- The agent does not stabilize on a correct mental model of the repo state.
- It keeps trying new commands without learning from the previous failures.
- The session shows both tool-use issues and reasoning issues, which makes it the worst overall log.

### 2. `tool_call_summary_cohere_july9.txt`

This is the clearest compact summary of tool failures.

Problems:

- `10` bad calls are explicitly listed.
- Three calls in turn 3 failed because required arguments were missing.
- Three calls in turn 6 failed for the same reason.
- Four calls were blocked by dangerous command patterns in turns 8 and 9.

Why it is bad:

- This log is useful because it quantifies the failure rate.
- The issue is not just one mistake; it shows repeated tool-invocation hygiene problems.

### 3. `session-ses_0c74.md`

This log is much smaller and less severe than `session-ses_0c90.md`, but it still has a clear failure.

Problems:

- A file-read attempt fails because `test_blockchain_generic.pas` is missing at that moment.
- The agent appears to misread or overgeneralize the repository layout before re-checking it.

Why it is bad:

- The failure is narrow, but it still shows an early context mismatch.
- It does not spiral as badly as `session-ses_0c90.md`.

### 4. `session-ses_0c03.md`

This log is mainly a lighter context setup log, but it still includes an obvious error.

Problems:

- A `read` attempt fails because the assistant targets a file that is not present in the current repo state.
- The assistant then corrects course, so the issue is limited.

Why it is bad:

- It shows a basic file-location mistake.
- The assistant recovers quickly, so this is not a major failure case.

## Pattern Summary

The Cohere failures fall into a few buckets:

- Command construction errors: missing arguments, invalid flags, malformed `git` commands.
- State tracking errors: confusion about branches, file presence, and which repository context is active.
- Recovery-loop failures: repeatedly trying similar broken commands instead of re-establishing the repo state.
- Reasoning drift: the explanation often lags behind what the tool outputs already proved.

## Takeaway

The worst issue is not a single bad command. It is the repeated pattern of:

1. assuming a state,
2. issuing a command that contradicts that state,
3. then continuing with the same assumption anyway.

That pattern is strongest in `session-ses_0c90.md`, which is why it stands out as the most problematic Cohere log.
