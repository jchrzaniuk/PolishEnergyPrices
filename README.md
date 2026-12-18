# Polish Energy Prices

Projekt oblicza **bieżącą cenę brutto 1 kWh** dla gospodarstw domowych
przyłączonych do jednego z pięciu największych OSD: TAURON, PGE, ENERGA, Stoen
i ENEA. Można go używać jako natywnej integracji Home Assistant albo jako
niezależnej usługi Docker z HTTP i MQTT dla openHAB oraz innych systemów.

W Home Assistant encja ma jednostkę `PLN/kWh` i może zostać wskazana w panelu
Energia jako **encja z bieżącą ceną**. Jej atrybuty zawierają także prognozę
kosztu krańcowego na następne 48 godzin. Kontener publikuje bieżącą cenę i tę
samą prognozę przez API HTTP oraz retained MQTT.

Prosument rozliczany w systemie **net-billing** może dodatkowo włączyć cenę
energii wprowadzonej do sieci: 15-minutową RCE albo miesięczną RCEm, pobierane
wprost z PSE. Powstaje wtedy druga encja, gotowa do wskazania w panelu Energia
w sekcji zwrotu do sieci. Szczegóły opisuje sekcja
[Net-billing: cena energii wprowadzonej do sieci](#net-billing-cena-energii-wprowadzonej-do-sieci).

Silnik łączy cenę energii czynnej sprzedawcy z urzędu z właściwym dla
aktualnej godziny składnikiem sieciowym, opłatą jakościową, OZE,
kogeneracyjną i VAT-em. Co 12 godzin sprawdza cenę sprzedaży energii oraz
urzędowe źródła wszystkich zmiennych składników rachunku. Ostatni poprawny,
kompletny zestaw jest zapisywany lokalnie; przy awarii źródła używany jest
cache, a przy pierwszym uruchomieniu — zweryfikowane stawki wbudowane.

> [!IMPORTANT]
> Stawki wbudowane są bezpiecznym punktem startowym na okres **1.01–31.12.2026**,
> ale nie są już jedynym źródłem. Integracja wykrywa dokument na bieżący rok,
> sprawdza kompletność wszystkich stref i dopiero wtedy aktywuje nowy zestaw.
> Jeżeli nowa taryfa nie zostanie opublikowana albo zmieni się układ dokumentu,
> wygasły zestaw nie jest używany po swojej dacie końcowej. Sensor albo profil
> kontenera staje się niedostępny i pokazuje błąd źródła.

## Docker, openHAB i inne systemy

Publiczny obraz działa na `amd64` i `arm64`. Nie wymaga Home Assistanta ani
logowania do GHCR:

```text
ghcr.io/jchrzaniuk/polish-energy-prices:latest
ghcr.io/jchrzaniuk/polish-energy-prices:sha-541e5ec
```

Tag `latest` wskazuje najnowszy zbudowany obraz. Aby przypiąć konkretną
wersję, użyj tagu `sha-` ze skrótem commita — obrazy nie są etykietowane
numerem wydania.

### Uruchomienie gotowego obrazu

Potrzebujesz Docker Engine z poleceniem `docker compose` oraz działającego
brokera MQTT.

1. Pobierz repozytorium i przejdź do jego katalogu:

   ```bash
   git clone https://github.com/jchrzaniuk/PolishEnergyPrices.git
   cd PolishEnergyPrices
   ```

2. Utwórz własny plik konfiguracji:

   ```bash
   cp service/config.example.yaml service/config.yaml
   ```

3. W `service/config.yaml` ustaw operatora, taryfę i źródło ceny. Zmień też
   `mqtt.host` z przykładowego `mqtt` na adres brokera widoczny z kontenera.
   W razie potrzeby wpisz użytkownika i hasło przez zmienne opisane w
   [pełnej instrukcji usługi](service/README.md).

4. Uruchom kontener:

   ```bash
   docker compose up -d
   ```

5. Sprawdź proces, log i odpowiedzi HTTP:

   ```bash
   docker compose ps
   docker compose logs --tail=100 polish-energy-prices
   curl http://localhost:8080/health
   curl http://localhost:8080/api/price/dom
   ```

6. Dla openHAB dostosuj gotowe pliki
   [Things](openhab/polish-energy-prices.things.example) i
   [Items](openhab/polish-energy-prices.items.example). Opis tematów MQTT,
   endpointów HTTP, wielu profili i cache znajduje się w
   [service/README.md](service/README.md).

Zatrzymanie usługi nie usuwa zapisanych stawek z woluminu:

```bash
docker compose down
```

### Budowanie obrazu lokalnie

Jeżeli chcesz zbudować obraz z aktualnego kodu zamiast pobierać go z GHCR:

```bash
docker build -t polish-energy-prices:local .
PEP_IMAGE=polish-energy-prices:local docker compose up -d
```

Compose uruchomi wtedy lokalny obraz z tym samym plikiem
`service/config.yaml` i woluminem danych. Powrót do obrazu publicznego wymaga
zatrzymania usługi i ponownego uruchomienia bez zmiennej `PEP_IMAGE`:

```bash
docker compose down
docker compose up -d
```

## Obsługiwane taryfy

| OSD | Sprzedawca z urzędu | Taryfy z kompletną ceną energii |
|---|---|---|
| TAURON Dystrybucja | TAURON Sprzedaż | G11, G12, G12w, G13, G13s, G14dynamic |
| PGE Dystrybucja | PGE Obrót | G11, G12, G12w, G12n |
| ENERGA-OPERATOR | ENERGA-OBRÓT | G11, G12, G12w, G12r |
| Stoen Operator | E.ON Polska | G11, G12, G12w, G12as |
| ENEA Operator | ENEA S.A. | G11, G12, G12w |

Lista w formularzu zależy od wybranego OSD. Dla G13s i G14dynamic cena energii
pochodzi z właściwego cennika ofertowego TAURON, a nie z taryfy sprzedawcy z
urzędu w arkuszu URE.

## Instalacja w Home Assistant

### HACS (repozytorium niestandardowe)

1. W HACS otwórz **Integracje** → menu → **Niestandardowe repozytoria**.
2. Dodaj `https://github.com/jchrzaniuk/PolishEnergyPrices` i wybierz kategorię
   **Integracja**.
3. Zainstaluj „Polish Energy Prices” i uruchom Home Assistant ponownie.

### Ręcznie

Skopiuj katalog `custom_components/polish_energy_price` do katalogu
`config/custom_components/` swojej instalacji Home Assistant, a następnie
uruchom Home Assistant ponownie.

## Konfiguracja w Home Assistant

1. Otwórz **Ustawienia → Urządzenia i usługi → Dodaj integrację**.
2. Wyszukaj „Polish Energy Prices”.
3. Wybierz OSD i grupę taryfową z faktury.
4. Dla nowego licznika zdalnego wybierz `czas lokalny (licznik AMI)`.
5. Wybierz źródło ceny energii:
   - automatyczne ceny URE — jeżeli masz sprzedawcę z urzędu z tabeli powyżej;
   - własne ceny brutto — jeżeli zmieniłeś sprzedawcę lub ofertę.

### TAURON G13s

G13s rozróżnia lato i zimę, dzień roboczy i wolny oraz trzy strefy w każdym z
tych okresów. Integracja uwzględnia wszystkie 12 kombinacji stawek, polskie
święta ustawowe i następujące godziny opisane przez
[TAURON Dystrybucja](https://www.tauron.pl/tauron/tauron-dystrybucja%2C-d-%2Cpl/grupa-taryfowa-g13s):

| Okres | Dzienna pozaszczytowa | Dzienna szczytowa | Nocna |
|---|---|---|---|
| 1.04–30.09 | 9:00–17:00 | 7:00–9:00, 17:00–21:00 | 21:00–7:00 |
| 1.10–31.03 | 10:00–15:00 | 7:00–10:00, 15:00–21:00 | 21:00–7:00 |

W formularzu G13s są dwa źródła ceny energii:

- **mój cennik** — bezpieczny wybór dla trwającej umowy; należy przepisać 12
  cen brutto z własnego cennika TAURON;
- **najnowsza oferta G13s TAURON** — integracja co 12 godzin odczytuje tabelę
  cen z [oficjalnej strony produktu](https://www.tauron.pl/dla-domu/prad/prad-z-usluga/tanie-godziny).

TAURON gwarantuje stawki G13s przez okres obowiązywania konkretnego cennika.
Publikacja nowszej oferty dla nowych umów nie zmienia automatycznie ceny już
zawartej umowy, dlatego źródło automatyczne wybieraj tylko wtedy, gdy nazwa i
stawki aktualnej oferty odpowiadają Twojemu cennikowi.

### TAURON G14dynamic

Integracja obsługuje taryfę G14dynamic TAURON. Cenę energii pobiera z
oficjalnego cennika
[Prąd ze zmienną dystrybucją](https://www.tauron.pl/dla-domu/prad/prad-z-usluga/prad-dynamiczna-dystrybucja),
a harmonogram stref z Energetycznego Kompasu PSE.

PSE publikuje harmonogram doby handlowej stopniowo i wielokrotnie go
rewiduje — kolejne rewizje mogą zmieniać strefy aż do wieczora danej doby.
Integracja sprawdza Energetyczny Kompas co 15 minut i podmienia strefy doby,
gdy tylko pojawi się nowszy znacznik publikacji niż ten już zapisany;
republikacja tych samych stref nie liczy się jako zmiana. Jeżeli dane na
kolejną dobę nie są jeszcze dostępne, sprawdzenie jest ponawiane przy
kolejnym odświeżeniu. Własny cennik wymaga podania jednej ceny sprzedażowej
brutto.

Dla ENEA G12 sprawdź godziny na umowie albo liczniku. Taryfa określa liczbę
godzin, ale konkretne przedziały ustala operator; domyślne `6-13,15-22` można
zmienić podczas konfiguracji albo później w opcjach integracji.

## Prognoza godzinowa

Główny sensor `Cena energii brutto` zachowuje bieżącą cenę w stanie. W jego
atrybutach znajduje się prognoza 48 kolejnych godzin absolutnych:

- `provider`: stała wartość `polish_energy_price`;
- `tariff_id`: stabilny identyfikator, na przykład `tauron:g13`;
- `operator_id`, `tariff_code` i `tariff_name`: identyfikator operatora, kod
  taryfy oraz jej nazwa do prezentacji;
- `currency` i `unit`: odpowiednio `PLN` oraz `PLN/kWh`;
- `forecast`: lista slotów godzinowych;
- `forecast_generated_at`: czas obliczenia;
- `forecast_resolution_min`: zawsze `60`;
- `forecast_complete`: informacja, czy dostępny jest cały żądany horyzont;
- `forecast_source_status`: stan źródła użytego do obliczeń;
- `forecast_valid_from`: początek ważności użytego zestawu stawek;
- `forecast_valid_until`: koniec ważności użytego zestawu stawek.

Każdy slot podaje początek, koniec, strefę taryfową oraz koszt brutto. Zawiera
też istniejące składniki energii i dystrybucji. Prognoza nie obejmuje opłat
stałych ani miesięcznych.

Sloty są wyznaczane po osi UTC i serializowane w `Europe/Warsaw`. Wiosenna
zmiana czasu nie tworzy nieistniejącej godziny, a podczas jesiennej zmiany oba
wystąpienia 02:00 mają różne offsety.

Jeżeli taryfa wygasa przed końcem 48 godzin, sensor zwraca tylko poprawny
prefiks i ustawia `forecast_complete: false`. Nie wpływa to na dostępność
bieżącej ceny, dopóki aktualna godzina mieści się w okresie ważności.

## Panel Energia

W konfiguracji źródła energii z sieci:

1. wskaż swój licznik zużycia energii (`kWh`),
2. w sekcji kosztu wybierz **Użyj encji z bieżącą ceną**,
3. wybierz sensor `Cena energii brutto` utworzony przez integrację.

Sensor ma `state_class: measurement`, jednostkę `PLN/kWh` i nie ma klasy
urządzenia `monetary`, ponieważ Home Assistant wymaga dla niej samego kodu
waluty (`PLN`), a nie ceny za kWh. Jest to ten sam wzorzec, którego używa
oficjalna integracja Nord Pool.

Home Assistant pokazuje w oknie szczegółów sensora liczbowego wykres i nie
pozwala integracji backendowej zastąpić go własną tabelą. Dlatego integracja
tworzy na tym samym urządzeniu osobne polskie encje diagnostyczne:

- Energia czynna brutto;
- Składnik sieciowy brutto;
- Opłata jakościowa brutto;
- Opłata OZE brutto;
- Opłata kogeneracyjna brutto;
- Dystrybucja brutto;
- Akcyza netto;
- VAT łącznie;
- Cena łączna netto.

Pierwszych pięć składników brutto sumuje się dokładnie do stanu encji **Cena
energii brutto**. Wszystkie encje mają jednostkę `PLN/kWh` i są widoczne w
sekcji diagnostycznej urządzenia utworzonego przez integrację.

Aby stale widzieć całe rozbicie, dodaj do pulpitu zwykłą kartę **Encje**, a
następnie wybierz główną cenę i wymienione wyżej składniki. Nie wymaga to HACS,
karty niestandardowej ani ręcznych sensorów szablonowych.

Dla taryf wielostrefowych (bez G11 i G13s) integracja tworzy też zwykłe encje
**Cena energii brutto — strefa …** ze stałą ceną każdej strefy. Przydają się na
pulpitach i w automatyzacjach.

### Liczniki udostępniające tylko statystyki zewnętrzne

Niektóre importery danych — w szczególności godzinowy importer TAURON AMIplus —
udostępniają zużycie bez encji sensora, jako identyfikatory statystyk zewnętrznych.
Home Assistant nie pozwala przypisać do nich encji z bieżącą ceną. Wymaga osobnej,
narastającej statystyki kosztu w walucie ustawionej w Home Assistant.

#### Wymagania dla statystyki źródłowej

Każda wskazana statystyka zużycia musi:

- przechowywać energię, a nie moc chwilową;
- mieć jednostkę zgodną z energią, np. `kWh`;
- zawierać narastającą sumę (`has_sum: true`);
- odpowiadać dokładnie jednej strefie taryfowej; tej samej statystyki nie można
  przypisać do dwóch stref. Wyjątkiem jest G13s, dla której wybiera się jedną
  narastającą statystykę zawierającą osobny rekord dla każdej godziny.

Identyfikatory i metadane można sprawdzić w **Narzędzia deweloperskie →
Statystyki**. Wybieraj statystyki poboru (`consumption`), a nie oddawania energii
do sieci (`generation`).

#### Tworzenie statystyk kosztu

1. Otwórz **Ustawienia → Urządzenia i usługi → Polish Energy Prices →
   Konfiguruj**.
2. Włącz **Utwórz koszty dla zewnętrznych statystyk zużycia** i przejdź dalej.
3. Dla każdej strefy wybierz odpowiadającą jej narastającą statystykę zużycia.
   W taryfie jednostrefowej będzie to jedno pole, a w taryfach dwu- i
   trójstrefowych odpowiednio dwa lub trzy pola. Dla G13s wybierz jedną
   godzinową statystykę całego poboru.
4. Zapisz ustawienia. Pierwsze przeliczenie historii może potrwać kilka minut,
   zależnie od liczby rekordów w bazie rejestratora.
5. W **Narzędzia deweloperskie → Statystyki** poczekaj na nowe identyfikatory:

   ```text
   polish_energy_price:<id_wpisu>_cost_<strefa>
   ```

   Każda z nich ma jednostkę waluty, np. `PLN`, oraz narastającą sumę kosztu.

Przykład mapowania dla TAURON G13:

| Rejestr/importer | Strefa w Polish Energy Prices | Wynikowa statystyka kosztu |
|---|---|---|
| T1 — szczyt przedpołudniowy | `szczyt_przedpoludniowy` | `…_cost_szczyt_przedpoludniowy` |
| T2 — szczyt popołudniowy | `szczyt_popoludniowy` | `…_cost_szczyt_popoludniowy` |
| T3 — pozostałe godziny | `pozostale` | `…_cost_pozostale` |

Dla TAURON G13s integracja tworzy jedną statystykę:

```text
polish_energy_price:<id_wpisu>_cost_g13s
```

Most oblicza przyrost kWh pomiędzy kolejnymi rekordami, wybiera cenę obowiązującą
na początku danej godziny i dodaje wynik do narastającego kosztu. Uwzględnia w
ten sposób godzinę, lato lub zimę, dzień roboczy lub wolny oraz polskie święta.
Jeżeli między rekordami brakuje pełnej godziny, w której wystąpiło zużycie, albo
narastająca suma zostanie wyzerowana, import kosztu jest wstrzymywany, aby nie
zapisać błędnych wartości.

#### Przypisanie kosztu w panelu Energia

Dla każdej strefy dodanej jako osobne źródło energii z sieci:

1. pozostaw zewnętrzną statystykę `consumption` jako statystykę zużycia;
2. w sposobie śledzenia kosztu wybierz **statystykę kosztu**;
3. wskaż odpowiadającą strefie statystykę
   `polish_energy_price:…_cost_…`;
4. nie wybieraj sensora `Cena energii brutto` jako statystyki kosztu — ma on
   jednostkę `PLN/kWh`, a koszt musi być narastającą wartością w `PLN`;
5. zapisz konfigurację i sprawdź, czy panel Energia nie zgłasza błędów dla tego
   źródła.

Most aktualizuje koszt co godzinę i ponownie analizuje ostatnie 7 dni, dzięki
czemu uwzględnia opóźnione importy. Po zmianie ceny lub mapowania przelicza dane
od początku okresu obowiązywania taryfy. Koszt obejmuje te same zmienne składniki
brutto co sensor ceny; nie zawiera miesięcznych opłat stałych.

Koszt liczy się od początku obowiązywania taryfy: energia zapisana wcześniej nie
jest wyceniana. Po zmianie taryfy na kolejny rok narastająca suma kosztu
kontynuuje wartość z końca poprzedniego roku, więc wykres w panelu Energia nie
robi skoku.

Ta opcja jest odseparowana od zwykłej encji ceny. Liczniki udostępniające encję
`kWh` z `state_class: total` albo `total_increasing` — np. WM-Bus, ESPHome czy
własny podlicznik — nadal korzystają bezpośrednio z sensora bieżącej ceny i nie
wymagają włączania mostu.

G13s korzysta z godzinowego trybu mostu zamiast mnożenia całego rejestru przez
jedną stawkę. Encjowy licznik `kWh` nadal może działać bez mostu, bezpośrednio z
sensorem bieżącej ceny w panelu Energia.

## Net-billing: cena energii wprowadzonej do sieci

Prosument w systemie net-billing rozlicza energię wprowadzoną do sieci według
rynkowej ceny giełdowej publikowanej przez PSE, a nie według stawki sprzedawcy
za pobór. Projekt obsługuje dwa tryby tej ceny:

- **RCE** (rynkowa cena energii) — okresy 15-minutowe, publikowana przez PSE
  dzień przed dobą handlową w [API RCE](https://api.raporty.pse.pl/api/rce-pln);
  dotyczy prosumentów rozliczanych w net-billingu od 1.07.2024;
- **RCEm** (rynkowa miesięczna cena energii) — jedna cena na cały miesiąc,
  publikowana na [stronie RCEm PSE](https://www.pse.pl/oire/rcem-rynkowa-miesieczna-cena-energii-elektrycznej);
  dotyczy prosumentów sprzed tej daty, którzy pozostali przy rozliczeniu
  miesięcznym.

Wybierz tryb zgodny z Twoją umową z OSD — integracja nie rozlicza obu naraz.
RCE i RCEm są cenami **netto**; nic się do nich nie dolicza — ani VAT, ani
akcyza.

### Współczynnik korygujący 1,23

Od 1.02.2025 wartość depozytu prosumenckiego mnoży się przez ustawowy
współczynnik korygujący **1,23** (ustawa o OZE). Projekt nie narzuca tej
wartości: domyślnie stosuje `1.0`, czyli surową cenę PSE bez przeliczenia.
To nie jest VAT — RCE i RCEm są cenami netto i nic się do nich nie dolicza.
Ustaw współczynnik jawnie, jeżeli dotyczy Twojej umowy:

- w Home Assistant — pole **Współczynnik korygujący depozytu** w opcjach
  wpisu, wybierane z listy dwóch wartości (`1,23` albo `1,0`);
- w usłudze Docker — pole `export_correction` profilu w
  `service/config.yaml`, w którym podaje się liczbę z zakresu 0.5–2.0.

### Ujemna RCE

RCE bywa ujemna. Zgodnie z ustawą o OZE wartość rozliczeniowa jest wtedy równa
zero, a depozyt prosumencki się nie zmniejsza. Surowa, ujemna cena PSE
pozostaje widoczna — w atrybucie sensora „Cena RCE netto [PLN/kWh]” oraz w
polu `raw_net` usługi Docker — ale nie wpływa na wartość rozliczeniową.

W trybie RCE integracja dodaje osobną encję binarną **Ujemna cena RCE**, żeby
automatyzacja nie musiała odróżniać „zero, bo ujemna” od „zero, bo taka jest
cena” za pomocą szablonu. Encja jest włączona, gdy surowa RCE bieżącego
okresu jest mniejsza od zera, a jej atrybuty pokazują też liczbę i najbliższy
termin ujemnych okresów z prognozy. Odpowiednikiem w usłudze Docker jest
klucz `negative` w bloku `export` oraz temat MQTT `export_negative`. Flaga
pozwala zbudować automatyzację, która wstrzymuje eksport do sieci albo
przekierowuje energię do magazynu na czas ujemnej ceny.

### Publikacja RCEm

RCEm za dany miesiąc jest publikowana 11. dnia miesiąca następnego. Do tego
czasu obowiązuje ostatni znany miesiąc. PSE może później opublikować
„skorygowaną RCEm”, która ma pierwszeństwo przed pierwotną wartością.

Encja ceny pokazuje zawsze cenę znaną w danej chwili. Panel Energia zapisuje
wartość zwrotu na bieżąco i nie przelicza jej, gdy cena się później zmieni.
Jeśli energia oddana w danym miesiącu ma zostać wyceniona jego własną RCEm,
użyj statystyki zwrotu opisanej w sekcji
[Statystyka zwrotu dla RCEm](#statystyka-zwrotu-dla-rcem).

### Konfiguracja w Home Assistant

1. Otwórz **Ustawienia → Urządzenia i usługi → Polish Energy Prices →
   Konfiguruj**.
2. W polu **Rozliczenie energii wprowadzonej do sieci** wybierz `RCE` albo
   `RCEm`, albo zostaw `Wyłączone`.
3. W razie potrzeby ustaw **Współczynnik korygujący depozytu**.

Integracja tworzy encję **Cena energii wprowadzonej do sieci** (`PLN/kWh`).
Jej atrybuty:

- „Cena netto [PLN/kWh]” — wartość rozliczeniowa, z ujemną RCE przyciętą do
  zera;
- „Cena RCE netto [PLN/kWh]” albo „Cena RCEm netto [PLN/kWh]” — surowa cena
  PSE, także ujemna;
- „Współczynnik korygujący”, „Podstawa rozliczenia”, „Okres rozliczeniowy”;
- „VAT i akcyza” — zawsze „Nie dotyczy (ceny netto)”;
- „Znane okresy” i „Ceny kolejnych okresów” — tylko w trybie RCE;
- „Źródło ceny”, „Ostatnia kontrola”, „Ostatnia aktualizacja”, „Ostatnia
  publikacja PSE”, „Ostatni błąd”.

### Wpięcie w panel Energia

1. W konfiguracji panelu Energia otwórz sekcję **Zwrot do sieci**.
2. Wybierz **Użyj encji z bieżącą ceną**.
3. Wskaż encję **Cena energii wprowadzonej do sieci**.

W trybie RCE to wystarcza, bo cena każdego kwadransa jest znana dzień
wcześniej. W trybie RCEm lepiej użyć statystyki zwrotu opisanej niżej.

### Bilansowanie godzinowe

Sprzedawca rozlicza net-billing po bilansowaniu godzinowym (art. 4 ust. 2b
ustawy o OZE). Dla każdej godziny odejmuje energię oddaną od pobranej, obie
zsumowane ze wszystkich faz. Dodatni wynik to pobór, ujemny to oddanie, a
drugi kierunek w tej godzinie wynosi zero.

Dane godzinowe z liczników zwykle są surowe: w tej samej godzinie może być
i pobór, i oddanie. Dotyczy to także danych operatora pobieranych przez API.
eLicznik TAURON pokazuje je na stronie jako zbilansowane, ale API zwraca
osobno pobór i oddanie.

Polish Energy Prices sam nie bilansuje. Liczy z tych statystyk, które mu
wskażesz, dlatego wskaż statystyki już zbilansowane:

- **Tauron AMIplus** – włącz opcję **Obliczanie bilansowania godzinowego**
  i przypisz statystyki `…_balanced_consumption_zone_<strefa>` do stref oraz
  `…_balanced_generation` jako statystykę energii oddanej.
- **Inna integracja, wM-Bus, podlicznik** – jeśli źródło nie bilansuje,
  potrzebujesz statystyk zbilansowanych przygotowanych inaczej. Bez nich
  statystyka zwrotu, koszty energii i szacowany stan depozytu będą zawyżone
  o energię, która w tej samej godzinie została i pobrana, i oddana.

Statystyki zbilansowane wskaż w obu miejscach: w integracji i w panelu
Energia. Wtedy energia w panelu zgadza się z kosztami i z fakturą.

### Statystyka zwrotu dla RCEm

#### Po co

Sprzedawca rozlicza energię oddaną w danym miesiącu według RCEm tego samego
miesiąca. Tymczasem PSE publikuje ją dopiero 11. dnia miesiąca następnego.
Panel Energia, któremu wskazano encję z bieżącą ceną, mnoży każdą oddaną
kilowatogodzinę przez cenę obowiązującą w chwili pomiaru i zapisuje wynik na
stałe. Energia z danego miesiąca zostaje więc wyceniona ceną z poprzedniego
albo nawet przedprzedniego miesiąca i nic tego później nie poprawia.

Statystyka zwrotu rozwiązuje ten problem. Integracja sama liczy narastającą
kwotę zwrotu w walucie Home Assistant i przelicza ją wstecz, gdy tylko pojawi
się cena, której wcześniej brakowało.

#### Jak to działa

Każda godzina oddawania energii należy do jednego miesiąca kalendarzowego
według czasu polskiego. Godzina od północy do pierwszej w nocy pierwszego dnia
miesiąca należy już do nowego miesiąca, niezależnie od czasu letniego czy
zimowego.

Dla każdego miesiąca integracja używa jednej z dwóch cen:

- **ceny ostatecznej** — gdy RCEm tego miesiąca jest już opublikowana, a jeśli
  PSE wydało skorygowaną RCEm, to właśnie ona;
- **ceny tymczasowej** — gdy RCEm tego miesiąca jeszcze nie ma. Wtedy liczy się
  ostatnia opublikowana cena wcześniejszego miesiąca.

Kwota za godzinę to energia oddana w tej godzinie × cena miesiąca ×
współczynnik korygujący depozytu. Kwoty sumują się narastająco od początku
statystyki.

Integracja zapamiętuje, z jakich cen ostatnio liczyła. Gdy PSE opublikuje nową
RCEm albo skorygowaną RCEm, zestaw cen się zmienia i integracja przelicza całą
statystykę od początku: godziny wyceniane dotąd ceną tymczasową dostają cenę
ostateczną, a wszystkie późniejsze sumy narastające przesuwają się o różnicę.
Ta sama pełna przeliczka następuje po zmianie współczynnika korygującego.

Przykład przy współczynniku 1,23:

1. 15 kwietnia oddajesz do sieci 10 kWh. RCEm za kwiecień jeszcze nie istnieje,
   ostatnia opublikowana jest marcowa: 0,30 zł/kWh. Statystyka dopisuje
   tymczasowo 10 × 0,30 × 1,23 = 3,69 zł.
2. 11 maja PSE publikuje RCEm za kwiecień: 0,25 zł/kWh. Integracja wykrywa nową
   cenę i przelicza historię. Te same 10 kWh są teraz warte
   10 × 0,25 × 1,23 = 3,08 zł, a panel Energia pokazuje dla 15 kwietnia nową
   wartość.
3. Energia oddana w maju jest do 11 czerwca wyceniana tymczasowo ceną
   kwietniową. Potem historia przelicza się ponownie.

Pozostałe zasady:

- **Aktualizacja.** Statystyka odświeża się co godzinę. Między zmianami cen
  integracja nadpisuje tylko ostatnie 7 dni, co wystarcza na opóźnione odczyty
  licznika. Stronę RCEm integracja sprawdza co 12 godzin, więc nowa cena może
  trafić do statystyki nawet kilkanaście godzin po publikacji przez PSE.
- **Początek statystyki.** Statystyka zaczyna się od pierwszego dnia
  najwcześniejszego miesiąca, dla którego integracja zna RCEm. Przy pierwszym
  uruchomieniu jest to do 14 miesięcy wstecz. Energia sprzed tej daty nie jest
  wyceniana, bo nie ma dla niej ceny. Raz ustalony początek się nie przesuwa.
  Ceny miesięcy, które wypadają z bieżącej listy PSE, integracja zachowuje, żeby
  starsza część historii nie straciła wyceny.
- **Zmiana źródła.** Po wskazaniu innej statystyki energii oddanej integracja
  usuwa dotychczasową statystykę zwrotu i buduje ją od nowa. Dzięki temu sumy
  nie mieszają danych z dwóch liczników.
- **Luki w danych.** Jeśli Home Assistant nie działał i między odczytami brakuje
  kilku godzin, cała energia z przerwy dostaje cenę miesiąca godziny, w której
  odczyt się pojawił. Ma to znaczenie tylko wtedy, gdy przerwa obejmuje przełom
  miesięcy.
- **Spadek sumy.** Jeśli narastająca suma energii oddanej zmaleje, na przykład
  po ręcznej korekcie statystyki, integracja traktuje to jak wymianę licznika.
  Godzina ze spadkiem nie dostaje kwoty, a kolejne przyrosty liczą się od nowej
  sumy. Każde przeliczenie zapisuje w dzienniku jedno ostrzeżenie z liczbą
  spadków i godziną pierwszego.

#### Wymagania

- Tryb rozliczenia energii wprowadzonej do sieci ustawiony na `RCEm`.
- Narastająca statystyka energii **oddanej** do sieci w `kWh` z sumą
  (`has_sum: true`). Może to być zwykły sensor licznika albo statystyka
  zewnętrzna importera. Nie wybieraj statystyki energii pobranej.

#### Włączenie

1. Otwórz **Ustawienia → Urządzenia i usługi → Polish Energy Prices →
   Konfiguruj**.
2. Ustaw **Rozliczenie energii wprowadzonej do sieci** na `RCEm` i włącz
   **Utwórz statystykę zwrotu dla RCEm**.
3. W kolejnym kroku wskaż narastającą statystykę energii oddanej do sieci.
4. Zapisz ustawienia i w **Narzędzia deweloperskie → Statystyki** poczekaj na
   nową statystykę:

   ```text
   polish_energy_price:<id_wpisu>_compensation_rcem
   ```

   Pierwsze przeliczenie historii może potrwać kilka minut. Jeśli statystyka
   nie powstaje, przyczynę pokazuje wpis w **Ustawienia → Naprawy**, na przykład
   brak statystyki źródłowej albo brak znanej ceny RCEm. Wpis znika po
   pierwszym udanym przeliczeniu.

#### Wpięcie w panel Energia

1. W konfiguracji panelu Energia otwórz sekcję **Zwrot do sieci**.
2. Jako statystykę energii pozostaw tę samą statystykę energii oddanej, którą
   wskazano integracji.
3. W sposobie śledzenia zwrotu wybierz opcję statystyki śledzącej całkowitą
   kwotę zwrotu i wskaż `polish_energy_price:…_compensation_rcem`.
4. Nie wskazuj jednocześnie encji **Cena energii wprowadzonej do sieci**. Ma
   ona jednostkę `PLN/kWh`, a statystyka zwrotu jest kwotą narastającą w `PLN`.

#### Czego statystyka nie robi

- Sama nie liczy salda depozytu prosumenckiego, jego wygasania ani zwrotu
  niewykorzystanych środków. Pokazuje wartość energii oddanej, jaka trafia do
  depozytu. Szacunek salda daje osobny czujnik, opisany w sekcji
  [Szacowany stan depozytu](#szacowany-stan-depozytu).
- Nie dolicza VAT ani akcyzy. RCEm jest ceną netto, a jedynym mnożnikiem jest
  współczynnik korygujący depozytu.
- Działa tylko w Home Assistant, bo korzysta z bazy statystyk rejestratora.
  Usługa Docker i MQTT publikują wyłącznie bieżącą cenę.
- Nie jest potrzebna w trybie RCE.

### Szacowany stan depozytu

Czujnik **Szacowany stan depozytu** (PLN) pokazuje, ile pieniędzy zostało
w depozycie prosumenckim i kiedy wygasną kolejne kwoty. Punktem wyjścia jest
saldo z faktury. Od tego miesiąca integracja liczy dalej sama: dopisuje
wartość energii oddanej, odejmuje koszt energii pobranej i usuwa środki, którym
minęło 12 miesięcy.

> **To jest szacunek, nie stan konta u sprzedawcy.** Wiążące jest saldo
> z faktury albo z eBOK. Czujnik może się od niego różnić o kilka, a przy
> dużym eksporcie o kilkadziesiąt złotych. Powody opisuje
> [Skąd biorą się różnice](#skąd-biorą-się-różnice). Po każdej fakturze
> wpisz nowe saldo, a błąd zacznie się liczyć od zera.

#### Włączenie

1. Skonfiguruj rozliczenie **RCEm** i
   [statystykę zwrotu](#statystyka-zwrotu-dla-rcem) ze statystyką energii
   oddanej.
2. Przypisz statystyki poboru do wszystkich stref taryfy (zob.
   [Liczniki udostępniające tylko statystyki zewnętrzne](#liczniki-udostępniające-tylko-statystyki-zewnętrzne)).
3. W **Opcjach** przejdź do kroku **Statystyka energii oddanej do sieci** i
   podaj początkowy stan depozytu jednym z dwóch sposobów:
   - **zalecany: Transze depozytu z faktury** – wklej tabelę z faktury, kolumnę
     **Wartość pozostała do rozliczenia**, po jednym wierszu na transzę: data
     (ostatni dzień miesiąca oddania energii) i kwota, np. `2025-07-31 120,24`.
     Można też wkleić całe wiersze tabeli: liczy się pierwsza data i ostatnia
     kwota w wierszu. Liczy się miesiąc oddania energii. Jeśli sprzedawca podaje
     datę przypisania z następnego miesiąca (np. 1.03 dla energii z lutego),
     wpisz datę z miesiąca energii. Najnowszy miesiąc musi być zakończony.
     Saldo i miesiąc są wtedy pomijane;
   - zapasowy: **Saldo depozytu z faktury** (kwota w PLN) i **Ostatni miesiąc
     energii ujęty w saldzie** – dowolny dzień tego miesiąca (np. 28.02.2026).
     Saldo obejmuje transzę za ten miesiąc.
4. Zapisz. Wpis przeładuje się, a czujnik pojawi się na urządzeniu wpisu.

Czujnik nie powstaje dla taryf G13s i G14dynamic ani wtedy, gdy brakuje
któregoś z powyższych ustawień. Jeśli nie da się go policzyć (np. saldo jest
większe niż wszystko, co mogło wpłynąć w ostatnich 12 miesiącach, albo brakuje
RCEm za miesiąc z eksportem), w **Ustawienia → Naprawy** pojawi się komunikat
z przyczyną. Aby wyłączyć czujnik, wyczyść pola transz oraz salda.

#### Co pokazuje czujnik

- **Stan** – saldo po ostatnim zakończonym miesiącu.
- **Transze** – środki pogrupowane według miesiąca, w którym oddano energię:
  ile zostało i po rozliczeniu którego miesiąca wygasną.
- **Najbliższe wygaśnięcie** – najstarsza transza, jej kwota i szacowany zwrot,
  jeśli do tego czasu nic z niej nie zejdzie. Do tego:
  - **Szacowana utrata depozytu** = max(0, kwota − koszt bieżącego miesiąca −
    20% × wartość energii transzy). Tyle przepadnie, jeśli nie zużyjesz
    więcej energii. Zużycie tej kwoty kosztuje tylko dystrybucję. Każda
    złotówka zużyta ponad nią zmniejsza zwrot o złotówkę.
  - **Strefy** – dla każdej strefy: ile kWh pokrywa ta kwota (utrata / cena
    energii czynnej brutto) i ile płacisz z własnej kieszeni za kWh (zmienna
    dystrybucja brutto, bez opłat stałych). Wartości kWh są alternatywne.
  - **Wygasa w bieżącym miesiącu** i **Uwagi** – gdy transza wygasa później,
    kolejne miesiące też ją zjedzą, więc utrata jest zawyżona. Gdy wartość
    energii transzy z faktury jest szacowana (kwota / 1,23), zwrot jest
    zaniżony, a utrata zawyżona. Obie sytuacje opisuje lista **Uwagi**.
- **Bieżący miesiąc** – koszt i wpływ od początku miesiąca. Nie zmieniają
  stanu, dopóki miesiąc się nie skończy.
- **Saldo startowe**, **Miesiąc salda startowego** i **Źródło salda
  startowego** – od czego zaczęto liczyć (transze z faktury albo saldo).

Czujnik nie ma historii długoterminowej (nie jest statystyką), więc nie
podpina się go do panelu Energia.

#### Skąd biorą się dane

| Wielkość | Źródło |
|---|---|
| Saldo startowe | Pole **Transze depozytu z faktury** albo **Saldo depozytu z faktury** w opcjach |
| Energia oddana w miesiącu | Miesięczna zmiana statystyki energii oddanej |
| Energia pobrana w miesiącu | Miesięczna zmiana statystyk poboru przypisanych do stref |
| Cena energii pobranej | Cena energii czynnej brutto strefy z wpisu (z akcyzą i VAT, bez dystrybucji i opłat stałych) |
| RCEm | 14 ostatnich miesięcy z koordynatora; starsze z archiwum na stronie PSE, zapamiętywane we wpisie |
| Współczynnik | 1,23 dla energii od lutego 2025, 1,0 wcześniej (z ustawy, nie z pola **Współczynnik korygujący depozytu**) |

#### Jak to się liczy

1. **Wpływ.** Energia oddana w miesiącu M × RCEm(M) × współczynnik trafia do
   depozytu jako osobna transza na początku miesiąca M+1 (art. 4c ust. 4
   ustawy o OZE, tekst jedn. Dz.U. 2026 poz. 68). RCEm jest ceną netto,
   a koszt energii liczy się brutto, więc ustawa podnosi wpływ o 1,23, żeby
   obie strony były porównywalne. Współczynnik dopisała nowelizacja Dz.U. 2024
   poz. 1847 i według jej art. 31 obowiązuje od 1.02.2025. Energia oddana
   wcześniej liczy się po samej RCEm (1,0). Integracja przyjmuje, że chodzi
   o energię oddaną od lutego 2025, tak jak rozliczają to sprzedawcy.
2. **Koszt.** Za każdy miesiąc: energia pobrana w strefie × cena energii
   czynnej brutto tej strefy, zsumowane po strefach. Brutto, bo art. 4c ust. 3
   każe użyć ceny „uwzględniającej obowiązkowe obciążenia podatkowe
   i fiskalne”, czyli z VAT i akcyzą. Depozyt nie pokrywa dystrybucji ani
   opłat stałych (art. 4c ust. 2).
3. **Rozliczenie.** Koszt schodzi najpierw z najstarszej transzy (FIFO, art. 4c
   ust. 7). Gdy saldo się skończy, resztę płacisz Ty i nie przechodzi ona na
   kolejne miesiące.
4. **Wygaśnięcie.** Transza z miesiąca M może pokrywać koszty do miesiąca M+12
   włącznie (art. 4c ust. 5). Potem znika z salda. Zwrot za nią to mniejsza
   z kwot: reszta transzy albo 20% × energia(M) × RCEm(M), bez współczynnika
   1,23 (art. 4 ust. 11a pkt 1). Nadwyżka przepada (art. 4c ust. 6).
5. **Saldo z faktury** to stan po rozliczeniu kosztu ostatniego miesiąca,
   razem z transzą za ten miesiąc. Integracja rozkłada je na transze z 12
   miesięcy (D-11..D), od najnowszej wstecz, aż suma zrówna się z saldem.
   Tak ustala, kiedy wygasną środki, których faktura nie rozpisuje. Przy
   transzach z faktury rozpisania nie ma, bo faktura podaje je wprost.

#### Co na co wpływa

- Więcej energii oddanej w miesiącu M → większa transza za M, widoczna
  dopiero po publikacji RCEm za M (ok. 11. dnia miesiąca M+1).
- Korekta RCEm przez PSE → zmiana transzy za ten miesiąc przy następnym
  odświeżeniu (co godzinę).
- Większy pobór → szybciej schodzą najstarsze transze, więc mniej środków
  wygasa i mniejszy jest zwrot.
- Zmiana cen energii we wpisie → przeliczenie kosztów wszystkich miesięcy po
  saldzie startowym (patrz niżej).
- Nowe saldo z faktury → wszystko liczone od nowa od tego miesiąca.

#### Skąd biorą się różnice

- Koszt liczony jest według bieżących cen wpisu, także dla miesięcy sprzed
  ich zmiany.
- Integracja sama nie bilansuje godzin. Przy statystykach surowych zawyżone
  będą i wpływ, i koszt. Zobacz [Bilansowanie godzinowe](#bilansowanie-godzinowe).
- Krok jest miesięczny, a saldo z faktury traktowane jest jako stan na koniec
  wybranego miesiąca. Okres rozliczeniowy kończący się w środku miesiąca
  przesuwa wynik.
- Sprzedawca księguje faktury z opóźnieniem i może rozliczać RCEm wstępną,
  a nie skorygowaną.
- Zwrot za wygasłe środki jest tylko szacunkiem w atrybutach i nie zmienia
  salda.
- Sprzedawca liczy z RCEm aktualną w dniu faktury, więc późniejsza korekta PSE
  zmienia wynik integracji, i z kWh zaokrąglonych do całości.

### Usługa Docker: HTTP i MQTT

Profil z ustawionym `export_settlement` udostępnia dodatkowo zasoby
`/api/export` (wszystkie profile) i `/api/export/<profil>`:

```bash
curl http://localhost:8080/api/export/dom
```

Odpowiedź zawiera blok ceny eksportu oraz listę nadchodzących okresów (tylko
w trybie RCE). Profil bez rozliczenia eksportu zwraca dla tego zasobu `404`.

MQTT publikuje retained temat `<prefiks>/<profil>/export` z tym samym blokiem
i listą okresów oraz skalary `export_price_net`, `export_raw_net`,
`export_period` i `export_settlement`. Profile bez rozliczenia eksportu nie
otrzymują tych tematów.

Opłaty stałe i salda miesięczne nie są w zakresie usługi Docker. Szacunek
salda depozytu liczy tylko integracja Home Assistant. Sam limit zwrotu zależy od trybu rozliczenia:
środki niewykorzystane w ciągu 12 miesięcy podlegają zwrotowi do 20% wartości
depozytu miesięcznego przy RCEm, a od 1.02.2025 do 30% przy rozliczeniu
godzinowym RCE.

## Co dokładnie zawiera cena

Stan encji to koszt krańcowy:

```text
energia czynna brutto = (cena netto + 0,005 zł/kWh akcyzy) × 1,23
+ (sieć zmienna + jakościowa + OZE + kogeneracyjna) × 1,23
```

Atrybuty encji pokazują aktywną strefę, rozbicie kwoty, jawny składnik akcyzy,
adres użytego arkusza URE oraz czas ostatniej kontroli i aktualizacji. Ceny
energii w arkuszu URE są już cenami brutto „z akcyzą i VAT”, dlatego integracja
nie dolicza akcyzy drugi raz. Akcyza nie dotyczy dystrybucji.

Cena nie obejmuje opłat
miesięcznych: składnika stałego sieciowego, abonamentu, opłaty handlowej ani
ryczałtowej opłaty mocowej gospodarstwa domowego. Tych opłat nie da się uczciwie
przeliczyć na bieżącą cenę jednej dodatkowej kWh bez założenia miesięcznego
zużycia.

## Źródła danych

Automatyzacja rozdziela źródła zgodnie z tym, kto ustala daną opłatę:

- cena energii czynnej: najnowszy arkusz XLSX dla gospodarstw domowych na
  stronie URE „Masz wybór”; dla G13s i G14dynamic właściwy oficjalny cennik
  ofertowy TAURON;
- strefy G14dynamic: Energetyczny Kompas PSE;
- składnik zmienny sieciowy i stawka jakościowa — aktualna taryfa lub wyciąg
  opublikowany przez właściwego OSD; dla ENEA i ENERGA używany jest również
  oficjalny serwis dokumentów ENERGA, a dla PGE jego dokument operatora;
- opłata OZE — tabela „Stawki opłaty OZE” w BIP URE;
- opłata kogeneracyjna — rozporządzenie wyszukiwane przez oficjalne API ELI i
  pobierane z Dziennika Ustaw;
- cena energii wprowadzonej do sieci w trybie RCE — [API RCE
  PSE](https://api.raporty.pse.pl/api/rce-pln);
- cena energii wprowadzonej do sieci w trybie RCEm — [strona RCEm
  PSE](https://www.pse.pl/oire/rcem-rynkowa-miesieczna-cena-energii-elektrycznej).

Taryfa PSE nie jest źródłem ceny dla klienta końcowego. Stawka jakościowa jest
odczytywana z dokumentu OSD, który stosuje ją w rozliczeniach swoich odbiorców.

Każdy PDF musi potwierdzać właściwy rok i zawierać kompletną liczbę stref, a
wartości muszą przejść kontrolę zakresów. Zmiana adresu dokumentu nie wystarcza
do aktualizacji ceny. W atrybutach sensora dostępne są osobne adresy źródeł,
czas ostatniej kontroli, czas ostatniej poprawnej aktualizacji i ostatni błąd.

Arkusz URE zawiera wyłącznie oferty **sprzedaży energii** i nie obejmuje kosztów
dystrybucji; integracja nie przypisuje mu danych, których w nim nie ma.

Home Assistant opisuje [encje sensorów](https://developers.home-assistant.io/docs/core/entity/sensor/)
i [konfigurację taryf w panelu Energia](https://www.home-assistant.io/docs/energy/electricity-grid/)
w oficjalnej dokumentacji.

## Testy

Testy nie wymagają instalacji Home Assistant:

```bash
python3 -m pip install -r service/requirements.txt
python3 -m unittest discover -s tests -v
python3 -m compileall -q custom_components service tests
```

Sprawdzane jest m.in. pokrycie każdej godziny 2026 r. dla 20 taryf ze stałym
harmonogramem, mapowanie G14dynamic z danych PSE, zmiany sezonowe, weekendy,
święta (w tym Wigilia), własne godziny ENEA G12 oraz licznik pracujący stale
według czasu zimowego.
