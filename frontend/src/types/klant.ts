export type ContractStatus = 'actief' | 'beeindigd' | 'opgezegd'
export type AansluitingType = 'elektriciteit' | 'gas'
export type FactuurStatus = 'open' | 'betaald' | 'te_laat'

export interface KlantSamenvatting {
  id: number
  naam: string
  kvk_nummer: string | null
  adres: string | null
  aangemaakt_op: string | null
}

export interface MetingenSamenvatting {
  aantal_metingen: number
  eenheid: string
  eerste_meting: string | null
  laatste_meting: string | null
  totaal_verbruik: string
}

export interface AansluitingOverzicht {
  id: number
  ean_code: string
  type: AansluitingType
  capaciteit: string | null
  adres: string | null
  metingen_samenvatting: MetingenSamenvatting
}

export interface ContractOverzicht {
  id: number
  contractnummer: string
  startdatum: string
  einddatum: string | null
  status: ContractStatus
  aansluitingen: AansluitingOverzicht[]
}

export interface AccountOverzicht {
  id: number
  naam: string
  kostenplaats: string | null
  adres: string | null
  contracten: ContractOverzicht[]
}

export interface FactuurOverzicht {
  id: number
  factuurnummer: string
  bedrag: string
  datum: string
  status: FactuurStatus
  contract_id: number | null
}

export interface ContactmomentOverzicht {
  id: number
  samenvatting: string | null
  aangemaakt_op: string | null
  aantal_berichten: number
}

export interface KlantOverzicht {
  id: number
  naam: string
  kvk_nummer: string | null
  adres: string | null
  aangemaakt_op: string | null
  accounts: AccountOverzicht[]
  facturen: FactuurOverzicht[]
  contactmomenten: ContactmomentOverzicht[]
}
