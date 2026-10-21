# Diagram ERD — BacktestingApp v1

Schemat bazy danych PostgreSQL: **28 tabel** w 5 schematach (przestrzeniach nazw).
Pełny opis kolumn, ograniczeń, triggerów, funkcji i widoków: [specyfikacja](../superpowers/specs/2026-10-20-database-schema-design.md).

## Jak czytać diagram (notacja crow's foot)

| Symbol | Znaczenie |
|---|---|
| `\|\|` | dokładnie jeden |
| `\|o` | zero lub jeden |
| `o{` | zero lub wiele |
| `\|{` | jeden lub wiele |

Przykład: `strategy ||--|{ strategy_version` — każda wersja należy do dokładnie jednej strategii,
a strategia ma co najmniej jedną wersję.

| Kolor | Schemat | Tabele |
|---|---|---|
| niebieski | `market` | dane rynkowe (10) |
| zielony | `app` | profile i listy obserwowanych (3) |
| żółty | `chart` | wskaźniki i zapisane wykresy (5) |
| fioletowy | `strategy` | strategie i ich wersje (3) |
| czerwony | `backtest` | symulacja: zlecenia, realizacje, transakcje (7) |

## 1. Przegląd — mapa schematów

Strzałka `A → B` oznacza, że tabela A ma klucz obcy do tabeli B. Przerywana pętla przy `sim_order` to relacja rekurencyjna (zlecenie-rodzic w bracket order). Krotności relacji (crow's foot) pokazują diagramy szczegółowe niżej.

```mermaid
flowchart LR
    subgraph s_market["market — dane rynkowe (10)"]
        asset_class
        exchange
        trading_hours
        trading_session
        instrument
        data_source
        instrument_source_symbol
        timeframe
        data_import
        price_bar
    end
    subgraph s_app["app — profile i listy (3)"]
        user_profile
        watchlist
        watchlist_item
    end
    subgraph s_chart["chart — wykresy (5)"]
        indicator
        indicator_parameter
        chart_layout
        chart_indicator
        chart_indicator_param
    end
    subgraph s_strategy["strategy — strategie (3)"]
        strategy
        strategy_version
        strategy_parameter
    end
    subgraph s_backtest["backtest — symulacja (7)"]
        cost_model
        backtest_run
        backtest_param_value
        sim_order
        fill
        trade
        equity_point
    end

    trading_session --> trading_hours
    instrument --> asset_class
    instrument --> exchange
    instrument --> trading_hours
    instrument_source_symbol --> instrument
    instrument_source_symbol --> data_source
    data_import --> instrument_source_symbol
    data_import --> timeframe
    price_bar --> data_import
    price_bar --> instrument
    price_bar --> timeframe
    user_profile --> timeframe
    watchlist --> user_profile
    watchlist_item --> watchlist
    watchlist_item --> instrument
    indicator_parameter --> indicator
    chart_layout --> user_profile
    chart_layout --> instrument
    chart_layout --> timeframe
    chart_indicator --> chart_layout
    chart_indicator --> indicator
    chart_indicator_param --> chart_indicator
    chart_indicator_param --> indicator_parameter
    strategy_version --> strategy
    strategy_parameter --> strategy_version
    backtest_run --> strategy_version
    backtest_run --> user_profile
    backtest_run --> instrument
    backtest_run --> timeframe
    backtest_run --> cost_model
    backtest_param_value --> backtest_run
    backtest_param_value --> strategy_parameter
    sim_order --> backtest_run
    sim_order -.-> sim_order
    fill --> sim_order
    fill --> trade
    trade --> backtest_run
    equity_point --> backtest_run

    classDef market fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef app fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef chart fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef strategy fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef backtest fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class asset_class,exchange,trading_hours,trading_session,instrument,data_source,instrument_source_symbol,timeframe,data_import,price_bar market
    class user_profile,watchlist,watchlist_item app
    class indicator,indicator_parameter,chart_layout,chart_indicator,chart_indicator_param chart
    class strategy,strategy_version,strategy_parameter strategy
    class cost_model,backtest_run,backtest_param_value,sim_order,fill,trade,equity_point backtest
    style s_market fill:#eff6ff,stroke:#2563eb
    style s_app fill:#f0fdf4,stroke:#16a34a
    style s_chart fill:#fefce8,stroke:#ca8a04
    style s_strategy fill:#faf5ff,stroke:#9333ea
    style s_backtest fill:#fef2f2,stroke:#dc2626
```

## 2. Schemat `market` — dane rynkowe

```mermaid
erDiagram
    asset_class ||--o{ instrument : "klasyfikuje"
    exchange ||--o{ instrument : "notuje"
    trading_hours ||--o{ instrument : "wyznacza godziny"
    trading_hours ||--o{ trading_session : "składa się z"
    instrument ||--o{ instrument_source_symbol : "ma ticker w"
    data_source ||--o{ instrument_source_symbol : "zna jako"
    instrument_source_symbol ||--o{ data_import : "pobierany przez"
    timeframe ||--o{ data_import : "w interwale"
    data_import ||--o{ price_bar : "wstawił"
    instrument ||--o{ price_bar : "ma świece"
    timeframe ||--o{ price_bar : "w interwale"

    asset_class {
        smallint id PK
        varchar code UK "STOCK, ETF, CRYPTO, FUTURE, INDEX"
        varchar name
    }
    exchange {
        smallint id PK
        varchar code UK "CME, NASDAQ, NYSE, BINANCE"
        varchar name
        char country
    }
    trading_hours {
        smallint id PK
        varchar name UK "np. CME Equity Index"
        varchar timezone "IANA, np. America/Chicago"
    }
    trading_session {
        smallint id PK
        smallint trading_hours_id FK
        varchar session_type "RTH lub ETH"
        time start_time
        time end_time
    }
    instrument {
        bigint id PK
        varchar symbol "UK razem z exchange_id"
        varchar name
        smallint asset_class_id FK
        smallint exchange_id FK
        smallint trading_hours_id FK
        char currency "ISO 4217, np. USD"
        numeric tick_size "większe od 0, NQ = 0.25"
        numeric point_value "większe od 0, NQ = 20"
        boolean is_active
        timestamptz created_at
    }
    data_source {
        smallint id PK
        varchar name UK "yfinance, CSV"
        varchar kind "API lub FILE"
    }
    instrument_source_symbol {
        bigint instrument_id PK, FK
        smallint data_source_id PK, FK
        varchar external_symbol "np. NQ=F w yfinance"
    }
    timeframe {
        smallint id PK
        varchar code UK "1m, 5m, 15m, 1h, 1d"
        interval duration UK
    }
    data_import {
        bigint id PK
        bigint instrument_id FK "FK złożony do instrument_source_symbol"
        smallint data_source_id FK "FK złożony do instrument_source_symbol"
        smallint timeframe_id FK
        timestamptz range_from
        timestamptz range_to
        varchar status "pending, running, success, failed"
        int rows_inserted
        text error_message
        timestamptz started_at
        timestamptz finished_at
    }
    price_bar {
        bigint instrument_id PK, FK
        smallint timeframe_id PK, FK
        timestamptz ts PK "partycjonowanie RANGE(ts)"
        numeric open
        numeric high
        numeric low
        numeric close
        numeric volume
        bigint data_import_id FK
    }

    classDef market fill:#dbeafe,stroke:#2563eb
    class asset_class,exchange,trading_hours,trading_session,instrument,data_source,instrument_source_symbol,timeframe,data_import,price_bar market
```

## 3. Schematy `app` i `chart` — profile, listy obserwowanych, wykresy

Tabele `instrument` i `timeframe` (niebieskie) należą do schematu `market` — pokazane tylko jako punkty odniesienia.

```mermaid
erDiagram
    timeframe |o--o{ user_profile : "domyślny dla"
    user_profile ||--o{ watchlist : "ma"
    watchlist ||--o{ watchlist_item : "zawiera"
    instrument ||--o{ watchlist_item : "jest na"
    user_profile ||--o{ chart_layout : "zapisał"
    instrument ||--o{ chart_layout : "pokazywany na"
    timeframe ||--o{ chart_layout : "w interwale"
    chart_layout ||--o{ chart_indicator : "zawiera"
    indicator ||--o{ chart_indicator : "użyty jako"
    indicator ||--o{ indicator_parameter : "definiuje"
    chart_indicator ||--o{ chart_indicator_param : "ustawia"
    indicator_parameter ||--o{ chart_indicator_param : "wartość dla"

    user_profile {
        bigint id PK
        varchar name UK
        varchar display_timezone "np. Europe/Warsaw"
        varchar theme "dark lub light"
        smallint default_timeframe_id FK "NULL dozwolony"
        numeric default_initial_capital "większe od 0"
        timestamptz created_at
    }
    watchlist {
        bigint id PK
        bigint user_profile_id FK "UK razem z name"
        varchar name
        timestamptz created_at
    }
    watchlist_item {
        bigint watchlist_id PK, FK
        bigint instrument_id PK, FK
        smallint position
        timestamptz added_at
    }
    indicator {
        smallint id PK
        varchar code UK "SMA, EMA, RSI, MACD, BBANDS, ATR, VWAP"
        varchar name
        varchar category "trend, momentum, volatility, volume"
        varchar display "overlay lub pane"
        text description
    }
    indicator_parameter {
        bigint id PK
        smallint indicator_id FK "UK razem z name"
        varchar name "np. period, std_dev"
        varchar data_type "int, float, bool, text"
        text default_value
        numeric min_value
        numeric max_value
    }
    chart_layout {
        bigint id PK
        bigint user_profile_id FK "UK razem z name"
        varchar name
        bigint instrument_id FK
        smallint timeframe_id FK
        varchar chart_type "candle, line, ohlc"
        timestamptz created_at
        timestamptz updated_at "ustawiane triggerem"
    }
    chart_indicator {
        bigint id PK
        bigint chart_layout_id FK
        smallint indicator_id FK
        char color "#RRGGBB"
        smallint line_width
        smallint sort_order
        boolean is_visible
    }
    chart_indicator_param {
        bigint chart_indicator_id PK, FK
        bigint indicator_parameter_id PK, FK
        smallint indicator_id FK "pilnuje romb przez FK złożone"
        text value "walidowane triggerem"
    }
    instrument
    timeframe

    classDef market fill:#dbeafe,stroke:#2563eb
    classDef app fill:#dcfce7,stroke:#16a34a
    classDef chart fill:#fef9c3,stroke:#ca8a04
    class instrument,timeframe market
    class user_profile,watchlist,watchlist_item app
    class indicator,indicator_parameter,chart_layout,chart_indicator,chart_indicator_param chart
```

## 4. Schematy `strategy` i `backtest` — strategie i symulacja

Tabele `user_profile`, `instrument` i `timeframe` pochodzą z innych schematów — pokazane tylko jako punkty odniesienia.

```mermaid
erDiagram
    strategy ||--|{ strategy_version : "ma wersje"
    strategy_version ||--o{ strategy_parameter : "deklaruje"
    strategy_version ||--o{ backtest_run : "testowana w"
    user_profile ||--o{ backtest_run : "uruchomił"
    instrument ||--o{ backtest_run : "na instrumencie"
    timeframe ||--o{ backtest_run : "w interwale"
    cost_model ||--o{ backtest_run : "koszty wg"
    backtest_run ||--o{ backtest_param_value : "z parametrami"
    strategy_parameter ||--o{ backtest_param_value : "wartość dla"
    backtest_run ||--o{ sim_order : "złożył"
    sim_order |o--o{ sim_order : "rodzic (bracket)"
    sim_order ||--o{ fill : "realizowane przez"
    trade ||--|{ fill : "składa się z"
    backtest_run ||--o{ trade : "zawarł"
    backtest_run ||--o{ equity_point : "krzywa kapitału"

    strategy {
        bigint id PK
        varchar name UK
        varchar module_path "np. strategies/sma_cross.py"
        varchar class_name "UK razem z module_path"
        text description
        timestamptz created_at
    }
    strategy_version {
        bigint id PK
        bigint strategy_id FK
        int version_no "UK razem ze strategy_id"
        char code_hash "SHA-256, UK razem ze strategy_id"
        text source_code "kopia kodu"
        timestamptz created_at
    }
    strategy_parameter {
        bigint id PK
        bigint strategy_version_id FK "UK razem z name"
        varchar name "np. fast, slow"
        varchar data_type "int, float, bool, text"
        text default_value
        numeric min_value
        numeric max_value
    }
    cost_model {
        bigint id PK
        varchar name UK
        numeric commission_per_unit "na stronę, od 0"
        numeric commission_pct "od 0"
        numeric slippage_ticks "od 0"
        timestamptz created_at
    }
    backtest_run {
        bigint id PK
        bigint user_profile_id FK
        bigint strategy_version_id FK
        bigint instrument_id FK
        smallint timeframe_id FK
        bigint cost_model_id FK
        timestamptz date_from "mniejsze od date_to"
        timestamptz date_to
        numeric initial_capital "większe od 0"
        varchar status "queued, running, completed, failed"
        text error_message
        timestamptz created_at
        timestamptz started_at "czas rzeczywisty"
        timestamptz finished_at "czas rzeczywisty"
    }
    backtest_param_value {
        bigint backtest_run_id PK, FK
        bigint strategy_parameter_id PK, FK
        bigint strategy_version_id FK "pilnuje romb przez FK złożone"
        text value "walidowane triggerem"
    }
    sim_order {
        bigint id PK
        bigint backtest_run_id FK
        bigint parent_order_id FK "NULL dozwolony, relacja rekurencyjna"
        varchar side "buy lub sell"
        varchar order_type "market, limit, stop, stop_limit"
        numeric quantity "większe od 0"
        numeric limit_price
        numeric stop_price
        varchar status "pending, partially_filled, filled, cancelled, rejected"
        timestamptz submitted_at "czas symulowany"
        varchar tag "np. entry_long"
    }
    fill {
        bigint id PK
        bigint sim_order_id FK
        bigint trade_id FK
        timestamptz filled_at "czas symulowany"
        numeric quantity "większe od 0"
        numeric price
        numeric commission "od 0"
        numeric slippage "od 0"
    }
    trade {
        bigint id PK
        bigint backtest_run_id FK
        varchar direction "long lub short"
    }
    equity_point {
        bigint backtest_run_id PK, FK
        timestamptz ts PK "czas symulowany"
        numeric equity
    }
    user_profile
    instrument
    timeframe

    classDef market fill:#dbeafe,stroke:#2563eb
    classDef app fill:#dcfce7,stroke:#16a34a
    classDef strategy fill:#f3e8ff,stroke:#9333ea
    classDef backtest fill:#fee2e2,stroke:#dc2626
    class instrument,timeframe market
    class user_profile app
    class strategy,strategy_version,strategy_parameter strategy
    class cost_model,backtest_run,backtest_param_value,sim_order,fill,trade,equity_point backtest
```
