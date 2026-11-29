# Preview Commenting

## Place And Open Pins

- **Add comment** in the [review toolbar](interactive-preview-review.md#provide-one-floating-toolbar)
  enters pin mode. Show a pin or target cursor over selectable elements, text,
  and areas. Make the mode and target selection available with keyboard and
  touch as well. Selecting a target suppresses its normal action and opens the
  composer anchored to it.
- Display a saved comment as a pin icon by default. Activating the icon opens
  the full comment in a box anchored to that target. Position the composer and
  the full comment box just above their target by default. Reposition them as
  needed to stay within the viewport. **Comments** opens the sidebar with the
  full list.
- Save the exact preview build, route, named scenario, current screen or state,
  and target identity. A single URL can show several states. Record the
  relevant viewport or steps to reproduce a transient state when useful.
- Use stable element or section identifiers. Place area pins relative to a
  stable section when possible so they stay useful as the screen reflows. Keep
  notes for moved or missing targets in the sidebar with their original context.
  Label missing targets as unavailable. Offer a screenshot when it would help
  preserve a transient state and the preview's data rules allow it.

## Edit And Delete Comments

- Offer **Edit** and **Delete comment** in both the anchored comment box and
  the sidebar for the author only. Enforce authorship where edits and deletions
  are saved. The sidebar also supports these actions for missing targets.
- Use the same saved comment for the pin and sidebar. A saved edit updates its
  text in both views. A successful deletion removes the pin and sidebar entry.
  Persist both changes across reloads and replacement builds of the same review.

## Show resolution consistently

- Drive the list and pins from one saved **Open** or **Resolved** status. Show
  the status in the list and on the pin. Give resolved pins a checkmark, muted
  styling, and an accessible status label. Keep them visible by default. Provide
  **Hide resolved** and **Reopen** and keep resolved notes readable.
- Follow the project's resolution ownership. Verify an applied fix in the
  relevant scenario before resolving the note. Record any alternate
  disposition the reviewer accepts. Reopening returns the note to **Open**.

## Match storage and access to the preview

- For a local preview, a workspace file or the project's existing review store
  is enough when the reviewer and authorized agent can access it. Preserve the
  saved comment state and resolution history across refreshes, preview process
  restarts, and replacement builds of the same review.
- For a remote preview, save notes on persistent storage available to the
  remote preview service. Make each browser-facing preview URL configurable
  per environment and use those URLs for links between apps. Send comment
  requests to the same origin as the page. If two previews
  share a list, route their requests to the same store. Use the project's
  authenticated review access for the page and comment operations. A
  [Cloudflare Tunnel with Access](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/)
  is one way to do this. An authorized agent can read the remote store or use an
  export from the comment list.
- Keep notes and any screenshots in the authorized review store. Keep the same
  review's notes available when a build is replaced. Verify that production
  builds and routes exclude the review controls and comment operations.

## Verify The Shared Build

- Check the toolbar order, pin mode cursor, and element and area selection.
  Verify that selecting a control leaves it inactive, the composer opens above
  the target by default, and the saved pin stays collapsed until activated.
  Activate the pin to check the anchored box and use **Comments** to open the
  sidebar.
- Edit and delete synthetic comments from both views as the author. Verify
  that edits update both views, deletions clear both, and another reviewer
  cannot edit or delete them. Check that notes stay findable when targets move
  and manageable from the sidebar when they disappear. Verify resolution and
  reopening separately.
- Check that edits persist and deleted notes stay gone on reload and on a
  replacement build of the same review when available. For a remote preview,
  check saved comment state from a separate authorized browser. Use the
  existing runtime and access proof for the scope of the review tooling.
