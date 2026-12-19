import pytest

from app.core.services import instellingen_service


def test_haal_en_wijzig_agent_instructie_werkt_meteen_door():
    oorspronkelijk = instellingen_service.haal_agent_instructie()
    assert oorspronkelijk is not None

    try:
        bijgewerkt = instellingen_service.wijzig_agent_instructie("Nieuwe testinstructie voor ENER-11.")
        assert bijgewerkt.instructie == "Nieuwe testinstructie voor ENER-11."

        opnieuw_opgehaald = instellingen_service.haal_agent_instructie()
        assert opnieuw_opgehaald is not None
        assert opnieuw_opgehaald.instructie == "Nieuwe testinstructie voor ENER-11."
        assert opnieuw_opgehaald.id == oorspronkelijk.id
    finally:
        instellingen_service.wijzig_agent_instructie(oorspronkelijk.instructie)


def test_lege_agent_instructie_wordt_geweigerd():
    with pytest.raises(instellingen_service.LegeInstructieError):
        instellingen_service.wijzig_agent_instructie("")

    with pytest.raises(instellingen_service.LegeInstructieError):
        instellingen_service.wijzig_agent_instructie("   ")


def test_voorbeeldvraag_toevoegen_en_verwijderen():
    aantal_voor = len(instellingen_service.haal_voorbeeldvragen())

    nieuwe = instellingen_service.voeg_voorbeeldvraag_toe(
        "Testvraag ENER-11?", "SELECT 1"
    )
    assert nieuwe.id is not None
    assert len(instellingen_service.haal_voorbeeldvragen()) == aantal_voor + 1

    verwijderd = instellingen_service.verwijder_voorbeeldvraag(nieuwe.id)
    assert verwijderd is True
    assert len(instellingen_service.haal_voorbeeldvragen()) == aantal_voor


def test_verwijder_onbekende_voorbeeldvraag_geeft_false():
    assert instellingen_service.verwijder_voorbeeldvraag(-1) is False


def test_nieuwe_agent_instructie_wordt_zonder_herstart_gebruikt_door_chat_pipeline():
    """AC2: de chat-pipeline leest de actieve instructie telkens opnieuw uit de
    database (zie chat_agent_service.beantwoord_vraag), dus een wijziging via
    deze service moet meteen (zonder app-herstart) in het systeemprompt van de
    eerstvolgende chatvraag terechtkomen."""
    from app.core.services import chat_agent_service

    oorspronkelijk = instellingen_service.haal_agent_instructie()
    nieuwe_tekst = "Unieke teststring ENER-11-instructie-check."

    class VastleggendeProvider:
        def __init__(self):
            self.ontvangen_systeemprompt = None

        def vraag(self, systeem, gebruikersbericht):
            if self.ontvangen_systeemprompt is None:
                self.ontvangen_systeemprompt = systeem
            return '{"tabellen": []}'

    try:
        instellingen_service.wijzig_agent_instructie(nieuwe_tekst)

        provider = VastleggendeProvider()
        chat_agent_service.beantwoord_vraag("Test?", provider=provider)

        assert provider.ontvangen_systeemprompt == nieuwe_tekst
    finally:
        instellingen_service.wijzig_agent_instructie(oorspronkelijk.instructie)
