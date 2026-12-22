import { API_BASE_URL } from './config'
import type {
  AgentInstruction,
  TableMetadata,
  ExampleQuestion,
  ExampleQuestionTestResult,
} from '../types/settings'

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

export async function haalAgentInstructie(): Promise<AgentInstruction | null> {
  const response = await fetch(`${API_BASE_URL}/settings/agent-instruction`)
  return verwerkResponse<AgentInstruction | null>(response)
}

export async function wijzigAgentInstructie(instructie: string): Promise<AgentInstruction> {
  const response = await fetch(`${API_BASE_URL}/settings/agent-instruction`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction: instructie }),
  })
  return verwerkResponse<AgentInstruction>(response)
}

export async function haalVoorbeeldvragen(): Promise<ExampleQuestion[]> {
  const response = await fetch(`${API_BASE_URL}/settings/example-questions`)
  return verwerkResponse<ExampleQuestion[]>(response)
}

export async function voegVoorbeeldvraagToe(
  vraag: string,
  voorbeeldSql: string,
): Promise<ExampleQuestion> {
  const response = await fetch(`${API_BASE_URL}/settings/example-questions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question: vraag, example_sql: voorbeeldSql }),
  })
  return verwerkResponse<ExampleQuestion>(response)
}

export async function wijzigVoorbeeldvraag(
  id: number,
  vraag: string,
  voorbeeldSql: string,
): Promise<ExampleQuestion> {
  const response = await fetch(`${API_BASE_URL}/settings/example-questions/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question: vraag, example_sql: voorbeeldSql }),
  })
  return verwerkResponse<ExampleQuestion>(response)
}

export async function testVoorbeeldvraag(id: number): Promise<ExampleQuestionTestResult> {
  const response = await fetch(`${API_BASE_URL}/settings/example-questions/${id}/test`, {
    method: 'POST',
  })
  return verwerkResponse<ExampleQuestionTestResult>(response)
}

export async function verwijderVoorbeeldvraag(id: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/settings/example-questions/${id}`, {
    method: 'DELETE',
  })
  return verwerkResponse<void>(response)
}

export async function haalDatamodel(): Promise<TableMetadata[]> {
  const response = await fetch(`${API_BASE_URL}/settings/data-model`)
  return verwerkResponse<TableMetadata[]>(response)
}
