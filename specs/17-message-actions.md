# Step 17: Send behaviour and message buttons
## Sending
- On Enter or send, show my message in chat at once and clear the box.
- Show thinking dots below it. Block another send until the reply comes.
- Backend saves the user message before calling the model.
- On failure, keep the message in chat and show the error below it.

## Buttons under each user message
- Resend, Edit, Copy as small icons with tooltips. No time or date.
- Copy: copy the text and show "Copied" briefly.
- Resend: send the same text to the chat's selected model.
- Edit: message turns into a text box in the same place, with
  send and cancel buttons. Enter sends, Shift+Enter new line,
  Esc cancels. Empty text cannot be sent.

## Resend and edit rule
- Change only the selected user message and its reply.
- Never delete or change any other message.
- Update in place, so the message order stays the same.
- Send to the model only the system prompt, messages before the
  selected one, and the selected message.
- Save the new text and reply only after the call succeeds.
  If it fails, keep the old ones and show the error.
- If the message has no reply, add the reply directly below it,
  not at the end of the chat.
- Disable these buttons while waiting.
- A reply must never appear in another chat.

## Other
- Update backend, database and API as needed, with tests.
- Keep existing chats. Match the current theme.