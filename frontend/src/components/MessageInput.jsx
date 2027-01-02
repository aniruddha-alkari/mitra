export default function MessageInput({ text, onChange, onSend, waiting, ready, settings, modelPicker }) {
  function handleSubmit(event) {
    event.preventDefault()
    onSend()
  }

  function handleKeyDown(event) {
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
    event.preventDefault()
    onSend()
  }

  // Fixed position: a popover sits in the top layer, so place it above its button.
  function placePopup(event, id) {
    const rect = event.currentTarget.getBoundingClientRect()
    Object.assign(document.getElementById(id).style, {
      bottom: `${window.innerHeight - rect.top + 8}px`,
      right: `${window.innerWidth - rect.right}px`,
    })
  }

  return (
    <div className="composer">
      <form onSubmit={handleSubmit}>
        <textarea
          aria-label="Message"
          placeholder="Ask Mitra anything..."
          rows="2"
          value={text}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          readOnly={waiting}
          autoFocus
        />
        <div className="composer-buttons">
          {modelPicker?.(placePopup)}
          <button
            type="button"
            aria-label="Settings"
            popoverTarget="settings-popup"
            onClick={(event) => placePopup(event, 'settings-popup')}
            disabled={!settings}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="12" r="3" />
              <circle cx="12" cy="12" r="7" />
              <path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2" />
            </svg>
          </button>
          <button aria-label="Send" disabled={!text.trim() || waiting || !ready}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        </div>
      </form>
      {/* popover="auto" closes on the gear, Esc and outside click. */}
      <div id="settings-popup" className="settings-popup" popover="auto" role="dialog" aria-label="Settings">
        <button
          type="button"
          className="close"
          aria-label="Close settings"
          popoverTarget="settings-popup"
          popoverTargetAction="hide"
        >
          ✕
        </button>
        {settings}
      </div>
    </div>
  )
}
