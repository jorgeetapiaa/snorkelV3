#include "dpalloc/dpalloc.hpp"

#include <fstream>

namespace dpalloc {

Json read_json_file(const std::string& path) {
    std::ifstream in(path);
    Json value;
    in >> value;
    return value;
}

void write_json_file(const std::string& path, const Json& value) {
    std::ofstream out(path);
    out << value.dump(2) << "\n";
}

Corpus load_corpus(const std::string& data_dir) {
    Corpus corpus;
    corpus.budgets = read_json_file(data_dir + "/privacy_budget_registry.json");
    corpus.workloads = read_json_file(data_dir + "/query_workloads.json");
    corpus.sensitivity = read_json_file(data_dir + "/dataset_sensitivity.json");
    corpus.utility = read_json_file(data_dir + "/utility_requirements.json");
    corpus.regulatory = read_json_file(data_dir + "/regulatory_policy.json");
    corpus.composition = read_json_file(data_dir + "/composition_rules.json");
    corpus.policy = read_json_file(data_dir + "/allocation_policy.json");
    return corpus;
}

Json ingest_snapshot(const Corpus& corpus) {
    return Json{
        {"workloads", corpus.workloads.at("workloads").size()},
        {"composition_groups", corpus.composition.at("groups").size()},
        {"query_requirements", corpus.utility.at("requirements").size()},
    };
}

}  // namespace dpalloc
