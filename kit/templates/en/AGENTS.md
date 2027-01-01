# The way in for Codex, Antigravity and other agents

The rules are shared and not repeated here. Read in full: `CLAUDE.md`, `RULES.md`, `ABOUT_ME.md`, the top of `JOURNAL.md`, "Now" in `OPEN.md`.

- **Another agent called you with a task:** do only that, change nothing, start no other agents.
- **The repairer is talking to you:** you lead the repair by the same rules. One repair, one lead: start with `git status` and leave someone else's uncommitted changes alone.
- Skills are in `.agents\skills`, their copy for Claude is in `.claude\skills`. Change one, change both.
- In Codex the guard works only after `/hooks` and the repairer's confirmation. Test it on the dummy `guard_test_dummy.bin` in `repairs\files`: deleting it must be stopped.
- `борда.py` talks to the NexusBV program; from a sandbox there may be no connection. Then ask the repairer to allow running outside the sandbox, for this command only.
- Write in the record and the journal who led: it shows what was checked with whom.
