export type ContractStatus = 'actief' | 'beeindigd' | 'opgezegd'
export type ContractType = 'vast' | 'dynamisch'
export type AansluitingType = 'elektriciteit' | 'gas'
export type FactuurStatus = 'open' | 'betaald' | 'te_laat'
export type KlantSector = 'industrie' | 'kantoor' | 'retail' | 'logistiek' | 'horeca' | 'agrarisch'

export interface KlantSamenvatting {
  id: number
  naam: string
  kvk_nummer: string | null
  adres: string | null
  plaats: string | null
  provincie: string | null
  latitude: string | null
  longitude: string | null
  aangemaakt_op: string | null
  sector: KlantSector
}

export interface MetingenSamenvatting {
  aantal_metingen: number
  eenheid: string
  eerste_meting: string | null
  laatste_meting: string | null
  totaal_verbruik: string
}

export interface MetingOverzicht {
  tijdstip: string | null
  waarde: string
  eenheid: string
  richting: 'verbruik' | 'teruglevering'
}

export interface AansluitingOverzicht {
  id: number
  ean_code: string
  type: AansluitingType
  capaciteit: string | null
  adres: string | null
  heeft_zonnepanelen: boolean
  heeft_thuisbatterij: boolean
  metingen_samenvatting: MetingenSamenvatting
}

export interface ContractOverzicht {
  id: number
  contractnummer: string
  type: ContractType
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
  periode_van: string
  periode_tot: string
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

export interface ContactmomentBericht {
  afzender: 'gebruiker' | 'agent'
  tekst: string
  tijdstip: string | null
}

export interface KlantOverzicht {
  id: number
  naam: string
  kvk_nummer: string | null
  adres: string | null
  plaats: string | null
  provincie: string | null
  latitude: string | null
  longitude: string | null
  aangemaakt_op: string | null
  sector: KlantSector
  accounts: AccountOverzicht[]
  facturen: FactuurOverzicht[]
  contactmomenten: ContactmomentOverzicht[]
}
