import { API_BASE_URL } from './config'
import type { InteractionMessage, CustomerOverview, CustomerSummary, ReadingOverview } from '../types/customer'

async function verwerkResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Aanvraag mislukt (${response.status})`)
  }
  return (await response.json()) as T
}

export async function haalKlanten(): Promise<CustomerSummary[]> {
  const response = await fetch(`${API_BASE_URL}/customers`)
  return verwerkResponse<CustomerSummary[]>(response)
}

export async function haalKlantDetail(id: number): Promise<CustomerOverview> {
  const response = await fetch(`${API_BASE_URL}/customers/${id}`)
  return verwerkResponse<CustomerOverview>(response)
}

export async function haalAansluitingMetingen(
  klantId: number,
  aansluitingId: number,
): Promise<ReadingOverview[]> {
  const response = await fetch(`${API_BASE_URL}/customers/${klantId}/connections/${aansluitingId}/readings`)
  return verwerkResponse<ReadingOverview[]>(response)
}

export async function haalContactmomentBerichten(
  klantId: number,
  contactmomentId: number,
): Promise<InteractionMessage[]> {
  const response = await fetch(
    `${API_BASE_URL}/customers/${klantId}/interactions/${contactmomentId}/messages`,
  )
  return verwerkResponse<InteractionMessage[]>(response)
}
