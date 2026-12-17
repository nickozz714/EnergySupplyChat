import { useState } from 'react'
import './App.css'
import KlantenLijst from './components/KlantenLijst'
import KlantDetail from './components/KlantDetail'

function App() {
  const [geselecteerdeKlantId, setGeselecteerdeKlantId] = useState<number | null>(null)

  return (
    <div className="app">
      {geselecteerdeKlantId === null ? (
        <KlantenLijst onSelecteer={setGeselecteerdeKlantId} />
      ) : (
        <KlantDetail
          klantId={geselecteerdeKlantId}
          onTerug={() => setGeselecteerdeKlantId(null)}
        />
      )}
    </div>
  )
}

export default App
