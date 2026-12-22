import { useEffect, useState } from 'react'
import { haalAansluitingMetingen, haalContactmomentBerichten, haalKlantDetail } from '../api/customers'
import type {
  ConnectionOverview,
  InteractionMessage,
  InteractionOverview,
  CustomerOverview,
  ReadingOverview,
} from '../types/customer'
import ChatPanel from './ChatPanel'
import BarChart from './BarChart'

interface Props {
  customerId: number
  onBack: () => void
}

function CustomerDetail({ customerId, onBack }: Props) {
  const [customer, setCustomer] = useState<CustomerOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isChatOpen, setIsChatOpen] = useState(false)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)
    setCustomer(null)
    haalKlantDetail(customerId)
      .then((data) => {
        if (active) setCustomer(data)
      })
      .catch(() => {
        if (active) {
          setError('Klantgegevens konden niet geladen worden. Controleer of de API bereikbaar is.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [customerId])

  return (
    <div className="klant-detail-layout">
      <div className="klant-detail-chat-kolom">
        <button
          type="button"
          className="chat-uitklap-knop"
          onClick={() => setIsChatOpen((open) => !open)}
          aria-expanded={isChatOpen}
        >
          {isChatOpen ? 'Verberg klantvragen' : 'Vraag stellen over deze klant'}
          <span aria-hidden="true">{isChatOpen ? ' ▴' : ' ▸'}</span>
        </button>
        {isChatOpen && <ChatPanel title="Vraag over deze klant" customerId={customerId} />}
      </div>
      <div className="klant-detail-kolom">
        <button type="button" className="terug-knop" onClick={onBack}>
          ← Terug naar klantenlijst
        </button>
        {loading && <p>Klantgegevens laden...</p>}
        {error && (
          <p role="alert" className="foutmelding">
            {error}
          </p>
        )}
        {customer && <CustomerDetailContent customer={customer} customerId={customerId} />}
      </div>
    </div>
  )
}

function formatNumber(value: string): string {
  const num = Number(value)
  if (Number.isNaN(num)) return value
  return num.toLocaleString('nl-NL', { maximumFractionDigits: 1 })
}

function formatAmount(value: string): string {
  const num = Number(value)
  if (Number.isNaN(num)) return value
  return num.toLocaleString('nl-NL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatTimestamp(value: string | null): string {
  if (!value) return 'onbekend tijdstip'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('nl-NL', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const SECTOR_LABELS: Record<string, string> = {
  industry: 'Industrie',
  office: 'Kantoor',
  retail: 'Retail',
  logistics: 'Logistiek',
  hospitality: 'Horeca',
  agriculture: 'Agrarisch',
}

function CustomerDetailContent({ customer, customerId }: { customer: CustomerOverview; customerId: number }) {
  const outstandingInvoices = customer.invoices.filter(
    (invoice) => invoice.status === 'open' || invoice.status === 'overdue',
  )
  const recentInteractions = [...customer.interactions]
    .sort((a, b) => (b.created_at ?? '').localeCompare(a.created_at ?? ''))
    .slice(0, 5)

  return (
    <div>
      <div className="klant-header">
        <h1>{customer.name}</h1>
        <p>
          {customer.chamber_of_commerce_number ?? 'onbekend KvK-nummer'} — {customer.address ?? 'geen adres bekend'}
          {customer.city ? ` (${customer.city}${customer.province ? ', ' + customer.province : ''})` : ''}
        </p>
        <div className="klant-sector-rij">
          <span className="sector-badge">{SECTOR_LABELS[customer.sector] ?? customer.sector}</span>
        </div>
      </div>

      <div className="klant-sectie">
        <h2>Contracten en aansluitingen</h2>
        {customer.accounts.length === 0 && <p className="leeg-bericht">Geen accounts bekend.</p>}
        {customer.accounts.map((account) => (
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
                  {contract.connections.map((connection) => (
                    <ConnectionRow key={connection.id} customerId={customerId} connection={connection} />
                  ))}
                </ul>
              </div>
            ))}
          </div>
        ))}
      </div>

      <div className="klant-sectie">
        <h2>Openstaande facturen</h2>
        {outstandingInvoices.length === 0 ? (
          <p className="leeg-bericht">Geen openstaande facturen.</p>
        ) : (
          <ul className="facturen-lijst">
            {outstandingInvoices.map((invoice) => (
              <li key={invoice.id} className="factuur-item">
                <span>
                  {invoice.invoice_number} ({invoice.period_from} t/m {invoice.period_to})
                </span>
                <span className="factuur-bedrag">
                  &euro;{formatAmount(invoice.amount)}
                </span>
                <span className={`status-badge status-badge-${invoice.status}`}>
                  {invoice.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="klant-sectie">
        <h2>Recente contactmomenten</h2>
        {recentInteractions.length === 0 ? (
          <p className="leeg-bericht">Geen contactmomenten bekend.</p>
        ) : (
          <ul className="contactmomenten-lijst">
            {recentInteractions.map((interaction) => (
              <InteractionRow key={interaction.id} customerId={customerId} interaction={interaction} />
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

function ConnectionRow({ customerId, connection }: { customerId: number; connection: ConnectionOverview }) {
  const [open, setOpen] = useState(false)
  const [readings, setReadings] = useState<ReadingOverview[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function toggle() {
    const nextOpen = !open
    setOpen(nextOpen)
    if (nextOpen && readings === null && !loading) {
      setLoading(true)
      setError(null)
      haalAansluitingMetingen(customerId, connection.id)
        .then(setReadings)
        .catch(() => setError('Metingen konden niet geladen worden.'))
        .finally(() => setLoading(false))
    }
  }

  return (
    <li className="aansluiting-item">
      <div className="aansluiting-item-rij">
        <span className={`aansluiting-type-badge aansluiting-type-${connection.type}`}>
          {connection.type}
        </span>
        <span className="aansluiting-ean">{connection.ean_code}</span>
        <span>
          {formatNumber(connection.reading_summary.total_consumption)}{' '}
          {connection.reading_summary.unit} over{' '}
          {connection.reading_summary.reading_count} metingen
        </span>
        <button type="button" className="metingen-toon-knop" onClick={toggle}>
          {open ? 'Verberg metingen' : 'Toon metingen'}
        </button>
      </div>
      {(connection.has_solar_panels || connection.has_home_battery) && (
        <div className="duurzaam-badges">
          {connection.has_solar_panels && (
            <span className="duurzaam-badge duurzaam-badge-zon">☀ Zonnepanelen</span>
          )}
          {connection.has_home_battery && (
            <span className="duurzaam-badge duurzaam-badge-batterij">🔋 Batterij</span>
          )}
        </div>
      )}
      {open && (
        <div className="metingen-blok">
          {loading && <p className="leeg-bericht">Metingen laden...</p>}
          {error && (
            <p role="alert" className="foutmelding">
              {error}
            </p>
          )}
          {readings && readings.length === 0 && <p className="leeg-bericht">Geen metingen bekend.</p>}
          {readings && readings.length > 0 && (
            <BarChart
              labels={readings.map((m) => formatTimestamp(m.timestamp))}
              values={readings.map((m) => Number(m.value))}
              unit={readings[0].unit}
            />
          )}
        </div>
      )}
    </li>
  )
}

function InteractionRow({
  customerId,
  interaction,
}: {
  customerId: number
  interaction: InteractionOverview
}) {
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState<InteractionMessage[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function toggle() {
    const nextOpen = !open
    setOpen(nextOpen)
    if (nextOpen && messages === null && !loading) {
      setLoading(true)
      setError(null)
      haalContactmomentBerichten(customerId, interaction.id)
        .then(setMessages)
        .catch(() => setError('Berichten konden niet geladen worden.'))
        .finally(() => setLoading(false))
    }
  }

  return (
    <li className="contactmoment-item">
      <button type="button" className="contactmoment-rij-knop" onClick={toggle} aria-expanded={open}>
        <span className="contactmoment-datum">{formatTimestamp(interaction.created_at)}</span>
        <span className="contactmoment-samenvatting">
          {interaction.summary ?? 'geen samenvatting'}
        </span>
        <span className="contactmoment-aantal">{interaction.message_count} berichten</span>
      </button>
      {open && (
        <div className="contactmoment-berichten">
          {loading && <p className="leeg-bericht">Berichten laden...</p>}
          {error && (
            <p role="alert" className="foutmelding">
              {error}
            </p>
          )}
          {messages?.map((message, i) => (
            <div key={i} className={`chat-bericht chat-bericht-${message.sender}`}>
              <p>{message.text}</p>
            </div>
          ))}
        </div>
      )}
    </li>
  )
}

export default CustomerDetail
