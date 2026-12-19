import { API_BASE_URL } from './config'
import type {
  AgentInstructie,
  TabelMetadata,
  VoorbeeldVraag,
  VoorbeeldVraagTestResultaat,
} from '../types/instellingen'

async function verwerkResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = ''
    try {
      const data = await response.json()
      detail = data.detail ?? ''
    } catch {
      detail = ''
    }
    throw new Error(detail || `Opslaan is mislukt (${response.status})`)
  }
  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export async function haalAgentInstructie(): Promise<AgentInstructie | null> {
  const response = await fetch(`${API_BASE_URL}/instellingen/agent-instructie`)
  return verwerkResponse<AgentInstructie | null>(response)
}

export async function wijzigAgentInstructie(instructie: string): Promise<AgentInstructie> {
  const response = await fetch(`${API_BASE_URL}/instellingen/agent-instructie`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instructie }),
  })
  return verwerkResponse<AgentInstructie>(response)
}

export async function haalVoorbeeldvragen(): Promise<VoorbeeldVraag[]> {
  const response = await fetch(`${API_BASE_URL}/instellingen/voorbeeldvragen`)
  return verwerkResponse<VoorbeeldVraag[]>(response)
}

export async function voegVoorbeeldvraagToe(
  vraag: string,
  voorbeeldSql: string,
): Promise<VoorbeeldVraag> {
  const response = await fetch(`${API_BASE_URL}/instellingen/voorbeeldvragen`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ vraag, voorbeeld_sql: voorbeeldSql }),
  })
  return verwerkResponse<VoorbeeldVraag>(response)
}

export async function wijzigVoorbeeldvraag(
  id: number,
  vraag: string,
  voorbeeldSql: string,
): Promise<VoorbeeldVraag> {
  const response = await fetch(`${API_BASE_URL}/instellingen/voorbeeldvragen/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ vraag, voorbeeld_sql: voorbeeldSql }),
  })
  return verwerkResponse<VoorbeeldVraag>(response)
}

export async function testVoorbeeldvraag(id: number): Promise<VoorbeeldVraagTestResultaat> {
  const response = await fetch(`${API_BASE_URL}/instellingen/voorbeeldvragen/${id}/test`, {
    method: 'POST',
  })
  return verwerkResponse<VoorbeeldVraagTestResultaat>(response)
}

export async function verwijderVoorbeeldvraag(id: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/instellingen/voorbeeldvragen/${id}`, {
    method: 'DELETE',
  })
  return verwerkResponse<void>(response)
}

export async function haalDatamodel(): Promise<TabelMetadata[]> {
  const response = await fetch(`${API_BASE_URL}/instellingen/datamodel`)
  return verwerkResponse<TabelMetadata[]>(response)
}
