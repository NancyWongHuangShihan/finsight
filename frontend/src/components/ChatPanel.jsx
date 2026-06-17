import { useState, useRef, useEffect } from 'react'

export default function ChatPanel({ messages, onSend, loading }) {
  const [input, setInput] = useState('')
  const listRef = useRef(null)

  useEffect(() => {
    listRef.current?.scrollTo(0, listRef.current.scrollHeight)
  }, [messages, loading])

  function submit(e) {
    e.preventDefault()
    const text = input.trim()
    if (!text || loading) return
    onSend(text)
    setInput('')
  }

  return (
    <div className="chat-panel">
      <header className="chat-panel__head">
        <span className="brand-mark">FS</span>
        <div>
          <h1>FinSight</h1>
          <p>财报智能分析 Agent</p>
        </div>
      </header>

      <div className="chat-list" ref={listRef}>
        {messages.length === 0 && (
          <div className="chat-hint">
            试着问："分析一下贵州茅台(600519)"
            <br />
            或 "对比一下600519和000858"
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg chat-msg--${m.role}`}>
            <span className="chat-msg__role">{m.role === 'user' ? '你' : 'FinSight'}</span>
            <p>{m.text}</p>
          </div>
        ))}
        {loading && (
          <div className="chat-msg chat-msg--assistant chat-msg--loading">
            <span className="chat-msg__role">FinSight</span>
            <p>正在调用工具计算…</p>
          </div>
        )}
      </div>

      <form className="chat-input" onSubmit={submit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="分析一下 600519…"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !input.trim()}>
          发送
        </button>
      </form>
    </div>
  )
}
