# Pre-Ship Checklist

Check each applicable item before handoff. Mark anything outside scope as such. List blocked or unverified checks with reasons.

## Product Guidance and Evidence

- [ ] Record the user, goal, and shipped references that informed the decisions.
- [ ] Follow existing designs, system components, tokens, and guidelines. Apply principles only to gaps or ambiguity and defaults only to missing values. Separate conflicting ideas as suggestions.
- [ ] For audits, identify the local or test build and test data. Each finding has evidence, source, and a concrete fix.

## Designing the Obvious

- [ ] The screen serves one clear goal in the user’s terms and contains only necessary steps, fields, and actions.
- [ ] Labels, placement, and patterns match across screens. Users can find help and prevent or recover from mistakes.
- [ ] Destructive actions allow undo or require confirmation when irreversible.

## Refactoring UI

- [ ] One primary action stands out. Secondary and tertiary actions are quieter. Hierarchy works in grayscale.
- [ ] Type and spacing follow consistent scales. Whitespace groups content, borders are sparse, and shadows share a light source.
- [ ] Body lines aim for 45–75 characters. Text and controls pass WCAG AA contrast checks. Colour always has a second cue.

## Microcopy

- [ ] Main, loading, empty, error, success, and disabled states are covered where applicable. Every action gives visible feedback.
- [ ] Buttons echo the heading and name the result. Empty states explain what will appear and give one action.
- [ ] Errors explain what happened and how to recover. Success confirms the outcome and next step.
- [ ] Voice stays consistent, tone stays calm around money and errors, and high-impact actions have nearby reassurance.
- [ ] List all new user-facing wording verbatim for product owner approval.

## Repeat use and recovery

- [ ] Walk the main task twice. Check expected placement and useful accelerators. Record a concrete reason when a frequent action lacks one. Distinguish predicted friction from observed behaviour.
- [ ] Verify progress and context against the actual data and filter scope. Check recovery and draft lifetime claims.
- [ ] Check the running interaction for smooth, responsive motion and a reduced-motion alternative. Record any unverified behaviour.

## Device and Accessibility Checks

- [ ] Check 360×640, then 390 px wide, then desktop. The primary action is visible without scrolling on mobile. Tap targets are usable and the page has no horizontal scroll.
- [ ] Verify accessible labels, visible and logical focus, keyboard operation, announced errors, and meaning without colour.
