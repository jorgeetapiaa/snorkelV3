#include "dpalloc/dpalloc.hpp"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <map>
#include <set>
#include <sstream>
#include <unordered_map>
#include <vector>

namespace dpalloc {

namespace {

double round_eps(double value, int precision) {
    const double factor = std::pow(10.0, precision);
    return std::round(value * factor) / factor;
}

struct QueryRow {
    std::string query_id;
    std::string workload_id;
    std::string dataset_id;
    std::string composition_group_id;
    double utility_weight;
};

using AllocationMap = std::unordered_map<std::string, double>;

std::map<std::string, QueryRow> query_index(const Corpus& corpus) {
    std::map<std::string, QueryRow> rows;
    for (const auto& workload : corpus.workloads.at("workloads")) {
        for (const auto& query : workload.at("queries")) {
            rows[query.at("query_id").get<std::string>()] = QueryRow{
                query.at("query_id").get<std::string>(),
                workload.at("workload_id").get<std::string>(),
                query.at("dataset_id").get<std::string>(),
                query.at("composition_group_id").get<std::string>(),
                query.at("utility_weight").get<double>(),
            };
        }
    }
    return rows;
}

Json requirement_for(const std::string& query_id, const Corpus& corpus) {
    for (const auto& row : corpus.utility.at("requirements")) {
        if (row.at("query_id").get<std::string>() == query_id) {
            return row;
        }
    }
    throw std::runtime_error("missing requirement");
}

double sensitivity_multiplier(const std::string& dataset_id, const Corpus& corpus) {
    for (const auto& row : corpus.sensitivity.at("datasets")) {
        if (row.at("dataset_id").get<std::string>() == dataset_id) {
            return row.at("sensitivity_multiplier").get<double>();
        }
    }
    return 1.0;
}

double query_cap(const std::string& query_id, const Corpus& corpus, bool* has_cap) {
    for (const auto& cap : corpus.regulatory.at("caps")) {
        if (cap.at("scope").get<std::string>() == "query" && cap.at("scope_id").get<std::string>() == query_id) {
            *has_cap = true;
            return cap.at("max_epsilon").get<double>();
        }
    }
    *has_cap = false;
    return 0.0;
}

double group_cap(const std::string& group_id, const Corpus& corpus, bool* has_cap) {
    for (const auto& cap : corpus.regulatory.at("caps")) {
        if (cap.at("scope").get<std::string>() == "group" && cap.at("scope_id").get<std::string>() == group_id) {
            *has_cap = true;
            return cap.at("max_epsilon").get<double>();
        }
    }
    *has_cap = false;
    return 0.0;
}

double effective_epsilon(double epsilon, const std::string& dataset_id, const Corpus& corpus, int precision) {
    return round_eps(epsilon * sensitivity_multiplier(dataset_id, corpus), precision);
}

std::vector<std::string> group_queries(const std::string& group_id, const Corpus& corpus) {
    std::vector<std::string> rows;
    for (const auto& [query_id, row] : query_index(corpus)) {
        if (row.composition_group_id == group_id) {
            rows.push_back(query_id);
        }
    }
    return rows;
}

Json group_meta(const std::string& group_id, const Corpus& corpus) {
    for (const auto& group : corpus.composition.at("groups")) {
        if (group.at("composition_group_id").get<std::string>() == group_id) {
            return group;
        }
    }
    throw std::runtime_error("missing group");
}

double composed_group_cost(const std::string& group_id, const AllocationMap& allocations, const Corpus& corpus,
                           int precision) {
    const Json group = group_meta(group_id, corpus);
    const std::string dataset_id = group.at("dataset_id").get<std::string>();
    const std::string mode = group.at("composition_mode").get<std::string>();
    std::vector<double> values;
    for (const auto& query_id : group_queries(group_id, corpus)) {
        const auto& row = query_index(corpus).at(query_id);
        values.push_back(effective_epsilon(allocations.at(query_id), row.dataset_id, corpus, precision));
    }
    if (values.empty()) {
        return 0.0;
    }
    if (mode == "sequential") {
        double sum = 0.0;
        for (double value : values) {
            sum += value;
        }
        return round_eps(sum, precision);
    }
    return round_eps(*std::max_element(values.begin(), values.end()), precision);
}

double total_composed_cost(const AllocationMap& allocations, const Corpus& corpus, int precision) {
    std::map<std::string, double> datasets;
    for (const auto& group : corpus.composition.at("groups")) {
        const std::string group_id = group.at("composition_group_id").get<std::string>();
        const std::string dataset_id = group.at("dataset_id").get<std::string>();
        const double cost = composed_group_cost(group_id, allocations, corpus, precision);
        datasets[dataset_id] = round_eps(datasets[dataset_id] + cost, precision);
    }
    double total = 0.0;
    for (const auto& [_, value] : datasets) {
        total += value;
    }
    return round_eps(total, precision);
}

double clamp_allocation(const std::string& query_id, double epsilon, const Corpus& corpus, int precision) {
    bool has_cap = false;
    const double cap = query_cap(query_id, corpus, &has_cap);
    if (has_cap) {
        epsilon = std::min(epsilon, cap);
    }
    return round_eps(std::max(0.0, epsilon), precision);
}

AllocationMap distribute_remainder(AllocationMap allocations, const Corpus& corpus, double allocatable) {
    const double step = corpus.policy.at("allocation_step").get<double>();
    const int precision = corpus.policy.at("epsilon_precision").get<int>();
    while (true) {
        std::vector<std::pair<double, std::string>> candidates;
        for (const auto& [query_id, row] : query_index(corpus)) {
            const Json req = requirement_for(query_id, corpus);
            const double target = req.at("target_epsilon").get<double>();
            bool has_cap = false;
            const double cap = query_cap(query_id, corpus, &has_cap);
            double limit = target;
            if (has_cap) {
                limit = std::min(limit, cap);
            }
            const double current = allocations.at(query_id);
            if (current + 1e-12 >= limit) {
                continue;
            }
            const double score = -(row.utility_weight / sensitivity_multiplier(row.dataset_id, corpus));
            candidates.emplace_back(score, query_id);
        }
        if (candidates.empty()) {
            break;
        }
        std::sort(candidates.begin(), candidates.end());
        bool progressed = false;
        for (const auto& [_, query_id] : candidates) {
            const Json req = requirement_for(query_id, corpus);
            const double target = req.at("target_epsilon").get<double>();
            bool has_cap = false;
            const double cap = query_cap(query_id, corpus, &has_cap);
            double limit = target;
            if (has_cap) {
                limit = std::min(limit, cap);
            }
            const double current = allocations.at(query_id);
            if (current + 1e-12 >= limit) {
                continue;
            }
            AllocationMap trial = allocations;
            trial[query_id] = round_eps(std::min(limit, current + step), precision);
            if (total_composed_cost(trial, corpus, precision) > allocatable + 1e-12) {
                continue;
            }
            allocations = trial;
            progressed = true;
        }
        if (!progressed) {
            break;
        }
    }
    return allocations;
}

AllocationMap optimize_allocations(const Corpus& corpus, const std::string& period_id) {
    const int precision = corpus.policy.at("epsilon_precision").get<int>();
    Json period;
    for (const auto& row : corpus.budgets.at("accounting_periods")) {
        if (row.at("period_id").get<std::string>() == period_id) {
            period = row;
            break;
        }
    }
    const double allocatable =
        round_eps(period.at("total_epsilon_budget").get<double>() - period.at("reserve_epsilon").get<double>(),
                  precision);

    AllocationMap allocations;
    for (const auto& [query_id, _] : query_index(corpus)) {
        const Json req = requirement_for(query_id, corpus);
        allocations[query_id] = clamp_allocation(query_id, req.at("min_epsilon").get<double>(), corpus, precision);
    }
    return distribute_remainder(allocations, corpus, allocatable);
}

double utility_contribution(double epsilon, const std::string& query_id, const Corpus& corpus, int precision) {
    const Json req = requirement_for(query_id, corpus);
    const double min_eps = req.at("min_epsilon").get<double>();
    const double target = req.at("target_epsilon").get<double>();
    const double weight = query_index(corpus).at(query_id).utility_weight;
    if (epsilon + 1e-12 < min_eps) {
        return 0.0;
    }
    const double ratio = std::min(1.0, epsilon / target);
    return round_eps(weight * ratio, precision);
}

double workload_utility(const std::string& workload_id, const AllocationMap& allocations, const Corpus& corpus) {
    const int precision = corpus.policy.at("utility_precision").get<int>();
    double total = 0.0;
    for (const auto& workload : corpus.workloads.at("workloads")) {
        if (workload.at("workload_id").get<std::string>() != workload_id) {
            continue;
        }
        for (const auto& query : workload.at("queries")) {
            const std::string query_id = query.at("query_id").get<std::string>();
            total += utility_contribution(allocations.at(query_id), query_id, corpus, precision);
        }
    }
    return round_eps(total, precision);
}

double workload_floor(const std::string& workload_id, const Corpus& corpus) {
    for (const auto& row : corpus.utility.at("workload_floors")) {
        if (row.at("workload_id").get<std::string>() == workload_id) {
            return row.at("min_total_utility").get<double>();
        }
    }
    return 0.0;
}

std::string format_token(double value) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(4) << value;
    return out.str();
}

}  // namespace

