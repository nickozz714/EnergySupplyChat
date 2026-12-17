import { API_BASE_URL } from './config'
import type { KlantOverzicht, KlantSamenvatting } from '../types/klant'

async function verwerkResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`API-fout (${response.status})`)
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
