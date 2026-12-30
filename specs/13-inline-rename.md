# Step 13: Inline rename
## Change (frontend only)
- Remove the browser popup (window.prompt) for rename.
- Choosing Rename turns that chat title into a text box in the same place.
- The old title is filled in and selected.
- Enter saves. Esc cancels.
- Clicking outside saves.
- Empty or unchanged title: keep the old one, no API call.
- If saving fails, keep the old title and show the error.
- Clicking inside the box must not open the chat.
- Enter and Esc must not save twice.
- Match the Neural Night theme.
- No backend changes.

## Done when
Rename works without any popup and stays after refresh.