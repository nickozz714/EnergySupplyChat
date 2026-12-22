export interface ChatChart {
  labels: string[]
  waarden: number[]
  eenheid: string
}

export interface ChatAnswer {
  text: string
  table: Record<string, unknown>[] | null
  chart: ChatChart | null
  sql: string | null
  interaction_id: number | null
}

export interface ChatMessage {
  sender: 'user' | 'agent'
  text: string
  table?: Record<string, unknown>[] | null
  chart?: ChatChart | null
}
