import { useEffect, useState } from 'react'
import { haalAansluitingMetingen, haalContactmomentBerichten, haalKlantDetail } from '../api/klanten'
import type {
  AansluitingOverzicht,
  ContactmomentBericht,
  ContactmomentOverzicht,
  KlantOverzicht,
  MetingOverzicht,
} from '../types/klant'
import ChatPaneel from './ChatPaneel'
import StaafGrafiek from './StaafGrafiek'

interface Props {
  klantId: number
  onTerug: () => void
}

function KlantDetail({ klantId, onTerug }: Props) {
  const [klant, setKlant] = useState<KlantOverzicht | null>(null)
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
  industrie: 'Industrie',
  kantoor: 'Kantoor',
  retail: 'Retail',
  logistiek: 'Logistiek',
  horeca: 'Horeca',
  agrarisch: 'Agrarisch',
}

function KlantDetailInhoud({ klant, klantId }: { klant: KlantOverzicht; klantId: number }) {
  const openstaandeFacturen = klant.facturen.filter(
    (factuur) => factuur.status === 'open' || factuur.status === 'te_laat',
  )
  const recenteContactmomenten = [...klant.contactmomenten]
    .sort((a, b) => (b.aangemaakt_op ?? '').localeCompare(a.aangemaakt_op ?? ''))
    .slice(0, 5)

  return (
    <div>
      <div className="klant-header">
        <h1>{klant.naam}</h1>
        <p>
          {klant.kvk_nummer ?? 'onbekend KvK-nummer'} — {klant.adres ?? 'geen adres bekend'}
          {klant.plaats ? ` (${klant.plaats}${klant.provincie ? ', ' + klant.provincie : ''})` : ''}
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
            <h3>{account.naam}</h3>
            {account.contracten.length === 0 && (
              <p className="leeg-bericht">Geen contracten bekend.</p>
            )}
            {account.contracten.map((contract) => (
              <div key={contract.id} className="contract-blok">
                <div className="contract-kop">
                  <span>Contract {contract.contractnummer}</span>
                  <span className={`contract-type-badge contract-type-badge-${contract.type}`}>
                    {contract.type}
                  </span>
                  <span className={`status-badge status-badge-${contract.status}`}>
                    {contract.status}
                  </span>
                  <span className="contract-periode">
                    {contract.startdatum}
                    {contract.einddatum ? ` t/m ${contract.einddatum}` : ' (doorlopend)'}
                  </span>
                </div>
                <ul className="aansluitingen-lijst">
                  {contract.aansluitingen.map((aansluiting) => (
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
                  {factuur.factuurnummer} ({factuur.periode_van} t/m {factuur.periode_tot})
                </span>
                <span className="factuur-bedrag">
                  &euro;{formatBedrag(factuur.bedrag)}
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

function AansluitingRij({ klantId, aansluiting }: { klantId: number; aansluiting: AansluitingOverzicht }) {
  const [open, setOpen] = useState(false)
  const [metingen, setMetingen] = useState<MetingOverzicht[] | null>(null)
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
          {formatGetal(aansluiting.metingen_samenvatting.totaal_verbruik)}{' '}
          {aansluiting.metingen_samenvatting.eenheid} over{' '}
          {aansluiting.metingen_samenvatting.aantal_metingen} metingen
        </span>
        <button type="button" className="metingen-toon-knop" onClick={toggel}>
          {open ? 'Verberg metingen' : 'Toon metingen'}
        </button>
      </div>
      {(aansluiting.heeft_zonnepanelen || aansluiting.heeft_thuisbatterij) && (
        <div className="duurzaam-badges">
          {aansluiting.heeft_zonnepanelen && (
            <span className="duurzaam-badge duurzaam-badge-zon">☀ Zonnepanelen</span>
          )}
          {aansluiting.heeft_thuisbatterij && (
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
              labels={metingen.map((m) => formatTijdstip(m.tijdstip))}
              waarden={metingen.map((m) => Number(m.waarde))}
              eenheid={metingen[0].eenheid}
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
  contactmoment: ContactmomentOverzicht
}) {
  const [open, setOpen] = useState(false)
  const [berichten, setBerichten] = useState<ContactmomentBericht[] | null>(null)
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
        <span className="contactmoment-datum">{formatTijdstip(contactmoment.aangemaakt_op)}</span>
        <span className="contactmoment-samenvatting">
          {contactmoment.samenvatting ?? 'geen samenvatting'}
        </span>
        <span className="contactmoment-aantal">{contactmoment.aantal_berichten} berichten</span>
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
            <div key={i} className={`chat-bericht chat-bericht-${bericht.afzender}`}>
              <p>{bericht.tekst}</p>
            </div>
          ))}
        </div>
      )}
    </li>
  )
}

export default KlantDetail
