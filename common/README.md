# common

Kontrakt API współdzielony przez backend i frontend. Pliki są w JSON, żeby oba języki
czytały je bez generatorów:

- `endpoints.json` – metody i ścieżki endpointów (bez prefiksu `/api`, który dodaje tylko proxy frontu).
- `workout-categories.json` – dozwolone kategorie treningu (te same co `ck_workouts_category` w bazie).
- `exercises.json` – katalog ćwiczeń siłowych (ten sam co `backend/app/shared/exercises.py`).

Frontend importuje je przez alias `@common/*`. Backend: `json.loads(Path(".../common/endpoints.json").read_text())`.
W Dockerze katalog jest montowany jako `/common`.
