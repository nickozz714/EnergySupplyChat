import { useState } from 'react'
import './App.css'
import KlantenLijst from './components/KlantenLijst'
import KlantDetail from './components/KlantDetail'
import ChatPaneel from './components/ChatPaneel'
import InstellingenScherm from './components/InstellingenScherm'

type Weergave = 'chat' | 'klanten' | 'instellingen'

function App() {
  const [weergave, setWeergave] = useState<Weergave>('chat')
  const [geselecteerdeKlantId, setGeselecteerdeKlantId] = useState<number | null>(null)

  return (
    <div className="app">
      <header className="app-header">
        <span className="app-merk">EnergySupplyChat</span>
        <nav className="hoofdnavigatie">
          <button
            type="button"
            className={weergave === 'chat' ? 'nav-actief' : ''}
            onClick={() => setWeergave('chat')}
          >
            Algemene chat
          </button>
          <button
            type="button"
            className={weergave === 'klanten' ? 'nav-actief' : ''}
            onClick={() => setWeergave('klanten')}
          >
            Klanten
          </button>
          <button
            type="button"
            className={weergave === 'instellingen' ? 'nav-actief' : ''}
            onClick={() => setWeergave('instellingen')}
          >
            Instellingen
          </button>
        </nav>
      </header>

      {weergave === 'chat' && <ChatPaneel titel="Vraag over het klantenbestand" volledigeHoogte />}

      {weergave === 'klanten' &&
        (geselecteerdeKlantId === null ? (
          <KlantenLijst onSelecteer={setGeselecteerdeKlantId} />
        ) : (
          <KlantDetail
            klantId={geselecteerdeKlantId}
            onTerug={() => setGeselecteerdeKlantId(null)}
          />
        ))}

      {weergave === 'instellingen' && <InstellingenScherm />}
    </div>
  )
}

export default App
