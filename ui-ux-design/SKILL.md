---
name: ui-ux-design
description: Design and audit web and mobile UX, visual design, and UI copy using Designing the Obvious, Refactoring UI, and Kinneret Yifrah’s microcopy principles. Use when designing, redesigning, mocking up, or wireframing screens, flows, landing pages, forms, or empty states, reviewing or critiquing UI/UX, writing or checking buttons, errors, confirmations, empty states, or onboarding, or preparing a brief or prompt for a UX fix. Research shipped examples first and check mobile first.
---

# UI/UX Design

## The Product’s Design Comes First

Follow the product’s existing design, approved screens, design system, tokens, and guidelines. Apply these principles only to gaps or ambiguity. If a principle conflicts with clear product guidance, follow the product and offer the idea as an owner suggestion. Keep it out of the defect list.

## Always-Loaded Contract

- Identify the user’s goal and how they think about the task. Research real, shipped examples before designing or judging.
- Give each screen one primary action. Check that it is visible without scrolling at 360×640 and 390 px wide, then check desktop.
- Design for repeated use as well as first use. Place controls where people expect them, add useful accelerators and surface meaningful progress from authorised data. Plan motion for both understanding and delight. Protect user effort through failures. Apply the [interaction walkthrough](references/design-and-audit-workflow.md#interaction-walkthrough) during design and review.

- Audit only local or test builds with test data. Never audit production.
- Support every finding with evidence and a concrete fix. Supply exact proposed wording for copy changes. All user-facing wording needs product owner approval.
- Use starter defaults only where the product supplies no applicable tokens or guidance.

## Choose the Mode

Follow the matching section of the [design and audit workflow](references/design-and-audit-workflow.md).

- **Design a screen or flow** — create or redesign a landing page, form, empty state, wireframe, or mockup and its relevant states.
- **Audit or review an existing UI** — critique the experience and rank evidenced fixes.
- **Write or check UI copy** — propose buttons, errors, empty states, confirmations, or onboarding text in context.
- **Brief a UX fix** — turn a finding into a scoped implementation brief or prompt with testable outcomes.

## Open the Relevant Detail

- Read [Designing the Obvious](references/designing-the-obvious.md) for task flow, onboarding, prevention, and recovery.
- Read [Refactoring UI](references/refactoring-ui.md) for visual hierarchy, layout, and contrast.
- Read [Microcopy](references/microcopy.md) for words, tone, and feedback.
- Use the [audit template](references/audit-template.md) to report a review.
- Consult [starter defaults](references/starter-defaults.md) only for missing product values.

## Relationship to Other Skills

Use this skill to decide what the design should be and judge the experience. Use `$engineering-frontend` for implementation, accessibility engineering, and fidelity to an approved design.

## Completion Self-Check

Run the [pre-ship checklist](references/pre-ship-checklist.md) before handoff. State what remains unverified or awaits approval.
