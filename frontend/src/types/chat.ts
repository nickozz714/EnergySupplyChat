export interface ChatGrafiek {
  labels: string[]
  waarden: number[]
  eenheid: string
}

export interface ChatAntwoord {
  tekst: string
  tabel: Record<string, unknown>[] | null
  grafiek: ChatGrafiek | null
  sql: string | null
  contactmoment_id: number | null
}

export interface ChatBericht {
  afzender: 'gebruiker' | 'agent'
  tekst: string
  tabel?: Record<string, unknown>[] | null
  grafiek?: ChatGrafiek | null
}
