# AGENTS.md: Step-app

## O projekcie

**Steppa--** to aplikacja do śledzenia treningów. Użytkownik startuje trening, może go wstrzymać i wznowić, a po zakończeniu dostaje punkty. Punkty wymienia na własne nagrody (np. cheat meal, zakup). Docelowo dojdą codzienne wyzwania, rankingi i znajomi.

Projekt powstaje w ramach **mentoringu z backendu**. Głównym celem jest nauka popularnych wzorców backendowych na realnym przykładzie, a nie jak najszybsze dowiezienie funkcji.

**Najważniejsza zasada współpracy:** każde rozwiązanie w kodzie musi dać się prosto wyjaśnić i uzasadnić na spotkaniu z mentorem. Nie dodawaj wzorców ani zabezpieczeń „na zapas”, których potrzeby nie da się pokazać na konkretnym scenariuszu w tej aplikacji.

## Stack

- **Monorepo:** `backend/` + `frontend/` + `docker-compose.yml` w katalogu głównym.
- **Backend:** Python 3.12, FastAPI.
- **Baza:** PostgreSQL 18. Jedna baza na write model i read model.
- **Dostęp do bazy:** SQLAlchemy 2.0 (async, sterownik asyncpg).
- **Migracje:** Alembic.
- **Jakość:** pytest, ruff, mypy (strict).
- **Frontend:** React + TypeScript + Vite. Bardzo prosty, służy tylko do obsługi API. Requesty na `/api/*` idą przez proxy Vite do backendu.
- **Uruchomienie:** Docker Compose (usługi `db`, `api`, `web`).

## Architektura: heksagonalna (porty i adaptery)

### Warstwy

- **Domena:** czyste reguły biznesowe (trening, statusy, liczenie punktów). Zero importów FastAPI, SQLAlchemy, asyncpg ani innych bibliotek infrastruktury.
- **Porty:** interfejsy (`typing.Protocol`) opisujące, czego aplikacja potrzebuje od świata, np. `WorkoutRepository`, `PointsLedger`, `StatsReadModel`, `UnitOfWork`.
- **Use case'y:** commandy i query (CQRS). Korzystają wyłącznie z domeny i portów.
- **Adaptery wejściowe:** FastAPI (routery). Cienkie: parsują request, wołają use case, tłumaczą wynik i błędy na HTTP.
- **Adaptery wyjściowe:** implementacje portów w Postgresie
- **Composition root:** jedno miejsce (`main.py` / zależności FastAPI), które składa use case'y z konkretnymi adapterami. Wstrzykiwanie zależności przez konstruktor.

### Zasady

- **Zależności wskazują do środka:** adaptery importują domenę i porty, nigdy odwrotnie.
- **Porty nazywamy potrzebą biznesową, a nie technologią** (`StatsReadModel`, nie `PostgresGateway`).
- **Modele SQLAlchemy żyją tylko w adapterze Postgres.** Repozytorium mapuje je na obiekty domeny. Nie używamy modeli ORM jako modeli domeny ani schematów API.
- **Błędy tłumaczymy między warstwami:** błąd bazy → błąd domeny (adapter) → kod HTTP (router). Domena nie zna kodów HTTP.
- **Granicę transakcji wyznacza use case** przez port `UnitOfWork` (wyjście bez błędu = COMMIT, z błędem = ROLLBACK).
- **Logika biznesowa w domenie,** nie w use case'ach ani routerach (unikamy anemicznej domeny).
- **Bez przerostu formy:** prosty CRUD bez logiki nie potrzebuje portów i mapowań.

### Struktura (package by feature)

