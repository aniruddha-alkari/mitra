# Step 5: Chat UI
## Build
- React app with Vite (JavaScript) in frontend/
- components/: ChatWindow, MessageList, MessageInput
- api/client.js: all backend calls in one place
- Backend URL: http://localhost:8000

## Behaviour
- On load, open the latest session. If none, create one.
- Show old messages.
- Send with button or Enter.
- Show "Thinking..." and disable Send while waiting.
- If a call fails, show the error and keep the typed text.

## Not now
Sidebar, New chat button, settings panel, UI libraries, frontend tests.

## Done when
I can chat in the browser and messages stay after refresh.