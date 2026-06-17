import { useState } from 'react'
import ChatPanel from './components/ChatPanel'
import ReportPanel from './components/ReportPanel'

const API_BASE = 'http://localhost:8000'

export default function App() {
  // displayMessages: 只给聊天气泡用（role + 纯文本）。
  // agentMessages: 后端真正的对话历史（可能含 tool_use/tool_result 这些结构化块），
  //                每次请求原样带上——这就是"多轮记忆"的实现方式：前端持有完整历史，
  //                后端本身是无状态的。
  const [displayMessages, setDisplayMessages] = useState([])
  const [agentMessages, setAgentMessages] = useState([])

  // 用 order 数组单独维护展示顺序，不依赖 Object.keys(companyMap)——
  // 股票代码是纯数字字符串，JS 对象会把这类 key 按数值自动重新排序，
  // 直接用 Object.keys 顺序会导致后报告的公司排到前面。
  const [companyOrder, setCompanyOrder] = useState([])
  const [companyMap, setCompanyMap] = useState({})

  const [loading, setLoading] = useState(false)

  async function handleSend(text) {
    const nextAgentMsgs = [...agentMessages, { role: 'user', content: text }]
    setDisplayMessages((d) => [...d, { role: 'user', text }])
    setLoading(true)

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: nextAgentMsgs }),
      })
      if (!res.ok) throw new Error(`后端返回状态码 ${res.status}`)
      const data = await res.json()

      setAgentMessages(data.messages || nextAgentMsgs)
      setDisplayMessages((d) => [...d, { role: 'assistant', text: data.reply }])

      const fresh = (data.trace || []).filter((t) => t.ok && t.result)
      if (fresh.length) {
        setCompanyMap((prev) => {
          const next = { ...prev }
          fresh.forEach((t) => { next[t.result.ticker] = t.result })
          return next
        })
        setCompanyOrder((prev) => {
          const next = [...prev]
          fresh.forEach((t) => {
            if (!next.includes(t.result.ticker)) next.push(t.result.ticker)
          })
          return next
        })
      }
    } catch (e) {
      setDisplayMessages((d) => [...d, { role: 'assistant', text: `出错了：${e.message}（后端是不是没启动？）` }])
    } finally {
      setLoading(false)
    }
  }

  const companies = companyOrder.map((t) => companyMap[t]).filter(Boolean)

  return (
    <div className="app-shell">
      <ChatPanel messages={displayMessages} onSend={handleSend} loading={loading} />
      <ReportPanel companies={companies} />
    </div>
  )
}
