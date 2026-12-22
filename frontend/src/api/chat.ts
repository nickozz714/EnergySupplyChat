import { API_BASE_URL } from './config'
import type { ChatAnswer } from '../types/chat'

export async function stelVraag(
  vraag: string,
  sessieId: string,
  klantId?: number | null,
): Promise<ChatAnswer> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question: vraag, session_id: sessieId, customer_id: klantId ?? null }),
  })
  if (!response.ok) {
    throw new Error(`Chatvraag kon niet verwerkt worden (${response.status})`)
  }
  return (await response.json()) as ChatAnswer
}
