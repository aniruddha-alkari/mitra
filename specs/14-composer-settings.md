# Step 14: Settings inside the input box
## Change (frontend only, replaces the right panel from step 9)
- Remove the right side panel. Chat area uses that space.
- Input box: text area on top, buttons at bottom right inside the box.
- Order: send arrow button, then settings (gear) button.
- Send button is an arrow icon, not the word "Send".

## Settings popup
- Gear opens a small popup above it.
- Fields: system prompt, temperature, max tokens (all optional), Apply button.
- Close on: gear click again, Esc, outside click, close (✕) button.
- Apply saves for the selected chat only, then closes the popup.
- On error, keep the popup open and show the error.
- Switching chats closes the popup and reloads values.

## Behaviour
- Enter sends. Shift+Enter makes a new line.
- Arrow is disabled when the box is empty or Mitra is thinking.
- Gear must not send the message.
- Match the Neural Night theme. No backend changes.

## Done when
Settings open, close and save correctly for each chat.