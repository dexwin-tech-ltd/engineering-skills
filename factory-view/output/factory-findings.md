# Factory view findings

Generated: 2026-12-21 21:32 UTC

Config: `factory-view/configs/engineering-skills.yaml` · Repo root: `/Users/mac/Documents/Dexwin/engineering-skills`

## Reachability

All skill nodes are reachable from at least one start.

## Path coverage

### `issue_delivery` — Issue delivery

Skills not tagged on this path (may still appear on optional edges):

- `skill:domain-modeling`
- `skill:grill-me`
- `skill:grill-with-docs`
- `skill:pr-review-and-fix`
- `skill:ui-ux-design`

### `task_level` — Task (no issue)

Skills not tagged on this path (may still appear on optional edges):

- `skill:code-review`
- `skill:domain-modeling`
- `skill:grill-me`
- `skill:grill-with-docs`
- `skill:grilling`
- `skill:issue-review`
- `skill:pr-review-and-fix`
- `skill:pull-request-review`
- `skill:ui-ux-design`

### `pr_review_merge` — PR review-to-merge

Skills not tagged on this path (may still appear on optional edges):

- `skill:domain-modeling`
- `skill:grill-me`
- `skill:grill-with-docs`
- `skill:pr-review-and-fix`
- `skill:ui-ux-design`

### `pr_autofix` — PR review and fix

Skills not tagged on this path (may still appear on optional edges):

- `skill:domain-modeling`
- `skill:grill-me`
- `skill:grill-with-docs`
- `skill:grilling`
- `skill:issue-delivery`
- `skill:pull-request-review`
- `skill:ui-ux-design`

### `grill` — Grilling

Skills not tagged on this path (may still appear on optional edges):

- `skill:code-review`
- `skill:engineering-auth-security`
- `skill:engineering-effect`
- `skill:engineering-for-certainty`
- `skill:engineering-frontend`
- `skill:engineering-observability`
- `skill:engineering-resilience`
- `skill:issue-delivery`
- `skill:issue-review`
- `skill:pr-review-and-fix`
- `skill:pull-request-creation`
- `skill:pull-request-review`
- `skill:ui-ux-design`

### `ux` — UX design

Skills not tagged on this path (may still appear on optional edges):

- `skill:code-review`
- `skill:domain-modeling`
- `skill:engineering-auth-security`
- `skill:engineering-effect`
- `skill:engineering-for-certainty`
- `skill:engineering-frontend`
- `skill:engineering-observability`
- `skill:engineering-resilience`
- `skill:grill-me`
- `skill:grill-with-docs`
- `skill:grilling`
- `skill:issue-delivery`
- `skill:issue-review`
- `skill:pr-review-and-fix`
- `skill:pull-request-creation`
- `skill:pull-request-review`

### `domain` — Domain modeling

Skills not tagged on this path (may still appear on optional edges):

- `skill:code-review`
- `skill:engineering-auth-security`
- `skill:engineering-effect`
- `skill:engineering-for-certainty`
- `skill:engineering-frontend`
- `skill:engineering-observability`
- `skill:engineering-resilience`
- `skill:grill-me`
- `skill:grilling`
- `skill:issue-delivery`
- `skill:issue-review`
- `skill:pr-review-and-fix`
- `skill:pull-request-creation`
- `skill:pull-request-review`
- `skill:ui-ux-design`

## Dead ends (non-terminal nodes with no outgoing transition)

_Companion and analysis skills are composed by orchestrators; return edges may be marked optional._

None.

## Loops (documented exit triggers)

- **Checkpoint AUTO_CORRECT** (`loop:checkpoint_auto_correct`): enter `AUTO_CORRECT` → exit `CLEAN` — evidence: `issue-review/references/review-checkpoint-planning.md`
- **Delivery correction cycle** (`loop:delivery_correction`): enter `AUTO_CORRECT finding route` → exit `clean review head or USER_DECISION escalation` — evidence: `issue-delivery/SKILL.md`
- **CI repair** (`loop:ci_repair`): enter `attributable CI failure on current PR head` → exit `green required checks or BLOCKED` — evidence: `issue-delivery/SKILL.md`
- **Review-to-merge correction batch** (`loop:review_to_merge_correct`): enter `AUTO_CORRECT queue batch` → exit `revalidated head and recomputed queue` — evidence: `pull-request-review/references/review-to-merge.md`
- **Decision queue** (`loop:decision_queue`): enter `unresolved user-owned decision` → exit `explicit user disposition` — evidence: `grilling/SKILL.md`
- **Review finding queue (direct code-review)** (`loop:review_finding_queue`): enter `verified finding presented` → exit `disposition per finding` — evidence: `code-review/SKILL.md`

## Overlapping skills (similar_to)

- `skill:engineering-observability` ↔ `skill:engineering-resilience`, `skill:engineering-auth-security`
- `skill:engineering-resilience` ↔ `skill:engineering-observability`
- `skill:engineering-auth-security` ↔ `skill:engineering-observability`
- `skill:engineering-frontend` ↔ `skill:ui-ux-design`
- `skill:engineering-effect` ↔ `skill:engineering-for-certainty`
- `skill:code-review` ↔ `skill:pull-request-review`
- `skill:issue-review` ↔ `skill:issue-delivery`
- `skill:issue-delivery` ↔ `skill:issue-review`, `skill:pr-review-and-fix`
- `skill:pull-request-review` ↔ `skill:pr-review-and-fix`, `skill:code-review`
- `skill:pr-review-and-fix` ↔ `skill:pull-request-review`, `skill:issue-delivery`
- `skill:grilling` ↔ `skill:grill-me`, `skill:grill-with-docs`
- `skill:grill-me` ↔ `skill:grill-with-docs`, `skill:grilling`
- `skill:grill-with-docs` ↔ `skill:grill-me`, `skill:domain-modeling`
- `skill:domain-modeling` ↔ `skill:grill-with-docs`
- `skill:ui-ux-design` ↔ `skill:engineering-frontend`

- `pull-request-review` vs `pr-review-and-fix` — interactive adjudication vs autonomous correction ownership; latter replaces ordinary issue-delivery handoff for in-scope fixes.

## Inventory drift

No drift detected for configured checks.

## Suggested improvements

- Keep the factory config as the machine-readable spine; cite evidence on every new transition when skills change.
- Align README “Included skills” with install bundles (e.g. engineering-effect).
- Encode human-gated delivery as explicit branches when automation is disabled.
- Fail CI when a discovered skill directory has no graph node.
