import { useEffect, useState } from 'react'
import {
  haalAgentInstructie,
  haalDatamodel,
  haalVoorbeeldvragen,
  testVoorbeeldvraag,
  verwijderVoorbeeldvraag,
  voegVoorbeeldvraagToe,
  wijzigAgentInstructie,
  wijzigVoorbeeldvraag,
} from '../api/instellingen'
import type { TabelMetadata, VoorbeeldVraag, VoorbeeldVraagTestResultaat } from '../types/instellingen'
import ArchitectuurOverzicht from './ArchitectuurOverzicht'
import DatamodelErd from './DatamodelErd'
import ResultaatTabel from './ResultaatTabel'

function InstellingenScherm() {
  const [instructieId, setInstructieId] = useState<number | null>(null)
  const [instructie, setInstructie] = useState('')
  const [laden, setLaden] = useState(true)
  const [laadFout, setLaadFout] = useState<string | null>(null)
  const [opslaanBezig, setOpslaanBezig] = useState(false)
  const [opslaanFout, setOpslaanFout] = useState<string | null>(null)
  const [opgeslagen, setOpgeslagen] = useState(false)

  const [voorbeeldvragen, setVoorbeeldvragen] = useState<VoorbeeldVraag[]>([])
  const [nieuweVraag, setNieuweVraag] = useState('')
  const [nieuweSql, setNieuweSql] = useState('')
  const [vraagFout, setVraagFout] = useState<string | null>(null)

  const [datamodel, setDatamodel] = useState<TabelMetadata[]>([])
  const [datamodelFout, setDatamodelFout] = useState<string | null>(null)

  useEffect(() => {
    let actief = true
    Promise.all([haalAgentInstructie(), haalVoorbeeldvragen(), haalDatamodel()])
      .then(([huidigeInstructie, vragen, tabellen]) => {
        if (!actief) return
        setInstructieId(huidigeInstructie?.id ?? null)
        setInstructie(huidigeInstructie?.instructie ?? '')
        setVoorbeeldvragen(vragen)
        setDatamodel(tabellen)
      })
      .catch(() => {
        if (actief) setLaadFout('Instellingen konden niet geladen worden. Controleer of de API bereikbaar is.')
      })
      .finally(() => {
        if (actief) setLaden(false)
      })
    return () => {
      actief = false
    }
  }, [])

  async function bewaarInstructie(e: React.FormEvent) {
    e.preventDefault()
    setOpslaanBezig(true)
    setOpslaanFout(null)
    setOpgeslagen(false)
    try {
      const bijgewerkt = await wijzigAgentInstructie(instructie)
      setInstructieId(bijgewerkt.id)
      setInstructie(bijgewerkt.instructie)
      setOpgeslagen(true)
    } catch (fout) {
      setOpslaanFout(fout instanceof Error ? fout.message : 'Opslaan is mislukt.')
    } finally {
      setOpslaanBezig(false)
    }
  }

  async function voegVraagToe(e: React.FormEvent) {
    e.preventDefault()
    setVraagFout(null)
    try {
      const toegevoegd = await voegVoorbeeldvraagToe(nieuweVraag, nieuweSql)
      setVoorbeeldvragen((prev) => [...prev, toegevoegd])
      setNieuweVraag('')
      setNieuweSql('')
    } catch (fout) {
      setVraagFout(fout instanceof Error ? fout.message : 'Toevoegen is mislukt.')
    }
  }

  async function verwijderVraag(id: number) {
    try {
      await verwijderVoorbeeldvraag(id)
      setVoorbeeldvragen((prev) => prev.filter((v) => v.id !== id))
    } catch (fout) {
      setVraagFout(fout instanceof Error ? fout.message : 'Verwijderen is mislukt.')
    }
  }

  function werkVraagBij(bijgewerkt: VoorbeeldVraag) {
    setVoorbeeldvragen((prev) => prev.map((v) => (v.id === bijgewerkt.id ? bijgewerkt : v)))
  }

  if (laden) {
    return <p>Instellingen laden...</p>
  }

  if (laadFout) {
    return (
      <p role="alert" className="foutmelding">
        {laadFout}
      </p>
    )
  }

  return (
    <div className="instellingen-scherm">
      <h1>Instellingen</h1>

      <section className="instellingen-sectie">
        <h2>Agentinstructie</h2>
        <form onSubmit={bewaarInstructie}>
          <textarea
            className="agentinstructie-veld"
            value={instructie}
            onChange={(e) => {
              setInstructie(e.target.value)
              setOpgeslagen(false)
            }}
            rows={6}
            aria-label="Agentinstructie"
            disabled={opslaanBezig}
          />
          {opslaanFout && (
            <p role="alert" className="foutmelding">
              {opslaanFout}
            </p>
          )}
          {opgeslagen && !opslaanFout && <p className="instellingen-bevestiging">Opgeslagen.</p>}
          <button type="submit" className="primaire-knop" disabled={opslaanBezig}>
            Opslaan
          </button>
        </form>
      </section>

      <section className="instellingen-sectie">
        <h2>Voorbeeldvragen</h2>
        {voorbeeldvragen.length === 0 ? (
          <p className="leeg-bericht">Nog geen voorbeeldvragen.</p>
        ) : (
          <ul className="voorbeeldvragen-lijst">
            {voorbeeldvragen.map((v) => (
              <VoorbeeldVraagRij
                key={v.id}
                voorbeeldvraag={v}
                onBijgewerkt={werkVraagBij}
                onVerwijderen={() => verwijderVraag(v.id)}
              />
            ))}
          </ul>
        )}

        <form onSubmit={voegVraagToe} className="voorbeeldvraag-invoer">
          <input
            type="text"
            className="voorbeeldvraag-veld"
            placeholder="Vraag"
            value={nieuweVraag}
            onChange={(e) => setNieuweVraag(e.target.value)}
            aria-label="Nieuwe voorbeeldvraag"
          />
          <textarea
            className="voorbeeldvraag-veld voorbeeldvraag-sql-veld"
            placeholder="Voorbeeld-SQL"
            value={nieuweSql}
            onChange={(e) => setNieuweSql(e.target.value)}
            rows={2}
            aria-label="Voorbeeld-SQL"
          />
          {vraagFout && (
            <p role="alert" className="foutmelding">
              {vraagFout}
            </p>
          )}
          <button type="submit" className="primaire-knop" disabled={!nieuweVraag.trim() || !nieuweSql.trim()}>
            Toevoegen
          </button>
        </form>
      </section>

      <section className="instellingen-sectie">
        <h2>Datamodel</h2>
        {datamodelFout && (
          <p role="alert" className="foutmelding">
            {datamodelFout}
          </p>
        )}
        {datamodel.length === 0 ? (
          <p className="leeg-bericht">Geen metadata beschikbaar.</p>
        ) : (
          <DatamodelErd tabellen={datamodel} />
        )}
      </section>

      <section className="instellingen-sectie">
        <h2>Architectuur</h2>
        <ArchitectuurOverzicht />
      </section>
    </div>
  )
}

