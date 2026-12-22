import { useState } from 'react'
import { stelVraag } from '../api/chat'
import type { ChatMessage } from '../types/chat'
import ResultTable from './ResultTable'
import BarChart from './BarChart'

interface Props {
  title: string
  customerId?: number
  fullHeight?: boolean
}

function ChatPanel({ title, customerId, fullHeight }: Props) {
  const [sessionId] = useState(() => crypto.randomUUID())
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [question, setQuestion] = useState('')
  const [isBusy, setIsBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion || isBusy) return

    setMessages((prev) => [...prev, { sender: 'user', text: trimmedQuestion }])
    setQuestion('')
    setIsBusy(true)
    setError(null)

    try {
      const answer = await stelVraag(trimmedQuestion, sessionId, customerId)
      setMessages((prev) => [
        ...prev,
        {
          sender: 'agent',
          text: answer.text,
          table: answer.table,
          chart: answer.chart,
        },
      ])
    } catch (err) {
      const isNetworkError = err instanceof TypeError
      setError(
        isNetworkError
          ? 'Het antwoord kon niet opgehaald worden. Controleer of de API bereikbaar is.'
          : err instanceof Error
            ? err.message
            : 'Het antwoord kon niet opgehaald worden.',
      )
    } finally {
      setIsBusy(false)
    }
  }

  return (
    <div className={`chat-paneel${fullHeight ? ' chat-paneel--vol-scherm' : ''}`}>
      <h2>{title}</h2>
      <div className="chat-geschiedenis">
        {messages.length === 0 && (
          <div className="chat-leeg">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 20l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"
              />
            </svg>
            <p>Stel hieronder een vraag om te beginnen.</p>
          </div>
        )}
        {messages.map((message, i) => (
          <div key={i} className={`chat-bericht chat-bericht-${message.sender}`}>
            <p>{message.text}</p>
            {message.table && message.table.length > 0 && <ResultTable rows={message.table} />}
            {message.chart && (
              <BarChart
                labels={message.chart.labels}
                values={message.chart.waarden}
                unit={message.chart.eenheid}
              />
            )}
          </div>
        ))}
        {isBusy && <p className="chat-bezig">Bezig met antwoorden...</p>}
      </div>
      {error && (
        <p role="alert" className="foutmelding">
          {error}
        </p>
      )}
      <form className="chat-invoer" onSubmit={handleSubmit}>
        <input
          type="text"
          placeholder="Stel een vraag..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          aria-label="Chatvraag"
          disabled={isBusy}
        />
        <button type="submit" disabled={isBusy || !question.trim()}>
          Verstuur
        </button>
      </form>
    </div>
  )
}

export default ChatPanel
