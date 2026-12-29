# Step 6: Sidebar
## Build
In frontend/:
- components/Sidebar: "New chat" button and session list
- Use existing API calls in api/client.js. No backend changes.

## Behaviour
- Sidebar on the left, newest session first.
- Click a session to show its messages.
- Highlight the selected session.
- New chat creates a session and selects it.
- If the selected chat is already empty, New chat does nothing.
- Refresh the list after a reply, so the new title appears.
- A late reply must not appear in another chat.

## Not now
Settings panel, delete, rename, search, UI libraries.

## Done when
I can create chats, switch between them, and history stays correct.