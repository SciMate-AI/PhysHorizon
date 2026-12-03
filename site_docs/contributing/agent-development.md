# Develop with a coding assistant

The repository ships a portable
[physhorizon-development Skill](https://github.com/SciMate-AI/PhysHorizon/tree/main/skills/physhorizon-development).
It helps an external coding assistant contribute definitions, theorems, Horizon
links, adapters, and documentation. PhysHorizon itself remains a deterministic
formalization library; the Skill adds no agent runtime.

## Use the Skill

Point your coding assistant at `skills/physhorizon-development/SKILL.md` in the
checkout and ask it to follow that workflow. Assistants that support Agent
Skills can install the folder using their normal skill mechanism. For a local
Codex skill directory, copy the self-contained folder from the checkout:

```sh
mkdir -p ~/.codex/skills
cp -R skills/physhorizon-development ~/.codex/skills/
```

Then invoke `$physhorizon-development` in a session working on the target
checkout. The entry point, supporting workflow reference, and optional Codex UI
metadata are versioned together. Other assistants can read the same Markdown
instructions without using the UI metadata.

## Give a task with a reviewable outcome

```text
Use $physhorizon-development in this checkout. Add an independent theorem
package for a stated physical observation. Reuse the community package
pattern; keep unknown inputs and modeling assumptions distinct. Supply
the complete proposition, actual proof/replay, and a rejected candidate
with a necessary premise missing. Update the interface and progress docs.
```

A useful request identifies the physical question, model scope, intended
observation, and allowed changes. The assistant should inspect the actual
interfaces before choosing an implementation. Installing the Skill grants no
permission to publish packages or change credentials.

## What the Skill makes explicit

- Source facts, modeling assumptions, unknown laws, candidates, and derived
  answers have different roles.
- A discovered theorem still needs its actual premises. A solver result
  needs a bound statement and evidence.
- Acceptance tolerances belong to the caller. A failed budget does not erase
  a valid link theorem.
- Changes to proof inputs or the checker invalidate old bindings. Actual
  re-execution is required to refresh them.
- Public examples and translations are checked together; code should be
  explained in terms of its physical meaning.

Read [code design and meaning](../tutorials/reading-the-code.md), then use
[development and review](development.md) for the validation commands. The
[nine-page Chinese project brief](../assets/PhysHorizon-zh.pdf) explains the
motivation, worked examples, evidence, and community model.
