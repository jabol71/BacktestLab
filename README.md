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

```bash
cp .env.example .env
docker compose up -d db
docker compose run --rm migrate
```

Baza jest dostępna na hoście pod portem `5433`.

## Dokumentacja

- [Diagram ERD](docs/database/erd.md)
