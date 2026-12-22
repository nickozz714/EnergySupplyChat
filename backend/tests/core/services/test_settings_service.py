import pytest

from app.core.services import settings_service


def test_haal_en_wijzig_agent_instructie_werkt_meteen_door():
    oorspronkelijk = settings_service.get_agent_instruction()
    assert oorspronkelijk is not None

    try:
        bijgewerkt = settings_service.update_agent_instruction("Nieuwe testinstructie voor ENER-11.")
        assert bijgewerkt.instruction == "Nieuwe testinstructie voor ENER-11."

        opnieuw_opgehaald = settings_service.get_agent_instruction()
        assert opnieuw_opgehaald is not None
        assert opnieuw_opgehaald.instruction == "Nieuwe testinstructie voor ENER-11."
        assert opnieuw_opgehaald.id == oorspronkelijk.id
    finally:
        settings_service.update_agent_instruction(oorspronkelijk.instruction)


def test_lege_agent_instructie_wordt_geweigerd():
    with pytest.raises(settings_service.EmptyInstructionError):
        settings_service.update_agent_instruction("")

    with pytest.raises(settings_service.EmptyInstructionError):
        settings_service.update_agent_instruction("   ")


def test_voorbeeldvraag_toevoegen_en_verwijderen():
    aantal_voor = len(settings_service.get_example_questions())

    nieuwe = settings_service.add_example_question(
        "Testvraag ENER-11?", "SELECT 1"
    )
    assert nieuwe.id is not None
    assert len(settings_service.get_example_questions()) == aantal_voor + 1

    verwijderd = settings_service.delete_example_question(nieuwe.id)
    assert verwijderd is True
    assert len(settings_service.get_example_questions()) == aantal_voor


def test_verwijder_onbekende_voorbeeldvraag_geeft_false():
    assert settings_service.delete_example_question(-1) is False


def test_nieuwe_agent_instructie_wordt_zonder_herstart_gebruikt_door_chat_pipeline():
    """AC2: de chat-pipeline leest de actieve instructie telkens opnieuw uit de
    database (zie chat_agent_service.answer_question), dus een wijziging via
    deze service moet meteen (zonder app-herstart) in het systeemprompt van de
    eerstvolgende chatvraag terechtkomen."""
    from app.core.services import chat_agent_service

    oorspronkelijk = settings_service.get_agent_instruction()
    nieuwe_tekst = "Unieke teststring ENER-11-instructie-check."

    class VastleggendeProvider:
        def __init__(self):
            self.ontvangen_systeemprompt = None

        def ask(self, system, user_message):
            if self.ontvangen_systeemprompt is None:
                self.ontvangen_systeemprompt = system
            return '{"tabellen": []}'

    try:
        settings_service.update_agent_instruction(nieuwe_tekst)

        provider = VastleggendeProvider()
        chat_agent_service.answer_question("Test?", provider=provider)

        assert provider.ontvangen_systeemprompt == nieuwe_tekst
    finally:
        settings_service.update_agent_instruction(oorspronkelijk.instruction)
