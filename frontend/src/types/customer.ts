export type ContractStatus = 'active' | 'ended' | 'cancelled'
export type ContractType = 'fixed' | 'dynamic'
export type ConnectionType = 'electricity' | 'gas'
export type InvoiceStatus = 'open' | 'paid' | 'overdue'
export type CustomerSector = 'industry' | 'office' | 'retail' | 'logistics' | 'hospitality' | 'agriculture'

export interface CustomerSummary {
  id: number
  name: string
  chamber_of_commerce_number: string | null
  address: string | null
  city: string | null
  province: string | null
  latitude: string | null
  longitude: string | null
  created_at: string | null
  sector: CustomerSector
}

export interface ReadingSummary {
  reading_count: number
  unit: string
  first_reading: string | null
  last_reading: string | null
  total_consumption: string
}

export interface ReadingOverview {
  timestamp: string | null
  value: string
  unit: string
  direction: 'consumption' | 'feed_in'
}

export interface ConnectionOverview {
  id: number
  ean_code: string
  type: ConnectionType
  capacity: string | null
  address: string | null
  has_solar_panels: boolean
  has_home_battery: boolean
  reading_summary: ReadingSummary
}

export interface ContractOverview {
  id: number
  contract_number: string
  type: ContractType
  start_date: string
  end_date: string | null
  status: ContractStatus
  connections: ConnectionOverview[]
}

export interface AccountOverview {
  id: number
  name: string
  cost_center: string | null
  address: string | null
  contracts: ContractOverview[]
}

export interface InvoiceOverview {
  id: number
  invoice_number: string
  amount: string
  period_from: string
  period_to: string
  date: string
  status: InvoiceStatus
  contract_id: number | null
}

export interface InteractionOverview {
  id: number
  summary: string | null
  created_at: string | null
  message_count: number
}

export interface InteractionMessage {
  sender: 'user' | 'agent'
  text: string
  timestamp: string | null
}

export interface CustomerOverview {
  id: number
  name: string
  chamber_of_commerce_number: string | null
  address: string | null
  city: string | null
  province: string | null
  latitude: string | null
  longitude: string | null
  created_at: string | null
  sector: CustomerSector
  accounts: AccountOverview[]
  invoices: InvoiceOverview[]
  interactions: InteractionOverview[]
}
