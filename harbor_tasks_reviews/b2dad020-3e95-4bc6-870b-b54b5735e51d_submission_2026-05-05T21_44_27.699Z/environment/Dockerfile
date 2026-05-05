FROM julia:1.10-bookworm@sha256:393bde1d4db859139c097d6e74165665b630b96372ef34337d0fb1948f82e4d6

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

RUN apt-get update && apt-get install -y \
    ca-certificates \
    curl \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/api /app/reference
COPY tax_api.jl /app/api/tax_api.jl
COPY report_contract.md /app/reference/report_contract.md

RUN julia --color=no -e 'using Pkg; \
    Pkg.add([ \
      Pkg.PackageSpec(name="HTTP", version="1.10.15"), \
      Pkg.PackageSpec(name="JSON", version="0.21.4"), \
      Pkg.PackageSpec(name="JSON3", version="1.14.2"), \
      Pkg.PackageSpec(name="SQLite", version="1.6.1"), \
      Pkg.PackageSpec(name="CSV", version="0.10.15"), \
      Pkg.PackageSpec(name="DataFrames", version="1.7.0"), \
      Pkg.PackageSpec(name="DBInterface", version="2.6.1"), \
      Pkg.PackageSpec(name="ArgParse", version="1.2.0") \
    ]); \
    using HTTP, JSON, JSON3, SQLite, CSV, DataFrames, DBInterface, ArgParse'

RUN mkdir -p /app/workspace/data
COPY sales_sample.csv /app/workspace/data/sales.csv
