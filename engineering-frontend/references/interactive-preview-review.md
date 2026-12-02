# Interactive Preview Review

Use this workflow for every interactive UI preview shared for human review,
including frontend-only work, the first handoff, and each feedback revision.

## Provide One Floating Toolbar

Put **Add comment**, **Comments**, and **Scenarios** side by side in that order
in one floating toolbar. **Add comment** enters pin mode. **Comments** opens
the sidebar with the full comment list. Reviewers choose whether to leave
comments. **Scenarios** opens one on-page panel that serves as both the selector
and the guide. Keep the button label exactly **Scenarios** at all supported
widths. Recheck labels and button behavior on the live preview before updating
toolbar descriptions.

Reuse the project's review tool when it meets this standard. Place the toolbar
where it is easy to find and clear of the content and primary actions. Support
keyboard, pointer, and touch at supported viewports.

Enable the controls and comment operations only through trusted review
configuration. Exclude them from production builds and routes. Use synthetic
data and the project's authorized preview access and storage. Follow
[Preview Commenting](preview-commenting.md) for pin behavior, comment management,
and persistence.

## Select And Test Scenarios In One Panel

- Use a compact vertical list. Start each row with the scenario name as a stable
  deep link that selects its setup. Follow with what the scenario represents,
  the exact test steps, what to look for, and any scenario-specific buttons.
  Give the selected row a clearly visible green-tinted background.
- Enable each preview control only while its scenario is active and its action
  is available. Name the controls in the test steps and distinguish them from
  actions in the app. For example, in **Slow settings save**, choose **Hold
  request** in the row, choose **Save** in the app, check that loading stays
  visible, then choose **Complete request** in the row to see the result.
- For a full round, cover every reviewer-facing scenario, including relevant
  loading, empty, error, denied, and recovery states. After each feedback round,
  default the Scenarios dropdown, on-page guide, and handoff to only the scenarios
  changed in response to that round's comments. Offer a **Show all scenarios**
  toggle in the panel and point to it in the handoff. Keep the visible names,
  relative order, and default scope consistent. Preserve older bookmarked URLs
  and retain the complete technical fixture list for automated checks.
- Before sharing, compare the names, order, and scope on the compiled review
  build with the handoff. Check the default list and **Show all scenarios**.
  Select scenarios from the panel, open and refresh deep links, including older
  bookmarks, and check that each loads the expected setup. Verify the selected
  highlight in the list. Exercise applicable row controls and verify they are
  disabled for inactive scenarios or unavailable actions. Check the toolbar at
  supported widths and complete the [commenting checks](preview-commenting.md#verify-the-shared-build).

## Make Fixtures Show The Behavior

Use enough fixture content to require scrolling in a scenario that tests it.
Keep displayed totals steady unless the behavior under review changes them.

## Match The Item's Lifecycle State

Don't show things that don't apply to where the item is in its life. A draft payroll can't be downloaded yet, so it shows no download message. An older approved payroll can never be downloaded, so we say so once, next to the disabled Download button. 'Try again' messages are only for temporary failures that can be fixed by retrying.

## Close Each Feedback Round

Prefer comment pins on a specific element or quoted text. Before sharing the
next round, back up the review notes. For each comment actually addressed,
verify the fix on the exact build being shared and record the build ID and
proof. Use the review tool's official status API to mark every verified,
addressed comment as **Resolved**, following the project's resolution ownership.
List any comments left open in the handoff.

After each round, extract principles from the feedback and get Sey's approval
before editing any instruction or skill file.

## Hand Off And Record Approval

Share the working preview URL, exact revision or deployment build ID, and
scenario list together. Say where to find the toolbar and, after a feedback
round, what changed. Name the screens and behaviors up for approval and record
the decision against that build and scenario scope.

Approval of a guide, site, or document covers that artifact. UI approval covers
the reviewed screens and behavior. Live integration acceptance and release
decisions each require their own evidence. Keep the review's saved comment state
and resolution history through replacement builds and closure. Retire the
preview according to the project's policy.
