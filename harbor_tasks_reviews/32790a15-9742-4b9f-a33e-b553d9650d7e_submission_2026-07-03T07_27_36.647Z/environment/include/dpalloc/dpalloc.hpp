#pragma once

#include <nlohmann/json.hpp>
#include <string>

namespace dpalloc {

using Json = nlohmann::json;

struct Corpus {
    Json budgets;
    Json workloads;
    Json sensitivity;
    Json utility;
    Json regulatory;
    Json composition;
    Json policy;
};

Corpus load_corpus(const std::string& data_dir);
void write_json_file(const std::string& path, const Json& value);
Json read_json_file(const std::string& path);

Json ingest_snapshot(const Corpus& corpus);
Json allocate_report(const Corpus& corpus, const std::string& sim_clock, const std::string& generated_at);
Json finalize_report(Json report);

int run_cli(int argc, char** argv);

}  // namespace dpalloc
