import { useEffect, useState } from 'react'
import { haalKlantDetail } from '../api/klanten'
import type { KlantOverzicht } from '../types/klant'

interface Props {
  klantId: number
  onTerug: () => void
}

function KlantDetail({ klantId, onTerug }: Props) {
  const [klant, setKlant] = useState<KlantOverzicht | null>(null)
  const [laden, setLaden] = useState(true)
  const [fout, setFout] = useState<string | null>(null)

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
    <div>
      <button type="button" className="terug-knop" onClick={onTerug}>
        &larr; Terug naar klantenlijst
      </button>
      {laden && <p>Klantgegevens laden...</p>}
      {fout && (
        <p role="alert" className="foutmelding">
          {fout}
        </p>
      )}
      {klant && <KlantDetailInhoud klant={klant} />}
    </div>
  )
}

function KlantDetailInhoud({ klant }: { klant: KlantOverzicht }) {
  const openstaandeFacturen = klant.facturen.filter(
    (factuur) => factuur.status === 'open' || factuur.status === 'te_laat',
  )
  const recenteContactmomenten = [...klant.contactmomenten]
    .sort((a, b) => (b.aangemaakt_op ?? '').localeCompare(a.aangemaakt_op ?? ''))
    .slice(0, 5)

  return (
    <div>
      <h1>{klant.naam}</h1>
      <p>
        {klant.kvk_nummer ?? 'onbekend KvK-nummer'} — {klant.adres ?? 'geen adres bekend'}
      </p>

      <h2>Contracten en aansluitingen</h2>
      {klant.accounts.length === 0 && <p>Geen accounts bekend.</p>}
      {klant.accounts.map((account) => (
        <div key={account.id}>
          <h3>{account.naam}</h3>
          {account.contracten.length === 0 && <p>Geen contracten bekend.</p>}
          {account.contracten.map((contract) => (
            <div key={contract.id}>
              <p>
                Contract {contract.contractnummer} — status: {contract.status}
              </p>
              <ul>
                {contract.aansluitingen.map((aansluiting) => (
                  <li key={aansluiting.id}>
                    {aansluiting.type} ({aansluiting.ean_code}):{' '}
                    {aansluiting.metingen_samenvatting.totaal_verbruik}{' '}
                    {aansluiting.metingen_samenvatting.eenheid} over{' '}
                    {aansluiting.metingen_samenvatting.aantal_metingen} metingen
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      ))}

      <h2>Openstaande facturen</h2>
      {openstaandeFacturen.length === 0 ? (
        <p>Geen openstaande facturen.</p>
      ) : (
        <ul>
          {openstaandeFacturen.map((factuur) => (
            <li key={factuur.id}>
              {factuur.factuurnummer} — €{factuur.bedrag} — {factuur.status} ({factuur.datum})
            </li>
          ))}
        </ul>
      )}

      <h2>Recente contactmomenten</h2>
      {recenteContactmomenten.length === 0 ? (
        <p>Geen contactmomenten bekend.</p>
      ) : (
        <ul>
          {recenteContactmomenten.map((contactmoment) => (
            <li key={contactmoment.id}>
              {contactmoment.aangemaakt_op ?? 'onbekende datum'} —{' '}
              {contactmoment.samenvatting ?? 'geen samenvatting'} ({contactmoment.aantal_berichten}{' '}
              berichten)
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default KlantDetail
