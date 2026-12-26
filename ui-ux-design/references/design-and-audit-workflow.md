# Design and Audit Workflow

## Start with the Product

Look for existing screens, approved designs, design system components, tokens, and style, brand, and copy guidelines. Record what applies and where. Follow clear product guidance even when a general principle differs. Record that difference separately as an owner suggestion, never as a defect. Use principles to fill gaps or resolve ambiguity. Use [starter defaults](starter-defaults.md) only for values without applicable product guidance.

## Research Before Deciding

1. Identify the user, their goal, and the one primary action on each screen.
2. Find comparable tasks in real shipped products through a reference library or screenshots. Record the source, what each example does well, why it works, and whether the same conditions apply here.
3. If the preferred tool is unavailable, disclose it and use other shipped examples or screenshots. If none are available, flag the research gap and request evidence before drawing conclusions.
4. Record key decisions with the product guidance, references, and principles that support them. Keep observations separate from assumptions about user behaviour.

## Design a Screen or Flow

1. Sketch the task in grayscale with realistic content. Simplify the path, rank the actions, and draft the words in context using the UX, visual, and microcopy checks.
2. Apply the product’s colour, type, and elevation. Show the main state plus loading, empty, error, success, and disabled states wherever applicable.
3. Check 360×640 and 390 px wide before desktop. Record the actual height used at 390 px. Verify the primary action is visible without scrolling on mobile.
4. Hand off the mockup or wireframe with decisions, proposed copy, and [pre-ship checks](pre-ship-checklist.md).

## Interaction walkthrough

- **Placement.** Start with the task that happens most often. Compare shipped conventions and predict where attention, pointer, thumb or keyboard focus will be after each step. Group related controls there. A prominent action in a banner can still be inconvenient beside a frequently used list. Walk the task again on mobile and desktop. Label predictions as such and give observed user behaviour greater weight.
- **Speed.** Keep a clear ordinary path. Add appropriate accelerators for frequent actions unless there is a concrete reason to omit them. Examples include a discoverable search shortcut, preserving useful selections and offering another entry after save. Ensure ordinary typing still works. Prefer common filter groups for recurring questions and precise navigation for choosing an exact date.
- **Context.** Proactively show useful progress, outstanding work or the effect of an action when authorised data supports it. A completed count and progress bar can help when the total is meaningful. Make the scope clear, including filters, zero totals and incomplete datasets. Avoid invented metrics, new data collection and unnecessary dashboards.
- **Motion.** Design for clarity and visual delight. Use coordinated timing and easing for tactile feedback, continuity as items move and polish when panels open or progress changes. Let users act immediately and interrupt motion. Preserve meaning and focus with reduced motion. Watch the live interaction at normal speed in both modes where available. Mark untested motion explicitly.
- **Recovery.** Keep the user's work available after errors where safe. Show what was saved, what is uncertain and how to resume, retry or resolve conflicting edits. Explain draft lifetime and any loss risk accurately. Check [draft handling](../../engineering-frontend/references/forms-and-accessibility.md#interaction-and-recovery) for implementation.

## Audit or Review an Existing UI

1. Confirm a local or test build with test data. Never audit production, make real payments, send real messages, or create real accounts. If a safe environment is missing, record the blocked checks.
2. Walk the task through each relevant state. Capture screenshots at 360×640, 390 px wide, and desktop. Record paths, viewport dimensions, and the commit or build.
3. Compare each state with the product’s own guidance first. For gaps, apply the relevant UX, visual, and microcopy principles and the [pre-ship checklist](pre-ship-checklist.md).
4. Use the [audit template](audit-template.md). Describe what is visible and how it affects the task. Cite a screenshot path or describe the direct observation and any capture limitation. Name the violated principle and source. Specify the fix and any exact proposed copy.
5. Rate severity by impact (High blocks the task, Medium makes it difficult, Low adds minor friction). Set priority separately by urgency, reach, and the tracker’s scale. Combine duplicate causes, keep all affected screens and evidence, and rank the top three first. Report unchecked areas and why.

## Write or Check UI Copy

Apply the [microcopy checks](microcopy.md). Show the screen, state, current wording if any, exact proposal, and reason. Mark every proposal pending product owner approval. Keep approved wording in place until a change is approved.

## Brief a UX Fix

Write one small brief per fix. Include the observed problem and evidence, exact change, affected screens and known files, boundaries on what to leave alone, and exact copy pending owner approval. For 360×640, 390 px wide, and desktop, specify the starting state, user action, and observable result that proves the fix. Include relevant failure and recovery states.
