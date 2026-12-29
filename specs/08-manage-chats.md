# Step 8: Manage chats
## Database
- Add column pinned (default 0) to sessions.
- Upgrade the existing mitra.db without losing chats.
- Functions: delete_session, rename_session, set_pinned
- Deleting a session also deletes its messages.

## API
- DELETE /sessions/{id}
- PATCH /sessions/{id} with optional title, pinned
- Title cannot be empty. Unknown session: 404.
- Allow DELETE and PATCH in CORS.

## UI
- Each chat in the sidebar has Rename, Pin/Unpin and Delete.
- Pinned chats on top, then newest first.
- Ask to confirm before delete.
- If the open chat is deleted, open another or create one.
- Auto title must not replace a renamed title.

## Done when
pytest passes and all three work after refresh.