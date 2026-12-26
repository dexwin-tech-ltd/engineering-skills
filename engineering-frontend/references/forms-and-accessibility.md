# Forms and Accessibility

Read when changing forms, validation messages, focus, keyboard interaction, accessible states, or feedback after user actions.

## Forms and Validation

- Prefer TanStack Form as the default form-state and form-UI orchestration library for web and mobile projects unless the repo already standardizes on another tool.
- Use Effect Schema in new Effect projects and preserve Zod in established projects. Reuse field contracts across blur and submit/step validation; keep live-state business policy outside schemas.
- Decode with the selected schema library; use `.safeParse()` for Zod. TanStack Form may use a supported Standard Schema adapter, but validation does not necessarily replace editable form values with decoded/transformed output. Explicitly decode at submission before calling the adapter.
- Return and render plain user-facing strings. Never expose raw Schema issues, client errors, Effect causes, or Result objects to views.
- Preserve all messages for a field. Do not collapse validation output to `issues[0]` or `fields[name][0]`.
- Keep general/banner errors as a list of messages, not a nullable single string, when a flow can surface multiple independent problems.
- Flows/hooks own TanStack Form and translate failures into plain submit outcomes, field errors, and banner messages. Views receive controlled values, all messages, and callbacks; they do not own form state or apply asynchronous outcomes themselves.

## Acknowledge User Actions

Acknowledge every user action. When a user does something that changes data or starts work, show clear feedback where they're looking. A success confirmation appears after a save, delete or submit, including when they stay on the same page. A visible in-place state, such as a disabled button, a spinner or a progress label, covers anything still running. A failure shows an error next to the control, saying what went wrong and what they can do next. Don't rely on silence or on the screen quietly changing as the only signal.

## Accessibility

- Accessibility is a default quality bar. Use semantic roles/labels, keyboard or equivalent navigation support where applicable, and screen-reader-friendly loading, error, and success states.
- Preserve accessibility coverage for states that affect navigation, form submission, authentication, checkout or payment, destructive actions, or error recovery.
- Add accessibility-aware assertions for critical user-visible flows when the local test stack supports them.

## Interaction and recovery

Use purposeful, polished motion for feedback and continuity. Keep it interruptible, avoid layout churn, preserve focus and respond immediately to repeated input. Respect reduced motion with equivalent feedback and minimal movement. Make shortcuts discoverable alongside ordinary controls. Avoid typing, composition and platform conflicts. Allow disabling or remapping single-character shortcuts, or scope them to focus on the relevant control.

Preserve recoverable input and field errors through failed submissions. Use memory for ordinary edits. For substantial work such as a long form, document or multi-step flow, proactively provide durable drafts across refresh, crashes and restarts when permitted. Weigh re-entry effort against sensitivity, shared-device exposure and retention policy. If persistence is unsafe, use permitted in-memory recovery and explain the limit before loss. Warn before losing meaningful unsaved work when recovery cannot be guaranteed.

Apply `$engineering-auth-security` for [draft isolation](../../engineering-auth-security/SKILL.md#draft-recovery) and `$engineering-resilience` for [uncertain writes](../../engineering-resilience/SKILL.md#uncertain-writes). Keep a revised draft available while reconciling a prior attempt. Offer a way to review conflicts and apply changes without blindly overwriting someone else's work.
