# Step 7: Settings panel
## Build
In frontend/:
- components/SettingsPanel
- Use existing API calls in api/client.js. No backend changes.

## Fields (all optional)
- System prompt: text box, can be empty
- Temperature: slider 0 to 2, default 0.7
- Max tokens: number 1 to 4096, default 1024

## Behaviour
- A Settings button opens and closes the panel.
- Show the selected session's values.
- Save button updates only that session.
- If max tokens is left blank, save 1024.
- Show "Saved" or the error message.
- Switching chats reloads the values.

## Not now
Presets, global settings, UI libraries.

## Done when
Each chat keeps its own settings after refresh.