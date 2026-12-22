import { useCallback, useEffect, useState } from 'react'
import { haalKlanten } from '../api/customers'
import type { CustomerSummary } from '../types/customer'

interface Props {
  onSelect: (id: number) => void
}

function CustomerList({ onSelect }: Props) {
  const [customers, setCustomers] = useState<CustomerSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')

  const loadCustomers = useCallback(() => {
    let active = true
    setLoading(true)
    setError(null)
    haalKlanten()
      .then((data) => {
        if (active) setCustomers(data)
      })
      .catch(() => {
        if (active) {
          setError('Klantenlijst kon niet geladen worden. Controleer of de API bereikbaar is.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => loadCustomers(), [loadCustomers])

  if (loading) {
    return <p>Klanten laden...</p>
  }

  if (error) {
    return (
      <div>
        <p role="alert" className="foutmelding">
          {error}
        </p>
        <button type="button" onClick={loadCustomers}>
          Opnieuw proberen
        </button>
      </div>
    )
  }

  const filtered = customers.filter((customer) =>
    customer.name.toLowerCase().includes(searchTerm.trim().toLowerCase()),
  )

  return (
    <div>
      <h1>Klanten</h1>
      <input
        type="text"
        className="zoekveld"
        placeholder="Zoek op klantnaam..."
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        aria-label="Zoek op klantnaam"
      />
      {filtered.length === 0 ? (
        <p>Geen klanten gevonden.</p>
      ) : (
        <ul className="klantenlijst">
          {filtered.map((customer) => (
            <li key={customer.id}>
              <button type="button" onClick={() => onSelect(customer.id)}>
                <strong>{customer.name}</strong>
                <span>{customer.chamber_of_commerce_number ?? 'onbekend KvK-nummer'}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default CustomerList
