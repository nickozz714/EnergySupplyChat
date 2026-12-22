# ARCHITECTUUR.md — EnergySupplyChat

## Wat dit is
Prototype medewerkersportaal + AI-chatassistent voor een zakelijke energieleverancier, op mock-data. Dezelfde functionaliteit is ook als MCP-tools bereikbaar. Geen koppeling met echte klantsystemen, geen login/rollen.

## Lagen en de regel 'wie roept wie aan'
Er is één Core, met twee onafhankelijke dunne lagen ernaast:

```
        API  (backend/app/api)        MCP  (backend/app/mcp)
          \                              /
           \                            /
              Core/Services (backend/app/core/services)
                        |
              Core/Repository (backend/app/core/repository)
                        |
         Core/Models + Schemas (backend/app/core/models, .../schemas)

        Core/Components (backend/app/core/components) — gebruikt door Services
```

- **API** (`backend/app/api`): HTTP in/out voor het medewerkersportaal. Valideert input met een schema, roept exact één Core-service aan. Geen logica, geen SQL, geen directe modeltoegang.
- **MCP** (`backend/app/mcp`): biedt dezelfde mogelijkheden (klanten opzoeken, een vraag stellen aan de chat-agent) aan als MCP-tools, door rechtstreeks dezelfde Core-services aan te roepen als de API. **De MCP-laag roept nooit de API aan, en de API roept nooit de MCP-laag aan** — beide zijn onafhankelijke, dunne consumenten van de Core. Dit is dezelfde regel als bij eerdere LabX-projecten met een Core-laag.
- **Core/Services** (`backend/app/core/services`): alle logica, incl. de txt-to-sql chat-pipeline en het klantoverzicht. Mag Repository en Components aanroepen. Kent geen HTTP- of MCP-specifieke objecten (geen Request/Response, geen MCP-tool-decorators).
- **Core/Repository** (`backend/app/core/repository`): de enige laag die de database aanraakt. Elke door de chat-agent gegenereerde query gaat hier doorheen en wordt hier gecontroleerd.
- **Core/Models/Schemas**: modellen = database-vorm, schemas = API/MCP-vorm. Geen logica in modellen buiten relaties/constraints.
- **Core/Components**: metadata-opzoeker, SQL-veiligheidscontrole, AI-provider-wrapper — herbruikt door meerdere services.
- **Frontend** (`frontend/src`): praat uitsluitend met de API, nooit rechtstreeks met MCP, Core of de database.

## Het datamodel (mock, zakelijke energieklant)
Customer (bedrijf) → Account (vestiging/kostenplaats) → Contract → Connection → Reading (interval: quarter_hour/hour/month/year, waarde altijd met granulariteit erbij, nooit aggregaten mixen met fijnmazige data). Tariff/Prijs staat los van Reading (tijdstip + prijs per kWh) zodat kosten = verbruik × prijs afgeleid kan worden. Invoice hangt verplicht aan Customer en optioneel aan Contract (facturen zonder lopend contract moeten kunnen, bv. een eindafrekening). Interaction bevat een AI-samenvatting plus de volledige berichtenlijst (user + agent) van een chatsessie — elke chat-sessie wordt zo als klantcontact vastgelegd, ongeacht of die via de API of via MCP binnenkwam.

Metadata voor de chat-agent (TableMetadata, ColumnMetadata) beschrijft elke tabel en kolom (doel, PK/FK, relaties). De agent gebruikt dit in twee stappen: (1) zoek op TableMetadata welke tabellen relevant zijn voor de vraag, (2) haal daarna pas de ColumnMetadata van die tabellen op om de SQL te schrijven. ExampleQuestion bevat veelgestelde vragen met bijbehorende voorbeeld-SQL, als few-shot voorbeeld voor snelheid en betrouwbaarheid. AgentInstruction bevat de bewerkbare systeeminstructie (toon, grenzen, manier van antwoorden) — één actieve instructie, aanpasbaar via het instellingenscherm, direct gebruikt bij de eerstvolgende chatvraag (via API én via MCP).

## Veiligheidsregel voor de chat-agent (hard, geen uitzondering)
De AI genereert SQL, maar voert die nooit rechtstreeks uit. De Repository-laag controleert elke gegenereerde query met een whitelist: alleen `SELECT`, geen `;`-meerdere statements, geen DDL/DML (`INSERT`/`UPDATE`/`DELETE`/`DROP`/`ALTER`/...), een `LIMIT` wordt afgedwongen als die ontbreekt, en de query draait met een databasegebruiker die alleen leesrechten heeft. Dit geldt voor elke binnenkomst, of de vraag nu via de API of via MCP kwam — de controle zit in de Core, niet in een van de lagen ernaast.

## Naamgeving
Domeinbegrippen in het Engels, zowel in modellen als in de database: Customer, Account, Contract, Connection, Reading, Tariff, Invoice, Interaction, TableMetadata, ColumnMetadata, ExampleQuestion, AgentInstruction (ENER-13: vertaald vanuit het oorspronkelijke Nederlandse schema — Klant, Aansluiting, Meting, Tarief, Factuur, Contactmoment, TabelMetadata, KolomMetadata, VoorbeeldVraag, AgentInstructie). Python: snake_case voor bestanden/functies, PascalCase voor classes. Eén API-routerbestand per entiteit-groep (bv. `customers.py`, `chat.py`, `settings.py`), één MCP-tool-module in `backend/app/mcp/server.py`.

Zichtbare UI-teksten voor de eindgebruiker (knoppen, labels, chatinhoud) blijven in het Nederlands — alleen code (bestandsnamen, identifiers, DB-schema) en interne documentatie volgen de Engelse domeinnamen hierboven.

## Starten en testen
`./start.sh` start drie processen: de API (`uvicorn app.api.main:app --reload --port 8000`), de MCP-server (`python -m app.mcp.server`, poort 8001) en de frontend (`npm run dev -- --port 5173`). Backend-tests met `pytest` in `backend/tests`, gericht op Core/Services (logica) en de SQL-veiligheidscontrole — die tests raken API en MCP niet, want de logica zit in Core. Geen geautomatiseerde frontend-tests in dit prototype.

## Wat bewust ontbreekt
Geen login/rollen/rechten, ook niet op de MCP-laag (geen auth op de MCP-tools in dit prototype). Geen koppeling met echte klant- of meetdata-systemen (alles is mock). Geen caching- of wachtrij-dienst. Geen productie-geschikte secret-opslag (API-keys via omgevingsvariabelen in het lab). Geen horizontale schaalbaarheid of load balancing — het is een prototype voor één gebruiker tegelijk.
