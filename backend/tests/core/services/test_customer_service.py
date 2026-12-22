from app.core.services import customer_service


def test_list_klanten_geeft_alle_mock_klanten():
    klanten = customer_service.list_customers()
    assert len(klanten) > 0
    assert all(k.name for k in klanten)


def test_get_klant_overzicht_bevat_geneste_structuur():
    klanten = customer_service.list_customers()
    overzicht = customer_service.get_customer_overview(klanten[0].id)

    assert overzicht is not None
    assert overzicht.id == klanten[0].id
    for account in overzicht.accounts:
        for contract in account.contracts:
            for connection in contract.connections:
                assert connection.reading_summary.reading_count >= 0


def test_get_klant_overzicht_onbekend_id_geeft_none():
    assert customer_service.get_customer_overview(-1) is None
