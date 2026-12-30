# Step 10: Sidebar menu and pinned section
## Change (frontend only)
- Replace the Rename, Pin and Delete buttons with a three-dots (⋮) button on each chat.
- Clicking it opens a small menu: Rename, Pin or Unpin, Delete.
- Only one menu is open at a time.
- Menu closes on outside click, Esc, or after choosing an option.
- Clicking the dots must not open the chat.
- The menu must not be cut off at the bottom of the sidebar.

## Sections
- "Pinned" heading with pinned chats
- A horizontal line
- "All chats" heading with the other chats
- If nothing is pinned, hide the Pinned section and the line.

## Rules
- A pinned chat shows only under Pinned.
- Keep delete confirmation.
- No backend changes. No UI libraries.

## Done when
All three actions work from the menu.