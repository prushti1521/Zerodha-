// Power Query M transformations for FinSight AI PostgreSQL Warehouse
// Parameters: PgHost (e.g. "127.0.0.1:54329"), PgDatabase (e.g. "finsight")
// Credentials are supplied via Power BI Desktop Data Source Settings (never embedded in M).

// 1. dim_region
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_dim_region = Source{[Schema="analytics",Item="dim_region"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_dim_region,{{"region_code", type text}, {"region_name", type text}, {"country", type text}, {"timezone", type text}})
in
    Typed

// 2. dim_channel
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_dim_channel = Source{[Schema="analytics",Item="dim_channel"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_dim_channel,{{"channel_code", type text}, {"channel_name", type text}, {"channel_group", type text}, {"is_digital", type logical}})
in
    Typed

// 3. dim_customer
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_dim_customer = Source{[Schema="analytics",Item="dim_customer"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_dim_customer,{{"customer_id", Int64.Type}, {"region", type text}, {"segment", type text}, {"risk_tier", type text}})
in
    Typed

// 4. dim_account
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_dim_account = Source{[Schema="analytics",Item="dim_account"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_dim_account,{{"account_id", Int64.Type}, {"customer_id", Int64.Type}, {"account_type", type text}, {"status", type text}})
in
    Typed

// 5. dim_date
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_dim_date = Source{[Schema="analytics",Item="dim_date"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_dim_date,{{"day", type date}, {"year", Int64.Type}, {"quarter", Int64.Type}, {"month", Int64.Type}, {"month_name", type text}, {"day_of_week", Int64.Type}, {"is_weekend", type logical}})
in
    Typed

// 6. fact_transactions
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_fact_transactions = Source{[Schema="analytics",Item="fact_transactions"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_fact_transactions,{{"transaction_id", Int64.Type}, {"account_id", Int64.Type}, {"day", type date}, {"amount_cents", Int64.Type}, {"currency", type text}, {"channel", type text}, {"synthetic_fraud", type logical}, {"source_format", type text}})
in
    Typed

// 7. pipeline_runs
let
    Source = PostgreSQL.Database(PgHost, PgDatabase),
    analytics_pipeline_runs = Source{[Schema="analytics",Item="pipeline_runs"]}[Data],
    Typed = Table.TransformColumnTypes(analytics_pipeline_runs,{{"run_id", Int64.Type}, {"completed_at", type datetimezone}, {"accepted", Int64.Type}, {"rejected", Int64.Type}, {"source_format", type text}, {"status", type text}})
in
    Typed
