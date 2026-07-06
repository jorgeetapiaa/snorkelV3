#include "dpalloc/dpalloc.hpp"

#include <iostream>
#include <string>
#include <unordered_map>

namespace dpalloc {

int run_cli(int argc, char** argv) {
    if (argc < 2) {
        return 1;
    }
    const std::string command = argv[1];
    std::unordered_map<std::string, std::string> flags;
    for (int i = 2; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg.rfind("--", 0) == 0 && i + 1 < argc) {
            flags[arg.substr(2)] = argv[++i];
        }
    }
    auto has = [&](const std::string& key) { return flags.find(key) != flags.end(); };

    if (command == "ingest-corpus") {
        if (!has("data") || !has("store")) {
            return 1;
        }
        const Corpus corpus = load_corpus(flags.at("data"));
        write_json_file(flags.at("store") + "/allocation_state.json", ingest_snapshot(corpus));
        return 0;
    }

    if (command == "optimize-budget" || command == "export-allocation-report") {
        if (!has("data") || !has("store") || !has("sim-clock") || !has("generated-at") || !has("out")) {
            return 1;
        }
        const Corpus corpus = load_corpus(flags.at("data"));
        Json report = allocate_report(corpus, flags.at("sim-clock"), flags.at("generated-at"));
        report = finalize_report(report);
        write_json_file(flags.at("out"), report);
        return 0;
    }

    return 1;
}

}  // namespace dpalloc

int main(int argc, char** argv) {
    return dpalloc::run_cli(argc, argv);
}
