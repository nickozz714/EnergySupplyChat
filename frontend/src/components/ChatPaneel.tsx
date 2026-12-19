import { useState } from 'react'
import { stelVraag } from '../api/chat'
import type { ChatBericht } from '../types/chat'
import ResultaatTabel from './ResultaatTabel'
import StaafGrafiek from './StaafGrafiek'

interface Props {
  titel: string
  klantId?: number
  volledigeHoogte?: boolean
}

function ChatPaneel({ titel, klantId, volledigeHoogte }: Props) {
  const [sessieId] = useState(() => crypto.randomUUID())
  const [berichten, setBerichten] = useState<ChatBericht[]>([])
  const [vraag, setVraag] = useState('')
  const [bezig, setBezig] = useState(false)
  const [fout, setFout] = useState<string | null>(null)

  async function verstuur(e: React.FormEvent) {
    e.preventDefault()
    const huidigeVraag = vraag.trim()
    if (!huidigeVraag || bezig) return

    setBerichten((prev) => [...prev, { afzender: 'gebruiker', tekst: huidigeVraag }])
    setVraag('')
    setBezig(true)
    setFout(null)

    try {
      const antwoord = await stelVraag(huidigeVraag, sessieId, klantId)
      setBerichten((prev) => [
        ...prev,
        {
          afzender: 'agent',
          tekst: antwoord.tekst,
          tabel: antwoord.tabel,
          grafiek: antwoord.grafiek,
        },
      ])
    } catch (err) {
      const isNetwerkfout = err instanceof TypeError
      setFout(
        isNetwerkfout
          ? 'Het antwoord kon niet opgehaald worden. Controleer of de API bereikbaar is.'
          : err instanceof Error
            ? err.message
            : 'Het antwoord kon niet opgehaald worden.',
      )
    } finally {
      setBezig(false)
    }
  }

  return (
    <div className={`chat-paneel${volledigeHoogte ? ' chat-paneel--vol-scherm' : ''}`}>
      <h2>{titel}</h2>
      <div className="chat-geschiedenis">
        {berichten.length === 0 && (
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
        {berichten.map((bericht, i) => (
          <div key={i} className={`chat-bericht chat-bericht-${bericht.afzender}`}>
            <p>{bericht.tekst}</p>
            {bericht.tabel && bericht.tabel.length > 0 && <ResultaatTabel rijen={bericht.tabel} />}
            {bericht.grafiek && (
              <StaafGrafiek
                labels={bericht.grafiek.labels}
                waarden={bericht.grafiek.waarden}
                eenheid={bericht.grafiek.eenheid}
              />
            )}
          </div>
        ))}
        {bezig && <p className="chat-bezig">Bezig met antwoorden...</p>}
      </div>
      {fout && (
        <p role="alert" className="foutmelding">
          {fout}
        </p>
      )}
      <form className="chat-invoer" onSubmit={verstuur}>
        <input
          type="text"
          placeholder="Stel een vraag..."
          value={vraag}
          onChange={(e) => setVraag(e.target.value)}
          aria-label="Chatvraag"
          disabled={bezig}
        />
        <button type="submit" disabled={bezig || !vraag.trim()}>
          Verstuur
        </button>
      </form>
    </div>
  )
}

export default ChatPaneel