```
backend/app/
  main.py                  # composition root: składa use case'y z adapterami
  shared/
    config.py              # ustawienia z .env
    db.py                  # połączenie z bazą, sesje
    auth.py                # wspólny krok auth, user_id z tokena
  workouts/
    domain.py              # Workout, statusy, reguły
    ports.py               # WorkoutRepository, StatsReadModel, UnitOfWork
    commands.py            # StartWorkout, PauseWorkout, ResumeWorkout, FinishWorkout
    queries.py             # GetTodayStats
    api.py                 # routery FastAPI (adapter: HTTP → use case)
    postgres/              # adapter: implementacja portów w Postgresie
      models.py            # modele SQLAlchemy (tabele)
      repositories.py      # repozytoria, mapowanie wiersz ↔ domena
backend/migrations/        # Alembic
backend/tests/
  fakes.py                 # adaptery w pamięci do testów use case'ów
```

## CQRS

- **Commandy** zmieniają stan: `StartWorkout`, `PauseWorkout`, `ResumeWorkout`, `FinishWorkout`.
- **Query** tylko czytają: `GetTodayStats` (później ranking, historia).
- **Read model** to osobne tabele w Postgresie (na start `user_daily_stats`), aktualizowane **w tej samej transakcji** co write model. Dzięki temu nie potrzebujemy outboxa ani kolejki, a dane nie mogą się rozjechać.
- Query czytają z read modelu, a nie liczą agregacji z tabeli `workouts`.
- Decyzje biznesowe (np. czy stać usera na nagrodę) zawsze podejmujemy na danych źródłowych (write model), nigdy na read modelu.

## Reguły domenowe

- **Statusy treningu:** `ACTIVE`, `PAUSED`, `FINISHED`. Przejścia: Start → ACTIVE, Pauza: ACTIVE → PAUSED, Wznów: PAUSED → ACTIVE, Stop: ACTIVE/PAUSED → FINISHED.
- **Jeden trwający trening na użytkownika.** Start przy treningu ACTIVE/PAUSED → 409. Ochrona przed równoległymi kliknięciami: unikalny indeks częściowy w bazie (`user_id WHERE status IN ('ACTIVE','PAUSED')`), a jego naruszenie adapter zamienia na błąd domeny → 409.
- **Czas aktywny nie obejmuje pauz.** Liczony z `last_resumed_at` i sumowany w `active_seconds`.
- **Punkty i kcal** liczone przy zakończeniu, zależnie od kategorii i czasu aktywnego.
- **Zakończenie jest idempotentne:** Stop na treningu FINISHED zwraca 200 z zapisanym wynikiem i niczego nie zmienia. Nie używamy Idempotency-Key dla treningów.
- **Pauza, wznowienie i zakończenie blokują wiersz treningu** (`SELECT ... FOR UPDATE` w transakcji), żeby równoległe requesty nie naliczyły punktów dwa razy.
- **Punkty to ledger** (`points_ledger`): wpisy tylko dopisujemy, nigdy nie edytujemy ani nie usuwamy. Korekty robimy wpisem korygującym. Saldo = suma wpisów.

## Bezpieczeństwo i auth

- Wspólny krok auth (dependency FastAPI) przed każdym endpointem: brak, nieprawidłowy lub wygasły token → **401**.
- **`user_id` zawsze bierzemy z tokena, nigdy z danych od klienta.**
- Zasób nie istnieje lub należy do innego usera → **404** (nie 403, żeby nie zdradzać, że zasób istnieje).
- Procesy wewnętrzne (np. przyszłe workery) nie przechodzą przez auth użytkownika.

## Model danych (na start)

- **`workouts`**: `id`, `user_id`, `category` (TEXT + CHECK: walk/run/bike/gym), `status` (TEXT + CHECK), `started_at`, `last_resumed_at` (NULL gdy nie ACTIVE), `active_seconds`, `points`, `kcal`, `finished_at` (NULL dopóki trwa), `created_at`, `updated_at`. Wszystkie czasy jako `TIMESTAMPTZ`, liczby z CHECK >= 0.
  - Ograniczenia spójności: `FINISHED` ⇔ `finished_at IS NOT NULL`, `ACTIVE` ⇔ `last_resumed_at IS NOT NULL`.
  - Indeksy: unikalny częściowy (jeden trwający trening), `(user_id, started_at DESC)` dla historii.
