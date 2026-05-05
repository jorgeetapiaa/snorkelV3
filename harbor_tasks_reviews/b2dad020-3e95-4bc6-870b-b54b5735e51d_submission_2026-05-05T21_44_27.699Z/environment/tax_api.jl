using Dates
using HTTP
using JSON
using Printf
using SHA

const BASE_RATES = Dict(
    "West" => BigFloat("8.25"),
    "East" => BigFloat("7.50"),
    "South" => BigFloat("6.75"),
    "North" => BigFloat("5.25"),
    "Central" => BigFloat("6.10"),
)

const MONTH_SURCHARGES = Dict(
    "01" => BigFloat("0.00"),
    "02" => BigFloat("0.50"),
    "03" => BigFloat("0.75"),
    "04" => BigFloat("0.25"),
)

function money(value)
    return floor(BigFloat(value) * 100 + BigFloat("0.5")) / 100
end

fmt2(value) = @sprintf("%.2f", Float64(money(value)))

function rate_for(region::String, month::String)
    base = get(BASE_RATES, region, BigFloat("4.75"))
    suffix = occursin(r"^\d{4}-\d{2}$", month) ? month[end-1:end] : "01"
    surcharge = get(MONTH_SURCHARGES, suffix, BigFloat("0.35"))
    return money(base + surcharge)
end

function parse_args(argv)
    parsed = Dict("host" => "127.0.0.1", "port" => "8088", "log" => "/tmp/tax_api_calls.jsonl")
    i = 1
    while i <= length(argv)
        key = argv[i]
        if startswith(key, "--") && i < length(argv)
            parsed[key[3:end]] = argv[i + 1]
            i += 2
        else
            i += 1
        end
    end
    return parsed
end

function split_target(target::AbstractString)
    parts = split(String(target), "?"; limit=2)
    path = parts[1]
    query = length(parts) == 2 ? parts[2] : ""
    return path, query
end

function decode_component(value::AbstractString)
    return HTTP.unescapeuri(replace(String(value), "+" => " "))
end

function parse_query(query::AbstractString)
    result = Dict{String,String}()
    isempty(query) && return result
    for pair in split(String(query), "&")
        isempty(pair) && continue
        parts = split(pair, "="; limit=2)
        key = decode_component(parts[1])
        value = length(parts) == 2 ? decode_component(parts[2]) : ""
        result[key] = value
    end
    return result
end

function json_response(status::Int, payload)
    body = JSON.json(payload)
    return HTTP.Response(status, ["Content-Type" => "application/json"], body)
end

function log_call(log_path::String, entry::Dict{String,Any})
    entry["ts"] = Dates.value(Dates.now()) / 1000
    open(log_path, "a") do io
        write(io, JSON.json(entry), "\n")
    end
end

function receipt_id(order_id, net_revenue, tax_amount)
    seed = "$(order_id)|$(fmt2(net_revenue))|$(fmt2(tax_amount))"
    digest = bytes2hex(sha1(Vector{UInt8}(codeunits(seed))))[1:12]
    return "rcpt_$digest"
end

function make_handler(log_path::String)
    return function (req::HTTP.Request)
        target = String(req.target)
        path, query = split_target(target)

        if req.method == "GET" && path == "/health"
            return json_response(200, Dict("ok" => true))
        end

        if req.method == "GET" && path == "/v1/tax-rate"
            params = parse_query(query)
            month = get(params, "month", "")
            region = get(params, "region", "")
            if !occursin(r"^\d{4}-\d{2}$", month) || isempty(region)
                return json_response(400, Dict("error" => "bad_request"))
            end
            response = Dict(
                "month" => month,
                "region" => region,
                "tax_rate_pct" => fmt2(rate_for(region, month)),
            )
            log_call(log_path, Dict{String,Any}(
                "method" => "GET",
                "path" => target,
                "query" => Dict("month" => month, "region" => region),
                "response" => response,
            ))
            return json_response(200, response)
        end

        if req.method == "POST" && path == "/v1/receipts"
            try
                payload = JSON.parse(String(req.body))
                order_id = string(payload["order_id"])
                net_revenue = money(payload["net_revenue"])
                tax_amount = money(payload["tax_amount"])
                response = Dict(
                    "order_id" => order_id,
                    "receipt_id" => receipt_id(order_id, net_revenue, tax_amount),
                    "accepted" => true,
                )
                log_call(log_path, Dict{String,Any}(
                    "method" => "POST",
                    "path" => path,
                    "request" => payload,
                    "response" => response,
                ))
                return json_response(201, response)
            catch
                return json_response(400, Dict("error" => "bad_json"))
            end
        end

        return json_response(404, Dict("error" => "not_found"))
    end
end

function main()
    args = parse_args(ARGS)
    host = args["host"]
    port = parse(Int, args["port"])
    log_path = args["log"]
    mkpath(dirname(log_path))
    write(log_path, "")
    HTTP.serve(make_handler(log_path), host, port; verbose=false)
end

main()
