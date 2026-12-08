## Uruchomienie

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:5173 (pokazuje status API)
- API: http://localhost:8000/health
- Dokumentacja API (Swagger): http://localhost:8000/docs
- Postgres: localhost:5432 (dane logowania z `.env`)

## Automatyczne anulowanie porzuconych treningów

Ktoś startuje bieg i zapomina kliknąć Stop. Bez limitu dostałby punkty za całą noc, a trwający trening
blokowałby mu start kolejnego. Dlatego trening, od którego startu minęło co najmniej **12 h** (pauzy też się
liczą), dostaje status `CANCELLED`: 0 punktów i kcal, bez wpisu w `points_ledger` i `user_daily_stats`.

Anulowanie dzieje się w dwóch miejscach:

- **Przy kliknięciu Stop:** `FinishWorkout` sprawdza limit i zamiast zakończyć trening, anuluje go. Ponowny Stop
  zwraca 200 i niczego nie zmienia.
- **W tle:** usługa `workout-cleanup` uruchamia co godzinę skrypt `app/workouts/cancel_expired.py`, który anuluje
  wszystkie przeterminowane treningi. Trening może więc zostać anulowany do około godziny po przekroczeniu limitu.

Skrypt pobiera treningi przez `FOR UPDATE SKIP LOCKED`: blokuje wiersze, które anuluje, a pomija te zablokowane
przez inny request. Jeśli użytkownik właśnie klika Stop, skrypt na niego nie czeka. Pominięty trening, jeśli nadal
trwa, sprawdzi przy następnym uruchomieniu.

Limit to stała `MAX_WORKOUT_DURATION` w `backend/app/workouts/domain/rules.py`. Mechanizm wymaga migracji `0005`:

```bash
docker compose exec api alembic upgrade head                      # migracja
docker compose logs workout-cleanup                               # ile treningów anulowano
docker compose exec api python -m app.workouts.cancel_expired     # ręczne uruchomienie
```
