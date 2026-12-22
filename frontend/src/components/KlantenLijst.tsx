import { useCallback, useEffect, useState } from 'react'
import { haalKlanten } from '../api/customers'
import type { CustomerSummary } from '../types/customer'

interface Props {
  onSelecteer: (id: number) => void
}

function KlantenLijst({ onSelecteer }: Props) {
  const [klanten, setKlanten] = useState<CustomerSummary[]>([])
  const [laden, setLaden] = useState(true)
  const [fout, setFout] = useState<string | null>(null)
  const [zoekterm, setZoekterm] = useState('')

  const laadKlanten = useCallback(() => {
    let actief = true
    setLaden(true)
    setFout(null)
    haalKlanten()
      .then((data) => {
        if (actief) setKlanten(data)
      })
      .catch(() => {
        if (actief) {
          setFout('Klantenlijst kon niet geladen worden. Controleer of de API bereikbaar is.')
        }
      })
      .finally(() => {
        if (actief) setLaden(false)
      })
    return () => {
      actief = false
    }
  }, [])

  useEffect(() => laadKlanten(), [laadKlanten])

  if (laden) {
    return <p>Klanten laden...</p>
  }

  if (fout) {
    return (
      <div>
        <p role="alert" className="foutmelding">
          {fout}
        </p>
        <button type="button" onClick={laadKlanten}>
          Opnieuw proberen
        </button>
      </div>
    )
  }

  const gefilterd = klanten.filter((klant) =>
    klant.name.toLowerCase().includes(zoekterm.trim().toLowerCase()),
  )

  return (
    <div>
      <h1>Klanten</h1>
      <input
        type="text"
        className="zoekveld"
        placeholder="Zoek op klantnaam..."
        value={zoekterm}
        onChange={(e) => setZoekterm(e.target.value)}
        aria-label="Zoek op klantnaam"
      />
      {gefilterd.length === 0 ? (
        <p>Geen klanten gevonden.</p>
      ) : (
        <ul className="klantenlijst">
          {gefilterd.map((klant) => (
            <li key={klant.id}>
              <button type="button" onClick={() => onSelecteer(klant.id)}>
                <strong>{klant.name}</strong>
                <span>{klant.chamber_of_commerce_number ?? 'onbekend KvK-nummer'}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default KlantenLijst
