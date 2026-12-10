# BacktestingApp

Aplikacja do analizy wykresów i backtestingu strategii inwestycyjnych, uruchamiana lokalnie w Dockerze.
Projekt na kurs **Bazy Danych**.

## Możliwości

- pobieranie danych rynkowych (yfinance, import plików CSV) dla akcji, ETF-ów, kryptowalut i kontraktów futures
- wykresy świecowe z nakładanymi wskaźnikami technicznymi
- strategie pisane jako pliki Pythona
- backtesting z symulacją zleceń i realizacji
- historia symulacji i porównywanie wyników strategii na różnych aktywach i okresach

## Stos technologiczny

- **PostgreSQL 17** w Dockerze
- **Python 3.12**, zarządzany przez [uv](https://docs.astral.sh/uv/)
- **Alembic** (migracje bazy), **psycopg 3**, **pytest**

## Wymagania

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

## Jak uruchomić

### Tylko Docker (bez lokalnego Pythona)

```bash
cp .env.example .env               # Windows PowerShell: copy .env.example .env
docker compose up -d db
docker compose run --rm migrate    # tworzy schemat bazy (alembic upgrade head)
```

### Środowisko deweloperskie (Docker + uv)

```bash
cp .env.example .env
docker compose up -d db
uv sync
uv run alembic upgrade head
uv run pytest
```

Baza jest dostępna na hoście pod portem `5433`.

## Dokumentacja

- [Diagram ERD](docs/database/erd.md)
