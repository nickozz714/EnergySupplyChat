export interface AgentInstructie {
  id: number
  instructie: string
}

export interface VoorbeeldVraag {
  id: number
  vraag: string
  voorbeeld_sql: string
}

export interface VoorbeeldVraagTestResultaat {
  kolommen: string[]
  rijen: Record<string, unknown>[]
}

export interface KolomMetadata {
  kolomnaam: string
  doel: string | null
  relaties: string | null
}

export interface TabelMetadata {
  tabelnaam: string
  doel: string | null
  kolommen: KolomMetadata[]
}
