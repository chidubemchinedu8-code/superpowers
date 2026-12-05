# Superpowers plugin wrapper: Atlanta deal sourcing

This directory makes the deal sourcing engine available the way every other
Superpowers capability is available: a skill the agent must invoke, plus a
command that runs the pipeline without re-deriving it.

## What's here

```
plugin/
  .claude-plugin/plugin.json                     plugin manifest
  skills/sourcing-distressed-deals/SKILL.md      the methodology skill
  commands/source-deals.md                       the slash command
```

## Install

The skill and command are plain files. Point your harness at them the same way
you install any Superpowers plugin:

- **Claude Code** — copy `plugin/skills/sourcing-distressed-deals/` into
  `~/.claude/skills/` and `plugin/commands/source-deals.md` into
  `~/.claude/commands/`. Or add this directory as a local marketplace plugin.
- **Codex / Cursor / OpenCode / Pi** — the skill is a standard SKILL.md; drop it
  in the skills directory your harness scans, then invoke it by name.
- **Any harness** — the CLI works without the plugin:
  `python3 -m atl_deals run`

The skill expects the engine on the path. From the repo root:

```bash
cd deal-sourcing && python3 -m atl_deals run
```

## Why a skill and not just a script

The script answers "which listings clear the box." The skill answers "what do I
say about this one, and what would make me walk away." Both are required before
an offer goes out — the same reason Superpowers separates planning from
execution.
