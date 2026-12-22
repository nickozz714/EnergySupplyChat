import { useEffect, useState } from 'react'
import { haalAansluitingMetingen, haalContactmomentBerichten, haalKlantDetail } from '../api/customers'
import type {
  ConnectionOverview,
  InteractionMessage,
  InteractionOverview,
  CustomerOverview,
  ReadingOverview,
} from '../types/customer'
import ChatPaneel from './ChatPaneel'
import StaafGrafiek from './StaafGrafiek'

interface Props {
  klantId: number
  onTerug: () => void
}

function KlantDetail({ klantId, onTerug }: Props) {
  const [klant, setKlant] = useState<CustomerOverview | null>(null)
  const [laden, setLaden] = useState(true)
  const [fout, setFout] = useState<string | null>(null)
  const [chatOpen, setChatOpen] = useState(false)

  useEffect(() => {
    let actief = true
    setLaden(true)
    setFout(null)
    setKlant(null)
    haalKlantDetail(klantId)
      .then((data) => {
        if (actief) setKlant(data)
      })
      .catch(() => {
        if (actief) {
          setFout('Klantgegevens konden niet geladen worden. Controleer of de API bereikbaar is.')
        }
      })
      .finally(() => {
        if (actief) setLaden(false)
      })
    return () => {
      actief = false
    }
  }, [klantId])

  return (
    <div className="klant-detail-layout">
      <div className="klant-detail-chat-kolom">
        <button
          type="button"
          className="chat-uitklap-knop"
          onClick={() => setChatOpen((open) => !open)}
          aria-expanded={chatOpen}
        >
          {chatOpen ? 'Verberg klantvragen' : 'Vraag stellen over deze klant'}
          <span aria-hidden="true">{chatOpen ? ' ▴' : ' ▸'}</span>
        </button>
        {chatOpen && <ChatPaneel titel="Vraag over deze klant" klantId={klantId} />}
      </div>
      <div className="klant-detail-kolom">
        <button type="button" className="terug-knop" onClick={onTerug}>
          ← Terug naar klantenlijst
        </button>
        {laden && <p>Klantgegevens laden...</p>}
        {fout && (
          <p role="alert" className="foutmelding">
            {fout}
          </p>
        )}
        {klant && <KlantDetailInhoud klant={klant} klantId={klantId} />}
      </div>
    </div>
  )
}

function formatGetal(waarde: string): string {
  const getal = Number(waarde)
  if (Number.isNaN(getal)) return waarde
  return getal.toLocaleString('nl-NL', { maximumFractionDigits: 1 })
}

