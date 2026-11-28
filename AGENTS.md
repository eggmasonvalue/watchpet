# Agents guide

Watch Pet: a Wear OS Watch Face Format face whose pet reflects today's activity. It is built
from Python; there is no app code on the watch.

**Principle:** document only what an agent can't quickly recover from the code. MAP says
where things live. DECISIONS says why major tradeoffs were made. Code is the truth for
behaviour.

## Guardrails

- Never commit directly to `main`. Work on a branch and open a PR.
- Keep changes scoped to the task.
- Verify behaviour before documenting it. For face behaviour, that means on the watch
  (`watchpet install` + `watchpet shot`) or via the mood mirror (`watchpet simulate`, tests).
- Restore any watch settings you change, such as screen timeout or always-on.

## Read routing

- Read [context/MAP.md](context/MAP.md) before changing the layout or data flow.
- Read [context/DECISIONS.md](context/DECISIONS.md) before changing a recorded tradeoff.
- Read [context/CONVENTIONS.md](context/CONVENTIONS.md) while coding.
- Read [.pi/skills/pet-craft/SKILL.md](.pi/skills/pet-craft/SKILL.md) when adding or reworking
  pets, celebrations or `PALETTE` colorways.
- At task start, run `todo list`. Run `todo claim <id>` before editing an orchestrated todo.

## Write triggers

| Change | Update |
|---|---|
| Modules, scene structure or data flow | `context/MAP.md` |
| A choice that passes the decision-log bar | `context/DECISIONS.md` |
| A repeatable rule | `context/CONVENTIONS.md` |
| User-facing setup, usage or features | `README.md` |

## Decision-log bar

DECISIONS is a curated ADR file, not a worklog. Append only when **all** of these hold:

- The choice changes architecture, public behaviour, data shape, dependency ownership, or an
  expensive migration path.
- A future agent would plausibly choose differently without the rationale.
- The rejected alternative and its cost aren't obvious from the code.
- It will still matter after the current task merges.

Amend or supersede an existing entry before adding a new one. When in doubt, don't append.

Never add entries for bug fixes, cleanup, dead-code removal, renames, mechanical refactors,
one-feature implementation tactics, routine test or lint chores, changelogs, status lists, or
obvious code behaviour.

## Conventions vs decisions

Conventions are terse imperatives with no rationale. Rationale goes in DECISIONS only if it
passes the bar above; otherwise leave it out, or put it in the todo, PR or commit message.

## Todos and decisions

Todos hold live working context. Before closing a todo, move any rationale that passes the
decision-log bar into DECISIONS; leave the rest in the todo.

## Definition of done

- Code, checks and durable docs agree.
- `ruff check`, `ruff format`, `pytest` and the docs lint pass.
- `watchpet build` validates.
- If a change passes the decision-log bar and isn't recorded, the task isn't done.