- **`points_ledger`**: `id`, `user_id`, `amount`, `reason`, `reference_id`, `created_at`.
- **`user_daily_stats`** (read model): `user_id`, `day`, `points`, `kcal`, `active_seconds`; klucz główny `(user_id, day)`; aktualizacja przez upsert.

Reguły ważne w bazie egzekwujemy constraintami i indeksami, a nie tylko w kodzie. Sprawdzenie w kodzie daje czytelny komunikat, a baza daje gwarancję.

## Migracje (Alembic)

- Każda zmiana schematu to nowa migracja w repo, commitowana razem ze zmianą modelu.
- Po `alembic revision --autogenerate` **zawsze czytamy wygenerowany plik.** Zmiana nazwy kolumny wykrywana jest jako usuń/dodaj (utrata danych), a indeksy częściowe i ENUM-y bywają pomijane.
- Nie edytujemy migracji, które zostały już wykonane. Poprawka = nowa migracja.
- Nowa kolumna NOT NULL w tabeli z danymi musi mieć `server_default`.
- `downgrade` piszemy zawsze, ale na produkcji preferujemy „roll forward” (naprawa nową migracją).

## Testy

- **Domena:** czyste testy jednostkowe, bez infrastruktury.
- **Use case'y:** z adapterami w pamięci (fake), zegar wstrzykiwany, żeby sterować czasem.
- **Adaptery Postgres:** na prawdziwej bazie. Docelowo ten sam zestaw testów kontraktu dla adaptera w pamięci i Postgresa.

## Konwencje kodu

- Typowanie wszędzie, mypy strict bez błędów, ruff bez błędów.
- Routery bez logiki biznesowej.
- Nazwy klas use case'ów jako czasowniki (`FinishWorkout`), błędy domeny jako rzeczowniki (`WorkoutNotFound`).
- Małe, czytelne kroki zamiast dużych zmian naraz.

## Jak ze mną pracować (dla Codex)

- Wyjaśniaj decyzje prostym językiem, jak dla juniora backendu. Przy nowym pojęciu podaj krótki przykład z tej aplikacji.
- Proponuj najprostsze rozwiązanie, które spełnia wymagania. Bardziej zaawansowane opcje opisz jako „na później”, zamiast od razu je implementować.
- Nie dodawaj nowej infrastruktury (Redis, kolejki, nowe usługi w Dockerze) bez wyraźnej prośby.
- Gdy zmiana dotyka architektury, schematu bazy albo reguł z tego pliku, najpierw opisz plan i poczekaj na akceptację.
- W opisach procesów (np. do diagramów) używaj zwykłego języka zamiast kodu.

## Na później (świadomie poza zakresem)

- Codzienne wyzwania (generowane przez scheduler), rankingi, znajomi i ligi.
- Nagrody i zakup za punkty: blokada portfela (`FOR UPDATE`) i Idempotency-Key dla zakupu.
- Kategorie zarządzane przez admina (tabela `categories` zamiast CHECK).
- Weryfikacja podejrzanych treningów (statusy `PENDING_VERIFICATION`, `REJECTED`).
- Dzień statystyk w strefie czasowej użytkownika (na start UTC).
- Redis jako read model, outbox + kolejka: tylko gdy pomiary pokażą potrzebę, jako nowe adaptery za istniejącymi portami.

## Komendy

```bash
cp .env.example .env
docker compose up --build                                        # cały stack
docker compose exec api pytest                                   # testy
docker compose exec api ruff check .                             # linter
docker compose exec api mypy app                                 # typy
docker compose exec api alembic revision --autogenerate -m "..." # nowa migracja
docker compose exec api alembic upgrade head                     # wykonanie migracji
```

Nie zostawiaj komentarzy swoich w kodzie.