function VoorbeeldVraagRij({
  voorbeeldvraag,
  onBijgewerkt,
  onVerwijderen,
}: {
  voorbeeldvraag: VoorbeeldVraag
  onBijgewerkt: (bijgewerkt: VoorbeeldVraag) => void
  onVerwijderen: () => void
}) {
  const [bewerken, setBewerken] = useState(false)
  const [vraag, setVraag] = useState(voorbeeldvraag.vraag)
  const [sql, setSql] = useState(voorbeeldvraag.voorbeeld_sql)
  const [opslaanBezig, setOpslaanBezig] = useState(false)
  const [fout, setFout] = useState<string | null>(null)

  const [testBezig, setTestBezig] = useState(false)
  const [testResultaat, setTestResultaat] = useState<VoorbeeldVraagTestResultaat | null>(null)
  const [testFout, setTestFout] = useState<string | null>(null)

  function startBewerken() {
    setVraag(voorbeeldvraag.vraag)
    setSql(voorbeeldvraag.voorbeeld_sql)
    setFout(null)
    setBewerken(true)
  }

  async function opslaan() {
    setOpslaanBezig(true)
    setFout(null)
    try {
      const bijgewerkt = await wijzigVoorbeeldvraag(voorbeeldvraag.id, vraag, sql)
      onBijgewerkt(bijgewerkt)
      setBewerken(false)
    } catch (e) {
      setFout(e instanceof Error ? e.message : 'Opslaan is mislukt.')
    } finally {
      setOpslaanBezig(false)
    }
  }

  async function testen() {
    setTestBezig(true)
    setTestFout(null)
    setTestResultaat(null)
    try {
      const resultaat = await testVoorbeeldvraag(voorbeeldvraag.id)
      setTestResultaat(resultaat)
    } catch (e) {
      setTestFout(e instanceof Error ? e.message : 'Testen is mislukt.')
    } finally {
      setTestBezig(false)
    }
  }

  if (bewerken) {
    return (
      <li className="voorbeeldvraag-item voorbeeldvraag-item-bewerken">
        <input
          type="text"
          className="voorbeeldvraag-veld"
          value={vraag}
          onChange={(e) => setVraag(e.target.value)}
          aria-label="Vraag bewerken"
        />
        <textarea
          className="voorbeeldvraag-veld voorbeeldvraag-sql-veld"
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          rows={2}
          aria-label="Voorbeeld-SQL bewerken"
        />
        {fout && (
          <p role="alert" className="foutmelding">
            {fout}
          </p>
        )}
        <div className="voorbeeldvraag-acties">
          <button type="button" className="primaire-knop" onClick={opslaan} disabled={opslaanBezig}>
            Opslaan
          </button>
          <button type="button" className="secundaire-knop" onClick={() => setBewerken(false)} disabled={opslaanBezig}>
            Annuleren
          </button>
        </div>
      </li>
    )
  }

  return (
    <li className="voorbeeldvraag-item">
      <div className="voorbeeldvraag-inhoud">
        <strong>{voorbeeldvraag.vraag}</strong>
        <pre>{voorbeeldvraag.voorbeeld_sql}</pre>
      </div>
      <div className="voorbeeldvraag-acties">
        <button type="button" className="secundaire-knop" onClick={startBewerken}>
          Wijzigen
        </button>
        <button type="button" className="secundaire-knop" onClick={testen} disabled={testBezig}>
          {testBezig ? 'Bezig...' : 'Testen'}
        </button>
        <button
          type="button"
          className="verwijder-knop"
          onClick={onVerwijderen}
          aria-label={`Verwijder voorbeeldvraag ${voorbeeldvraag.id}`}
        >
          Verwijderen
        </button>
      </div>
      {testFout && (
        <p role="alert" className="foutmelding">
          {testFout}
        </p>
      )}
      {testResultaat && (
        <div className="voorbeeldvraag-testresultaat">
          <ResultaatTabel rijen={testResultaat.rijen} />
        </div>
      )}
    </li>
  )
}

export default InstellingenScherm