function formatBedrag(waarde: string): string {
  const getal = Number(waarde)
  if (Number.isNaN(getal)) return waarde
  return getal.toLocaleString('nl-NL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatTijdstip(waarde: string | null): string {
  if (!waarde) return 'onbekend tijdstip'
  const datum = new Date(waarde)
  if (Number.isNaN(datum.getTime())) return waarde
  return datum.toLocaleString('nl-NL', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const SECTOR_LABELS: Record<string, string> = {
  industry: 'Industrie',
  office: 'Kantoor',
  retail: 'Retail',
  logistics: 'Logistiek',
  hospitality: 'Horeca',
  agriculture: 'Agrarisch',
}

function KlantDetailInhoud({ klant, klantId }: { klant: CustomerOverview; klantId: number }) {
  const openstaandeFacturen = klant.invoices.filter(
    (factuur) => factuur.status === 'open' || factuur.status === 'overdue',
  )
  const recenteContactmomenten = [...klant.interactions]
    .sort((a, b) => (b.created_at ?? '').localeCompare(a.created_at ?? ''))
    .slice(0, 5)

  return (
    <div>
      <div className="klant-header">
        <h1>{klant.name}</h1>
        <p>
          {klant.chamber_of_commerce_number ?? 'onbekend KvK-nummer'} — {klant.address ?? 'geen adres bekend'}
          {klant.city ? ` (${klant.city}${klant.province ? ', ' + klant.province : ''})` : ''}
        </p>
        <div className="klant-sector-rij">
          <span className="sector-badge">{SECTOR_LABELS[klant.sector] ?? klant.sector}</span>
        </div>
      </div>

      <div className="klant-sectie">
        <h2>Contracten en aansluitingen</h2>
        {klant.accounts.length === 0 && <p className="leeg-bericht">Geen accounts bekend.</p>}
        {klant.accounts.map((account) => (
          <div key={account.id} className="account-kaart">
            <h3>{account.name}</h3>
            {account.contracts.length === 0 && (
              <p className="leeg-bericht">Geen contracten bekend.</p>
            )}
            {account.contracts.map((contract) => (
              <div key={contract.id} className="contract-blok">
                <div className="contract-kop">
                  <span>Contract {contract.contract_number}</span>
                  <span className={`contract-type-badge contract-type-badge-${contract.type}`}>
                    {contract.type}
                  </span>
                  <span className={`status-badge status-badge-${contract.status}`}>
                    {contract.status}
                  </span>
                  <span className="contract-periode">
                    {contract.start_date}
                    {contract.end_date ? ` t/m ${contract.end_date}` : ' (doorlopend)'}
                  </span>
                </div>
                <ul className="aansluitingen-lijst">
                  {contract.connections.map((aansluiting) => (
                    <AansluitingRij key={aansluiting.id} klantId={klantId} aansluiting={aansluiting} />
                  ))}
                </ul>
              </div>
            ))}
          </div>
        ))}
      </div>

      <div className="klant-sectie">
        <h2>Openstaande facturen</h2>
        {openstaandeFacturen.length === 0 ? (
          <p className="leeg-bericht">Geen openstaande facturen.</p>
        ) : (
          <ul className="facturen-lijst">
            {openstaandeFacturen.map((factuur) => (
              <li key={factuur.id} className="factuur-item">
                <span>
                  {factuur.invoice_number} ({factuur.period_from} t/m {factuur.period_to})
                </span>
                <span className="factuur-bedrag">
                  &euro;{formatBedrag(factuur.amount)}
                </span>
                <span className={`status-badge status-badge-${factuur.status}`}>
                  {factuur.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="klant-sectie">
        <h2>Recente contactmomenten</h2>
        {recenteContactmomenten.length === 0 ? (
          <p className="leeg-bericht">Geen contactmomenten bekend.</p>
        ) : (
          <ul className="contactmomenten-lijst">
            {recenteContactmomenten.map((contactmoment) => (
              <ContactmomentRij key={contactmoment.id} klantId={klantId} contactmoment={contactmoment} />
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

function AansluitingRij({ klantId, aansluiting }: { klantId: number; aansluiting: ConnectionOverview }) {
  const [open, setOpen] = useState(false)
  const [metingen, setMetingen] = useState<ReadingOverview[] | null>(null)
  const [laden, setLaden] = useState(false)
  const [fout, setFout] = useState<string | null>(null)

  function toggel() {
    const nieuweStaat = !open
    setOpen(nieuweStaat)
    if (nieuweStaat && metingen === null && !laden) {
      setLaden(true)
      setFout(null)
      haalAansluitingMetingen(klantId, aansluiting.id)
        .then(setMetingen)
        .catch(() => setFout('Metingen konden niet geladen worden.'))
        .finally(() => setLaden(false))
    }
  }

  return (
    <li className="aansluiting-item">
      <div className="aansluiting-item-rij">
        <span className={`aansluiting-type-badge aansluiting-type-${aansluiting.type}`}>
          {aansluiting.type}
        </span>
        <span className="aansluiting-ean">{aansluiting.ean_code}</span>
        <span>
          {formatGetal(aansluiting.reading_summary.total_consumption)}{' '}
          {aansluiting.reading_summary.unit} over{' '}
          {aansluiting.reading_summary.reading_count} metingen
        </span>
        <button type="button" className="metingen-toon-knop" onClick={toggel}>
          {open ? 'Verberg metingen' : 'Toon metingen'}
        </button>
      </div>
      {(aansluiting.has_solar_panels || aansluiting.has_home_battery) && (
        <div className="duurzaam-badges">
          {aansluiting.has_solar_panels && (
            <span className="duurzaam-badge duurzaam-badge-zon">☀ Zonnepanelen</span>
          )}
          {aansluiting.has_home_battery && (
            <span className="duurzaam-badge duurzaam-badge-batterij">🔋 Batterij</span>
          )}
        </div>
      )}
      {open && (
        <div className="metingen-blok">
          {laden && <p className="leeg-bericht">Metingen laden...</p>}
          {fout && (
            <p role="alert" className="foutmelding">
              {fout}
            </p>
          )}
          {metingen && metingen.length === 0 && <p className="leeg-bericht">Geen metingen bekend.</p>}
          {metingen && metingen.length > 0 && (
            <StaafGrafiek
              labels={metingen.map((m) => formatTijdstip(m.timestamp))}
              waarden={metingen.map((m) => Number(m.value))}
              eenheid={metingen[0].unit}
            />
          )}
        </div>
      )}
    </li>
  )
}

function ContactmomentRij({
  klantId,
  contactmoment,
}: {
  klantId: number
  contactmoment: InteractionOverview
}) {
  const [open, setOpen] = useState(false)
  const [berichten, setBerichten] = useState<InteractionMessage[] | null>(null)
  const [laden, setLaden] = useState(false)
  const [fout, setFout] = useState<string | null>(null)

  function toggel() {
    const nieuweStaat = !open
    setOpen(nieuweStaat)
    if (nieuweStaat && berichten === null && !laden) {
      setLaden(true)
      setFout(null)
      haalContactmomentBerichten(klantId, contactmoment.id)
        .then(setBerichten)
        .catch(() => setFout('Berichten konden niet geladen worden.'))
        .finally(() => setLaden(false))
    }
  }

  return (
    <li className="contactmoment-item">
      <button type="button" className="contactmoment-rij-knop" onClick={toggel} aria-expanded={open}>
        <span className="contactmoment-datum">{formatTijdstip(contactmoment.created_at)}</span>
        <span className="contactmoment-samenvatting">
          {contactmoment.summary ?? 'geen samenvatting'}
        </span>
        <span className="contactmoment-aantal">{contactmoment.message_count} berichten</span>
      </button>
      {open && (
        <div className="contactmoment-berichten">
          {laden && <p className="leeg-bericht">Berichten laden...</p>}
          {fout && (
            <p role="alert" className="foutmelding">
              {fout}
            </p>
          )}
          {berichten?.map((bericht, i) => (
            <div key={i} className={`chat-bericht chat-bericht-${bericht.sender}`}>
              <p>{bericht.text}</p>
            </div>
          ))}
        </div>
      )}
    </li>
  )
}

export default KlantDetail