Json allocate_report(const Corpus& corpus, const std::string& sim_clock, const std::string& generated_at) {
    const std::string period_id = "2025Q2";
    const int precision = corpus.policy.at("epsilon_precision").get<int>();
    Json period;
    for (const auto& row : corpus.budgets.at("accounting_periods")) {
        if (row.at("period_id").get<std::string>() == period_id) {
            period = row;
            break;
        }
    }
    const double allocatable =
        round_eps(period.at("total_epsilon_budget").get<double>() - period.at("reserve_epsilon").get<double>(),
                  precision);
    const AllocationMap allocations = optimize_allocations(corpus, period_id);
    const double total_cost = total_composed_cost(allocations, corpus, precision);
    const double reserve_remaining =
        round_eps(period.at("total_epsilon_budget").get<double>() - total_cost, precision);

    Json query_rows = Json::array();
    for (const auto& [query_id, row] : query_index(corpus)) {
        const Json req = requirement_for(query_id, corpus);
        const double eps = allocations.at(query_id);
        const double eff = effective_epsilon(eps, row.dataset_id, corpus, precision);
        const double util = utility_contribution(eps, query_id, corpus, corpus.policy.at("utility_precision").get<int>());
        const Json group = group_meta(row.composition_group_id, corpus);
        std::string status = "allocated";
        if (eps + 1e-12 < req.at("min_epsilon").get<double>()) {
            status = "under_min";
        }
        query_rows.push_back(Json{
            {"query_id", query_id},
            {"workload_id", row.workload_id},
            {"dataset_id", row.dataset_id},
            {"composition_group_id", row.composition_group_id},
            {"epsilon_allocated", eps},
            {"effective_epsilon", eff},
            {"utility_contribution", util},
            {"allocation_status", status},
            {"evidence",
             Json::array({
                 "dataset:" + row.dataset_id,
                 "effective:" + format_token(eff),
                 "epsilon:" + format_token(eps),
                 "group:" + row.composition_group_id,
                 "mode:" + group.at("composition_mode").get<std::string>(),
                 "status:" + status,
                 "utility:" + format_token(util),
             })},
        });
    }

    Json workload_rows = Json::array();
    for (const auto& workload : corpus.workloads.at("workloads")) {
        const std::string workload_id = workload.at("workload_id").get<std::string>();
        const double achieved = workload_utility(workload_id, allocations, corpus);
        const double floor = workload_floor(workload_id, corpus);
        std::string status = achieved + 1e-12 >= floor ? "satisfied" : "under_floor";
        workload_rows.push_back(Json{
            {"workload_id", workload_id},
            {"utility_achieved", achieved},
            {"min_total_utility", floor},
            {"allocation_status", status},
        });
    }
    std::sort(workload_rows.begin(), workload_rows.end(),
              [](const Json& left, const Json& right) {
                  return left.at("workload_id").get<std::string>() < right.at("workload_id").get<std::string>();
              });

    Json ledger_rows = Json::array();
    std::set<std::string> group_ids;
    for (const auto& group : corpus.composition.at("groups")) {
        group_ids.insert(group.at("composition_group_id").get<std::string>());
    }
    for (const auto& group_id : group_ids) {
        const Json group = group_meta(group_id, corpus);
        const double cost = composed_group_cost(group_id, allocations, corpus, precision);
        bool has_cap = false;
        const double cap = group_cap(group_id, corpus, &has_cap);
        const bool compliant = !has_cap || cost + 1e-12 <= cap;
        ledger_rows.push_back(Json{
            {"dataset_id", group.at("dataset_id").get<std::string>()},
            {"composition_group_id", group_id},
            {"composition_mode", group.at("composition_mode").get<std::string>()},
            {"composed_epsilon", cost},
            {"regulatory_compliant", compliant},
        });
    }

    Json regulatory_rows = Json::array();
    std::vector<Json> caps = corpus.regulatory.at("caps");
    std::sort(caps.begin(), caps.end(), [](const Json& left, const Json& right) {
        if (left.at("scope").get<std::string>() != right.at("scope").get<std::string>()) {
            return left.at("scope").get<std::string>() < right.at("scope").get<std::string>();
        }
        return left.at("scope_id").get<std::string>() < right.at("scope_id").get<std::string>();
    });
    for (const auto& cap : caps) {
        const std::string scope = cap.at("scope").get<std::string>();
        const std::string scope_id = cap.at("scope_id").get<std::string>();
        double value = 0.0;
        if (scope == "query") {
            if (allocations.find(scope_id) == allocations.end()) {
                continue;
            }
            value = allocations.at(scope_id);
        } else {
            value = composed_group_cost(scope_id, allocations, corpus, precision);
        }
        const double max_eps = cap.at("max_epsilon").get<double>();
        regulatory_rows.push_back(Json{
            {"scope", scope},
            {"scope_id", scope_id},
            {"observed_epsilon", round_eps(value, precision)},
            {"max_epsilon", max_eps},
            {"compliant", value + 1e-12 <= max_eps},
        });
    }

    const int query_total = static_cast<int>(query_rows.size());
    Json report{
        {"generated_at", generated_at},
        {"sim_clock", sim_clock},
        {"period_id", period_id},
        {"allocation_summary",
         Json{
             {"workloads_planned", workload_rows.size()},
             {"queries_allocated", query_total},
             {"allocatable_budget", allocatable},
             {"total_composed_cost", total_cost},
             {"reserve_remaining", reserve_remaining},
             {"groups_in_ledger", ledger_rows.size()},
         }},
        {"workload_allocations", workload_rows},
        {"query_allocations", query_rows},
        {"composition_ledger", ledger_rows},
        {"regulatory_checks", regulatory_rows},
        {"coverage",
         Json{
             {"coverage_total", query_total},
             {"coverage_evaluated", query_total},
         }},
        {"attestation", Json{{"witness_hash", ""}}},
    };
    return report;
}

}  // namespace dpalloc
