#!/usr/bin/env bash
set -euo pipefail

mkdir -p /app/workspace/src

cat << 'EOF' > /app/workspace/src/sales_report.jl
using CSV
using Dates
using DBInterface
using HTTP
using JSON
using Printf
using SQLite

struct CleanOrder
    source_line::Int
    order_id::String
    order_date::String
    month::String
    region::String
    product::String
    quantity::Int
    unit_price::BigFloat
    discount_pct::BigFloat
    gross_revenue::BigFloat
    net_revenue::BigFloat
    tax_rate_pct::BigFloat
    tax_amount::BigFloat
    total_with_tax::BigFloat
    receipt_id::String
end

function parse_args(argv)
    parsed = Dict(
        "input" => "/app/workspace/data/sales.csv",
        "db" => "/app/workspace/data/sales.db",
        "api-base" => "http://127.0.0.1:8088",
        "out-dir" => "/app/workspace/reports",
    )
    i = 1
    while i <= length(argv)
        key = argv[i]
        if !startswith(key, "--") || i == length(argv)
            error("Expected --key value arguments")
        end
        parsed[key[3:end]] = argv[i + 1]
        i += 2
    end
    return parsed
end

function decimal_value(text)
    try
        return parse(BigFloat, strip(string(text)))
    catch
        return nothing
    end
end

function money(value)
    return floor(BigFloat(value) * 100 + BigFloat("0.5")) / 100
end

fmt2(value) = @sprintf("%.2f", Float64(money(value)))
num2(value) = parse(Float64, fmt2(value))

function rowdict(row)
    data = Dict{String,String}()
    for name in propertynames(row)
        value = getproperty(row, name)
        data[string(name)] = ismissing(value) ? "" : strip(string(value))
    end
    return data
end

function bad_reason(row, seen_order_ids)
    order_id = get(row, "order_id", "")
    order_date = get(row, "order_date", "")
    region = get(row, "region", "")
    product = get(row, "product", "")
    quantity_text = get(row, "quantity", "")
    unit_price_text = get(row, "unit_price", "")
    discount_text = get(row, "discount_pct", "")

    if isempty(order_id)
        return "missing_order_id"
    end
    try
        Date(order_date, dateformat"yyyy-mm-dd")
    catch
        return "bad_date"
    end
    if isempty(region)
        return "missing_region"
    end
    if isempty(product)
        return "missing_product"
    end
    quantity = tryparse(Int, quantity_text)
    if quantity === nothing || quantity <= 0 || isnothing(match(r"^[0-9]+$", quantity_text))
        return "bad_quantity"
    end
    unit_price = decimal_value(unit_price_text)
    if unit_price === nothing || unit_price <= 0
        return "bad_unit_price"
    end
    discount_pct = decimal_value(discount_text)
    if discount_pct === nothing || discount_pct < 0 || discount_pct > 100
        return "bad_discount"
    end
    if order_id in seen_order_ids
        return "duplicate_order_id"
    end
    return nothing
end

function api_get_rate(api_base, month, region, cache)
    key = (month, region)
    if !haskey(cache, key)
        url = string(api_base, "/v1/tax-rate?month=", HTTP.escapeuri(month), "&region=", HTTP.escapeuri(region))
        response = HTTP.get(url; readtimeout=10)
        response.status == 200 || error("tax rate API failed: $(response.status)")
        payload = JSON.parse(String(response.body))
        cache[key] = parse(BigFloat, string(payload["tax_rate_pct"]))
    end
    return cache[key]
end

function api_post_receipt(api_base, request_payload)
    body = JSON.json(request_payload)
    response = HTTP.post(
        string(api_base, "/v1/receipts"),
        ["Content-Type" => "application/json"],
        body;
        readtimeout=10,
    )
    response.status in (200, 201) || error("receipt API failed: $(response.status)")
    return JSON.parse(String(response.body))
end

function order_payload(order::CleanOrder)
    return Dict(
        "source_line" => order.source_line,
        "order_id" => order.order_id,
        "order_date" => order.order_date,
        "month" => order.month,
        "region" => order.region,
        "product" => order.product,
        "quantity" => order.quantity,
        "unit_price" => num2(order.unit_price),
        "discount_pct" => num2(order.discount_pct),
        "gross_revenue" => num2(order.gross_revenue),
        "net_revenue" => num2(order.net_revenue),
        "tax_rate_pct" => num2(order.tax_rate_pct),
        "tax_amount" => num2(order.tax_amount),
        "total_with_tax" => num2(order.total_with_tax),
        "receipt_id" => order.receipt_id,
    )
end

