export default function MessageInput({ text, onChange, onSend, waiting, ready }) {
  function handleSubmit(event) {
    event.preventDefault()
    onSend()
  }

  return (
    <form onSubmit={handleSubmit}>
      <input
        aria-label="Message"
        value={text}
        onChange={(event) => onChange(event.target.value)}
        readOnly={waiting}
        autoFocus
      />
      <button disabled={waiting || !ready}>Send</button>
    </form>
  )
}
