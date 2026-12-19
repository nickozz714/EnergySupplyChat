from app.core.db import Base

from app.core.models.klant import Klant, KlantSector
from app.core.models.account import Account
from app.core.models.contract import Contract, ContractStatus, ContractType
from app.core.models.aansluiting import Aansluiting, AansluitingType
from app.core.models.meting import Meting, Granulariteit, MetingRichting
from app.core.models.tarief import Tarief, TariefRichting
from app.core.models.factuur import Factuur, FactuurStatus
from app.core.models.contactmoment import Contactmoment, ContactmomentBericht, Afzender
from app.core.models.metadata import TabelMetadata, KolomMetadata
from app.core.models.voorbeeldvraag import VoorbeeldVraag
from app.core.models.agentinstructie import AgentInstructie

__all__ = [
    "Base",
    "Klant",
    "KlantSector",
    "Account",
    "Contract",
    "ContractStatus",
    "ContractType",
    "Aansluiting",
    "AansluitingType",
    "Meting",
    "Granulariteit",
    "MetingRichting",
    "Tarief",
    "TariefRichting",
    "Factuur",
    "FactuurStatus",
    "Contactmoment",
    "ContactmomentBericht",
    "Afzender",
    "TabelMetadata",
    "KolomMetadata",
    "VoorbeeldVraag",
    "AgentInstructie",
]