function prepare_database(db_path)
    mkpath(dirname(db_path))
    isfile(db_path) && rm(db_path)
    db = SQLite.DB(db_path)
    DBInterface.execute(db, """
        CREATE TABLE clean_orders (
          source_line INTEGER,
          order_id TEXT PRIMARY KEY,
          order_date TEXT,
          month TEXT,
          region TEXT,
          product TEXT,
          quantity INTEGER,
          unit_price NUMERIC,
          discount_pct NUMERIC,
          gross_revenue NUMERIC,
          net_revenue NUMERIC,
          tax_rate_pct NUMERIC,
          tax_amount NUMERIC,
          total_with_tax NUMERIC,
          receipt_id TEXT
        )
    """)
    DBInterface.execute(db, """
        CREATE TABLE rejected_orders (
          line INTEGER,
          order_id TEXT,
          reason TEXT
        )
    """)
    DBInterface.execute(db, """
        CREATE TABLE api_receipts (
          order_id TEXT PRIMARY KEY,
          receipt_id TEXT,
          request_json TEXT,
          response_json TEXT
        )
    """)
    return db
end

function insert_clean_order(db, order::CleanOrder)
    DBInterface.execute(
        db,
        """
        INSERT INTO clean_orders (
          source_line, order_id, order_date, month, region, product, quantity, unit_price,
          discount_pct, gross_revenue, net_revenue, tax_rate_pct, tax_amount,
          total_with_tax, receipt_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order.source_line,
            order.order_id,
            order.order_date,
            order.month,
            order.region,
            order.product,
            order.quantity,
            fmt2(order.unit_price),
            fmt2(order.discount_pct),
            fmt2(order.gross_revenue),
            fmt2(order.net_revenue),
            fmt2(order.tax_rate_pct),
            fmt2(order.tax_amount),
            fmt2(order.total_with_tax),
            order.receipt_id,
        ),
    )
end

function insert_rejected(db, rejected)
    for row in rejected
        DBInterface.execute(
            db,
            "INSERT INTO rejected_orders (line, order_id, reason) VALUES (?, ?, ?)",
            (row["line"], row["order_id"], row["reason"]),
        )
    end
end

function insert_receipt(db, order_id, receipt_id, request_payload, response_payload)
    DBInterface.execute(
        db,
        "INSERT INTO api_receipts (order_id, receipt_id, request_json, response_json) VALUES (?, ?, ?, ?)",
        (order_id, receipt_id, JSON.json(request_payload), JSON.json(response_payload)),
    )
end

function load_sales(input_path, api_base, db)
    clean_orders = CleanOrder[]
    rejected = Dict{String,Any}[]
    seen_order_ids = Set{String}()
    rate_cache = Dict{Tuple{String,String},BigFloat}()

    for (index, row) in enumerate(CSV.File(input_path; types=String))
        line_number = index + 1
        data = rowdict(row)
        reason = bad_reason(data, seen_order_ids)
        order_id = get(data, "order_id", "")
        if reason !== nothing
            push!(rejected, Dict("line" => line_number, "order_id" => order_id, "reason" => reason))
            continue
        end

        quantity = parse(Int, data["quantity"])
        unit_price = decimal_value(data["unit_price"])
        discount_pct = decimal_value(data["discount_pct"])
        gross = money(unit_price * quantity)
        net = money(gross * (1 - discount_pct / 100))
        month = data["order_date"][1:7]
        tax_rate = api_get_rate(api_base, month, data["region"], rate_cache)
        tax_amount = money(net * tax_rate / 100)
        total_with_tax = money(net + tax_amount)

        receipt_request = Dict(
            "order_id" => order_id,
            "month" => month,
            "region" => data["region"],
            "net_revenue" => fmt2(net),
            "tax_amount" => fmt2(tax_amount),
        )
        receipt_response = api_post_receipt(api_base, receipt_request)
        receipt_id = string(receipt_response["receipt_id"])

        order = CleanOrder(
            line_number,
            order_id,
            data["order_date"],
            month,
            data["region"],
            data["product"],
            quantity,
            unit_price,
            discount_pct,
            gross,
            net,
            tax_rate,
            tax_amount,
            total_with_tax,
            receipt_id,
        )
        push!(clean_orders, order)
        push!(seen_order_ids, order_id)
        insert_clean_order(db, order)
        insert_receipt(db, order_id, receipt_id, receipt_request, receipt_response)
    end

    insert_rejected(db, rejected)
    return clean_orders, rejected
end

function write_clean_jsonl(out_dir, clean_orders)
    open(joinpath(out_dir, "clean_orders.jsonl"), "w") do io
        for order in clean_orders
            write(io, JSON.json(order_payload(order)), "\n")
        end
    end
end

function write_rejected_csv(out_dir, rejected)
    open(joinpath(out_dir, "rejected_rows.csv"), "w") do io
        println(io, "line,order_id,reason")
        for row in rejected
            println(io, "$(row["line"]),$(row["order_id"]),$(row["reason"])")
        end
    end
end

function build_regional(clean_orders)
    regional = Dict{Tuple{String,String},Dict{String,Any}}()
    for order in clean_orders
        key = (order.month, order.region)
        data = get!(regional, key) do
            Dict{String,Any}(
                "orders" => 0,
                "units" => 0,
                "gross_revenue" => BigFloat(0),
                "net_revenue" => BigFloat(0),
                "tax_amount" => BigFloat(0),
                "total_with_tax" => BigFloat(0),
                "discount_weight" => BigFloat(0),
                "tax_rate_pct" => order.tax_rate_pct,
            )
        end
        data["orders"] += 1
        data["units"] += order.quantity
        data["gross_revenue"] += order.gross_revenue
        data["net_revenue"] += order.net_revenue
        data["tax_amount"] += order.tax_amount
        data["total_with_tax"] += order.total_with_tax
        data["discount_weight"] += order.gross_revenue * order.discount_pct
    end
    return regional
end

function write_regional_csv(out_dir, regional)
    open(joinpath(out_dir, "regional_monthly.csv"), "w") do io
        println(io, "month,region,orders,units,gross_revenue,net_revenue,tax_amount,total_with_tax,avg_discount_pct")
        for key in sort(collect(keys(regional)))
            month, region = key
            data = regional[key]
            avg_discount = data["gross_revenue"] == 0 ? BigFloat(0) : data["discount_weight"] / data["gross_revenue"]
            println(io, join([
                month,
                region,
                string(data["orders"]),
                string(data["units"]),
                fmt2(data["gross_revenue"]),
                fmt2(data["net_revenue"]),
                fmt2(data["tax_amount"]),
                fmt2(data["total_with_tax"]),
                fmt2(avg_discount),
            ], ","))
        end
    end
end

function build_products(clean_orders)
    products = Dict{String,Dict{String,Any}}()
    for order in clean_orders
        data = get!(products, order.product) do
            Dict{String,Any}(
                "orders" => 0,
                "units" => 0,
                "gross_revenue" => BigFloat(0),
                "net_revenue" => BigFloat(0),
                "tax_amount" => BigFloat(0),
                "total_with_tax" => BigFloat(0),
            )
        end
        data["orders"] += 1
        data["units"] += order.quantity
        data["gross_revenue"] += order.gross_revenue
        data["net_revenue"] += order.net_revenue
        data["tax_amount"] += order.tax_amount
        data["total_with_tax"] += order.total_with_tax
    end
    names = sort(collect(keys(products)), by = name -> (-Float64(products[name]["total_with_tax"]), name))
    result = Dict{String,Any}[]
    for name in names
        data = products[name]
        avg_unit = data["units"] == 0 ? BigFloat(0) : data["net_revenue"] / data["units"]
        push!(result, Dict(
            "product" => name,
            "orders" => data["orders"],
            "units" => data["units"],
            "gross_revenue" => num2(data["gross_revenue"]),
            "net_revenue" => num2(data["net_revenue"]),
            "tax_amount" => num2(data["tax_amount"]),
            "total_with_tax" => num2(data["total_with_tax"]),
            "avg_net_revenue_per_unit" => num2(avg_unit),
        ))
    end
    return result
end

function write_json_file(path, payload)
    open(path, "w") do io
        JSON.print(io, payload, 2)
        write(io, "\n")
    end
end

function build_tax_audit(clean_orders, rejected, regional, products)
    total_net = sum((order.net_revenue for order in clean_orders), init = BigFloat(0))
    total_tax = sum((order.tax_amount for order in clean_orders), init = BigFloat(0))
    total_with_tax = sum((order.total_with_tax for order in clean_orders), init = BigFloat(0))
    tax_by_region = Dict{String,Any}[]
    for key in sort(collect(keys(regional)))
        month, region = key
        data = regional[key]
        push!(tax_by_region, Dict(
            "month" => month,
            "region" => region,
            "tax_rate_pct" => num2(data["tax_rate_pct"]),
            "net_revenue" => num2(data["net_revenue"]),
            "tax_amount" => num2(data["tax_amount"]),
        ))
    end
    return Dict(
        "overall" => Dict(
            "orders" => length(clean_orders),
            "rejected_rows" => length(rejected),
            "total_net_revenue" => num2(total_net),
            "total_tax" => num2(total_tax),
            "total_with_tax" => num2(total_with_tax),
        ),
        "tax_by_region" => tax_by_region,
        "top_product" => isempty(products) ? nothing : products[1]["product"],
    )
end

function main()
    args = parse_args(ARGS)
    input_path = args["input"]
    db_path = args["db"]
    api_base = rstrip(args["api-base"], '/')
    out_dir = args["out-dir"]
    mkpath(out_dir)

    db = prepare_database(db_path)
    clean_orders, rejected = load_sales(input_path, api_base, db)
    write_clean_jsonl(out_dir, clean_orders)
    write_rejected_csv(out_dir, rejected)

    regional = build_regional(clean_orders)
    write_regional_csv(out_dir, regional)

    products = build_products(clean_orders)
    write_json_file(joinpath(out_dir, "product_summary.json"), products)

    audit = build_tax_audit(clean_orders, rejected, regional, products)
    write_json_file(joinpath(out_dir, "tax_audit.json"), audit)

    processed = length(clean_orders) + length(rejected)
    open(joinpath(out_dir, "run.log"), "w") do io
        println(io, "processed=$(processed) valid=$(length(clean_orders)) rejected=$(length(rejected)) receipts=$(length(clean_orders))")
    end
end

main()
EOF
