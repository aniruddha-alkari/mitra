import { updateSettings } from '../api/client'

const hide = () => document.getElementById('model-popup').hidePopover()

export default function ModelPicker({ models, session, onSaved, onError, onPlace }) {
  async function choose(model) {
    hide()
    onError('')
    try {
      onSaved(await updateSettings(session.id, { model }))
    } catch (err) {
      onError(err.message)
    }
  }

  return (
    <>
      <button
        type="button"
        className="model-button"
        aria-label={`Model: ${session.model}`}
        popoverTarget="model-popup"
        onClick={(event) => onPlace(event, 'model-popup')}
      >
        {session.model}
      </button>
      {/* popover="auto" closes on the button, Esc and outside click. */}
      <div id="model-popup" className="model-popup" popover="auto" role="group" aria-label="Models">
        {models.map((model) => (
          <button key={model} type="button" aria-pressed={model === session.model} onClick={() => choose(model)}>
            {model}
          </button>
        ))}
      </div>
    </>
  )
}
