from app.core.services import klant_service


def test_list_klanten_geeft_alle_mock_klanten():
    klanten = klant_service.list_klanten()
    assert len(klanten) > 0
    assert all(k.naam for k in klanten)


def test_get_klant_overzicht_bevat_geneste_structuur():
    klanten = klant_service.list_klanten()
    overzicht = klant_service.get_klant_overzicht(klanten[0].id)

    assert overzicht is not None
    assert overzicht.id == klanten[0].id
    for account in overzicht.accounts:
        for contract in account.contracten:
            for aansluiting in contract.aansluitingen:
                assert aansluiting.metingen_samenvatting.aantal_metingen >= 0


def test_get_klant_overzicht_onbekend_id_geeft_none():
    assert klant_service.get_klant_overzicht(-1) is None
