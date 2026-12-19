import { API_BASE_URL } from './config'
import type { ContactmomentBericht, KlantOverzicht, KlantSamenvatting, MetingOverzicht } from '../types/klant'

async function verwerkResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Aanvraag mislukt (${response.status})`)
  }
  return (await response.json()) as T
}

export async function haalKlanten(): Promise<KlantSamenvatting[]> {
  const response = await fetch(`${API_BASE_URL}/klanten`)
  return verwerkResponse<KlantSamenvatting[]>(response)
}

export async function haalKlantDetail(id: number): Promise<KlantOverzicht> {
  const response = await fetch(`${API_BASE_URL}/klanten/${id}`)
  return verwerkResponse<KlantOverzicht>(response)
}

export async function haalAansluitingMetingen(
  klantId: number,
  aansluitingId: number,
): Promise<MetingOverzicht[]> {
  const response = await fetch(`${API_BASE_URL}/klanten/${klantId}/aansluitingen/${aansluitingId}/metingen`)
  return verwerkResponse<MetingOverzicht[]>(response)
}

export async function haalContactmomentBerichten(
  klantId: number,
  contactmomentId: number,
): Promise<ContactmomentBericht[]> {
  const response = await fetch(
    `${API_BASE_URL}/klanten/${klantId}/contactmomenten/${contactmomentId}/berichten`,
  )
  return verwerkResponse<ContactmomentBericht[]>(response)
}
