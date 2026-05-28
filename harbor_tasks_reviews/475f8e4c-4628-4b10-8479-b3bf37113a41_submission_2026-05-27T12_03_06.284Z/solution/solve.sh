#!/bin/bash
set -euo pipefail

mkdir -p /app/src /app/include /app/build

cat > /app/include/dpaudit.hpp <<'HPP'
#pragma once
#include <nlohmann/json.hpp>
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <map>
#include <optional>
#include <queue>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using nlohmann::json;
using nlohmann::ordered_json;

namespace fs = std::filesystem;

struct Component {
    std::string id;
    std::string topic_class;
    std::string kind;
    long long retry_budget = 0;
    std::vector<long long> enable_ticks;
    std::string app_id;
    std::vector<std::string> depends_components;
    std::vector<std::string> broadcasts_topics;
    bool failing = false;
};

struct Subscription {
    std::string id;
    std::string tier;
    std::string applies_to;
    std::vector<std::pair<long long, long long>> block_windows;
};

struct App {
    std::string id;
    std::string realm;
    std::vector<std::string> tags;
};

struct PolicyCfg {
    long long invoke_horizon = 0;
    long long retry_window = 0;
    std::vector<std::string> subscription_scope_order;
    long long retry_pin_threshold = 0;
};

struct ScheduleEntry {
    std::string component_id;
    long long tick;
    std::string origin;
};

struct OverrideEntry {
    std::string subscription_id;
    std::string component_id;
    std::string tier;
    long long tick;
};

struct Anomaly {
    std::string kind;
    std::string source;
    std::string target;
    std::string detail;
};

struct BroadcastRow {
    long long tick;
    std::string source_component;
    std::string target_component;
};

struct ClusterEntry {
    std::vector<std::string> cluster;
    std::string seed_component;
};
HPP

cat > /app/src/main.cpp <<'CPP'
#include "../include/dpaudit.hpp"
#include <iostream>

static json read_json(const fs::path& p) {
    std::ifstream f(p);
    if (!f) throw std::runtime_error("cannot open " + p.string());
    json j;
    f >> j;
    return j;
}

static std::vector<fs::path> sorted_files_with_suffix(const fs::path& dir, const std::string& suffix) {
    std::vector<fs::path> out;
    if (!fs::exists(dir)) return out;
    for (const auto& e : fs::directory_iterator(dir)) {
        if (!e.is_regular_file()) continue;
        auto name = e.path().filename().string();
        if (name.size() >= suffix.size() &&
            name.compare(name.size() - suffix.size(), suffix.size(), suffix) == 0) {
            out.push_back(e.path());
        }
    }
    std::sort(out.begin(), out.end());
    return out;
}

static Component parse_component(const json& j) {
    Component x;
    x.id = j.at("id").get<std::string>();
    x.topic_class = j.at("topic_class").get<std::string>();
    x.kind = j.at("kind").get<std::string>();
    x.retry_budget = j.at("retry_budget").get<long long>();
    for (const auto& v : j.at("enable_ticks")) x.enable_ticks.push_back(v.get<long long>());
    x.app_id = j.at("app_id").get<std::string>();
    for (const auto& v : j.at("depends_components")) x.depends_components.push_back(v.get<std::string>());
    for (const auto& v : j.at("broadcasts_topics")) x.broadcasts_topics.push_back(v.get<std::string>());
    x.failing = j.at("failing").get<bool>();
    return x;
}

static Subscription parse_subscription(const json& j) {
    Subscription b;
    b.id = j.at("id").get<std::string>();
    b.tier = j.at("tier").get<std::string>();
    b.applies_to = j.at("applies_to").get<std::string>();
    for (const auto& e : j.at("block_windows")) {
        b.block_windows.push_back({e.at(0).get<long long>(), e.at(1).get<long long>()});
    }
    return b;
}

static App parse_app(const json& j) {
    App c;
    c.id = j.at("id").get<std::string>();
    c.realm = j.at("realm").get<std::string>();
    for (const auto& v : j.at("tags")) c.tags.push_back(v.get<std::string>());
    return c;
}

static PolicyCfg parse_policy(const json& j) {
    PolicyCfg p;
    p.invoke_horizon = j.at("invoke_horizon").get<long long>();
    p.retry_window = j.at("retry_window").get<long long>();
    p.retry_pin_threshold = j.at("retry_pin_threshold").get<long long>();
    for (const auto& v : j.at("subscription_scope_order")) {
        p.subscription_scope_order.push_back(v.get<std::string>());
    }
    return p;
}

static ordered_json sort_object_recursive(const json& j) {
    if (j.is_object()) {
        std::vector<std::string> keys;
        for (auto it = j.begin(); it != j.end(); ++it) keys.push_back(it.key());
        std::sort(keys.begin(), keys.end());
        ordered_json out = ordered_json::object();
        for (const auto& k : keys) out[k] = sort_object_recursive(j[k]);
        return out;
    } else if (j.is_array()) {
        ordered_json out = ordered_json::array();
        for (const auto& e : j) out.push_back(sort_object_recursive(e));
        return out;
    }
    return ordered_json(j);
}

static void write_canonical_no_newline(const fs::path& p, const ordered_json& payload) {
    std::string text = payload.dump(2, ' ', true);
    std::ofstream f(p, std::ios::binary);
    f.write(text.data(), static_cast<std::streamsize>(text.size()));
}

struct SccCtx {
    int idx_counter = 0;
    std::unordered_map<std::string, int> index;
    std::unordered_map<std::string, int> lowlink;
    std::unordered_map<std::string, bool> on_stack;
    std::vector<std::string> stack;
    std::vector<std::vector<std::string>> sccs;
    const std::unordered_map<std::string, std::vector<std::string>>* adj = nullptr;
    void strongconnect(const std::string& v) {
        index[v] = idx_counter;
        lowlink[v] = idx_counter;
        idx_counter++;
        stack.push_back(v);
        on_stack[v] = true;
        auto it = adj->find(v);
        if (it != adj->end()) {
            for (const auto& w : it->second) {
                if (!index.count(w)) {
                    strongconnect(w);
                    lowlink[v] = std::min(lowlink[v], lowlink[w]);
                } else if (on_stack[w]) {
                    lowlink[v] = std::min(lowlink[v], index[w]);
                }
            }
        }
        if (lowlink[v] == index[v]) {
            std::vector<std::string> comp;
            while (true) {
                std::string w = stack.back();
                stack.pop_back();
                on_stack[w] = false;
                comp.push_back(w);
                if (w == v) break;
            }
            sccs.push_back(std::move(comp));
        }
    }
};

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: component_auditor <input_dir> <output_path>\n";
        return 1;
    }
    fs::path input_dir = argv[1];
    fs::path output_path = argv[2];

    PolicyCfg policy = parse_policy(read_json(input_dir / "policy.json"));

    std::vector<Component> components;
    for (const auto& p : sorted_files_with_suffix(input_dir / "components", ".component.json")) {
        components.push_back(parse_component(read_json(p)));
    }
    std::vector<Subscription> subscriptions;
    for (const auto& p : sorted_files_with_suffix(input_dir / "subscriptions", ".subscription.json")) {
        subscriptions.push_back(parse_subscription(read_json(p)));
    }
    std::vector<App> apps;
    for (const auto& p : sorted_files_with_suffix(input_dir / "apps", ".app.json")) {
        apps.push_back(parse_app(read_json(p)));
    }

    std::sort(components.begin(), components.end(),
              [](const Component& a, const Component& b) { return a.id < b.id; });
    std::sort(subscriptions.begin(), subscriptions.end(),
              [](const Subscription& a, const Subscription& b) { return a.id < b.id; });
    std::sort(apps.begin(), apps.end(),
              [](const App& a, const App& b) { return a.id < b.id; });

    std::unordered_map<std::string, const Component*> components_by_id;
    for (const auto& a : components) components_by_id[a.id] = &a;

    std::unordered_map<std::string, const App*> app_by_id;
    for (const auto& c : apps) app_by_id[c.id] = &c;

    std::unordered_map<std::string, std::vector<const Component*>> components_by_topic_class;
    for (const auto& a : components) components_by_topic_class[a.topic_class].push_back(&a);

    std::vector<Anomaly> anomalies;

    for (const auto& a : components) {
        if (!app_by_id.count(a.app_id)) {
            anomalies.push_back(Anomaly{
                "unknown_app", a.id, a.app_id, "app descriptor not found"
            });
        }
    }

    for (const auto& a : components) {
        for (const auto& d : a.depends_components) {
            if (!components_by_id.count(d)) {
                anomalies.push_back(Anomaly{
                    "missing_depends_component", a.id, d, "depends component not found"
                });
            }
        }
    }

    for (const auto& a : components) {
        for (const auto& t : a.broadcasts_topics) {
            if (!components_by_topic_class.count(t) || components_by_topic_class[t].empty()) {
                anomalies.push_back(Anomaly{
                    "missing_broadcast_topic", a.id, t, "no component claims this topic"
                });
            }
        }
    }

    std::unordered_map<std::string, std::vector<std::string>> dep_adj;
    for (const auto& a : components) {
        dep_adj[a.id] = {};
        for (const auto& d : a.depends_components) {
            if (components_by_id.count(d)) dep_adj[a.id].push_back(d);
        }
    }

    std::unordered_map<std::string, std::vector<std::string>> fwd_adj;
    for (const auto& a : components) {
        fwd_adj[a.id] = {};
        std::set<std::string> seen;
        for (const auto& t : a.broadcasts_topics) {
            auto it = components_by_topic_class.find(t);
            if (it == components_by_topic_class.end()) continue;
            std::vector<const Component*> ks = it->second;
            std::sort(ks.begin(), ks.end(),
                     [](const Component* a, const Component* b){ return a->id < b->id; });
            for (const auto* k : ks) {
                if (seen.insert(k->id).second) fwd_adj[a.id].push_back(k->id);
            }
        }
    }

    SccCtx ctx;
    ctx.adj = &dep_adj;
    for (const auto& a : components) {
        if (!ctx.index.count(a.id)) ctx.strongconnect(a.id);
    }
    std::vector<std::vector<std::string>> non_trivial;
    for (auto& comp : ctx.sccs) {
        bool nontriv = false;
        if (comp.size() >= 2) nontriv = true;
        else if (comp.size() == 1) {
            auto it = dep_adj.find(comp[0]);
            if (it != dep_adj.end()) {
                for (const auto& w : it->second) if (w == comp[0]) { nontriv = true; break; }
            }
        }
        if (nontriv) {
            std::sort(comp.begin(), comp.end());
            non_trivial.push_back(comp);
        }
    }
    std::sort(non_trivial.begin(), non_trivial.end(),
              [](const auto& a, const auto& b){ return a[0] < b[0]; });

    std::vector<OverrideEntry> overrides;
    std::map<std::string, std::vector<ScheduleEntry>> plan;
    for (const auto& a : components) plan[a.id] = {};

    for (const auto& a : components) {
        if (a.kind == "draft") continue;
        bool app_known = app_by_id.count(a.app_id) > 0;
        const App* CM = app_known ? app_by_id[a.app_id] : nullptr;

        std::vector<const Subscription*> app_subs, realm_subs, route_subs;
        if (CM) {
            for (const auto& r : subscriptions) {
                if (r.tier == "app" && r.applies_to == CM->id) app_subs.push_back(&r);
                else if (r.tier == "realm" && r.applies_to == CM->realm) realm_subs.push_back(&r);
            }
        }
        for (const auto& r : subscriptions) {
            if (r.tier == "route" && r.applies_to == a.topic_class) route_subs.push_back(&r);
        }

        for (long long m : a.enable_ticks) {
            std::optional<std::pair<std::string, std::string>> win;
            for (const auto& tier : policy.subscription_scope_order) {
                const std::vector<const Subscription*>* set = nullptr;
                if (tier == "app") set = &app_subs;
                else if (tier == "realm") set = &realm_subs;
                else if (tier == "route") set = &route_subs;
                if (!set) continue;
                std::vector<std::string> matches;
                for (const auto* r : *set) {
                    for (const auto& ex : r->block_windows) {
                        if (m >= ex.first && m < ex.second) { matches.push_back(r->id); break; }
                    }
                }
                if (!matches.empty()) {
                    std::sort(matches.begin(), matches.end());
                    win = std::make_pair(tier, matches.front());
                    break;
                }
            }
            if (win) {
                overrides.push_back(OverrideEntry{win->second, a.id, win->first, m});
            } else {
                plan[a.id].push_back(ScheduleEntry{a.id, m, "enabled"});
            }
        }
    }

    auto bfs_broadcast = [&](const std::string& start_component, long long start_tick) {
        std::queue<std::pair<std::string, long long>> q;
        std::set<std::pair<std::string, long long>> seen;
        q.push({start_component, start_tick});
        seen.insert({start_component, start_tick});
        std::vector<BroadcastRow> emitted;
        while (!q.empty()) {
            auto [cur, m] = q.front(); q.pop();
            const Component* A = components_by_id[cur];
            for (const auto& t : A->broadcasts_topics) {
                auto it = components_by_topic_class.find(t);
                if (it == components_by_topic_class.end()) continue;
                long long mp = m + 1;
                if (mp > policy.invoke_horizon - 1) mp = policy.invoke_horizon - 1;
                std::vector<const Component*> ks = it->second;
                std::sort(ks.begin(), ks.end(),
                         [](const Component* a, const Component* b){ return a->id < b->id; });
                for (const auto* K : ks) {
                    emitted.push_back(BroadcastRow{mp, cur, K->id});
                    if (seen.insert({K->id, mp}).second) {
                        q.push({K->id, mp});
                    }
                }
            }
        }
        return emitted;
    };

    std::vector<BroadcastRow> broadcasts;
    for (const auto& a : components) {
        if (a.kind == "draft") continue;
        std::vector<ScheduleEntry> enabled_emits = plan[a.id];
        for (const auto& r : enabled_emits) {
            auto sub = bfs_broadcast(a.id, r.tick);
            for (const auto& e : sub) broadcasts.push_back(e);
        }
    }

    std::set<std::pair<std::string, long long>> existing;
    for (const auto& [rid, runs] : plan) {
        for (const auto& r : runs) existing.insert({rid, r.tick});
    }
    for (const auto& e : broadcasts) {
        const Component* K = components_by_id[e.target_component];
        if (K->kind == "draft") continue;
        if (existing.insert({e.target_component, e.tick}).second) {
            plan[e.target_component].push_back(ScheduleEntry{e.target_component, e.tick, "delegated"});
        }
    }

    std::set<std::string> retry_seeds;
    for (const auto& a : components) {
        if (a.kind == "draft") continue;
        if (a.retry_budget < policy.retry_pin_threshold) continue;
        bool has_window_slot = false;
        for (long long m : a.enable_ticks) {
            if (m >= 0 && m < policy.retry_window) { has_window_slot = true; break; }
        }
        if (has_window_slot) retry_seeds.insert(a.id);
    }

    auto broadcast_reachable = [&](const std::string& start) {
        std::set<std::string> visited;
        visited.insert(start);
        std::queue<std::string> q;
        q.push(start);
        while (!q.empty()) {
            std::string cur = q.front(); q.pop();
            auto it = fwd_adj.find(cur);
            if (it == fwd_adj.end()) continue;
            for (const auto& w : it->second) {
                if (visited.insert(w).second) q.push(w);
            }
        }
        return visited;
    };

    std::vector<ClusterEntry> clusters;
    std::set<std::string> retry_pinned;
    for (const auto& s : retry_seeds) {
        auto reach = broadcast_reachable(s);
        std::vector<std::string> sorted_cluster(reach.begin(), reach.end());
        std::sort(sorted_cluster.begin(), sorted_cluster.end());
        clusters.push_back(ClusterEntry{sorted_cluster, s});
        for (const auto& member : reach) {
            const Component* mj = components_by_id[member];
            if (mj->kind == "draft") continue;
            if (mj->retry_budget >= policy.retry_pin_threshold) retry_pinned.insert(member);
        }
    }
    std::sort(clusters.begin(), clusters.end(),
             [](const ClusterEntry& a, const ClusterEntry& b){ return a.seed_component < b.seed_component; });

    for (const auto& aid : retry_pinned) {
        if (existing.insert({aid, 0}).second) {
            plan[aid].push_back(ScheduleEntry{aid, 0, "retry_pin"});
        }
    }

    std::unordered_map<std::string, std::set<std::string>> taint_reasons;
    for (const auto& a : components) taint_reasons[a.id] = {};
    std::vector<const Component*> failing_list;
    for (const auto& a : components) if (a.failing) failing_list.push_back(&a);

    std::unordered_map<std::string, std::vector<std::string>> dep_rev;
    for (const auto& [v, ws] : dep_adj) {
        for (const auto& w : ws) dep_rev[w].push_back(v);
    }

    for (const auto* Q : failing_list) {
        taint_reasons[Q->id].insert("self_failing");
        std::set<std::string> visited;
        std::queue<std::string> q;
        q.push(Q->id);
        visited.insert(Q->id);
        while (!q.empty()) {
            std::string cur = q.front(); q.pop();
            auto it = dep_rev.find(cur);
            if (it == dep_rev.end()) continue;
            for (const auto& pred : it->second) {
                if (visited.insert(pred).second) {
                    taint_reasons[pred].insert("requires_failing");
                    q.push(pred);
                }
            }
        }
        std::set<std::string> visited2;
        std::queue<std::string> q2;
        q2.push(Q->id);
        visited2.insert(Q->id);
        while (!q2.empty()) {
            std::string cur = q2.front(); q2.pop();
            auto it = fwd_adj.find(cur);
            if (it == fwd_adj.end()) continue;
            for (const auto& succ : it->second) {
                if (visited2.insert(succ).second) {
                    taint_reasons[succ].insert("downstream_of_failing");
                    q2.push(succ);
                }
            }
        }
    }

    ordered_json report = ordered_json::object();

    std::sort(anomalies.begin(), anomalies.end(),
              [](const Anomaly& a, const Anomaly& b){
                  if (a.kind != b.kind) return a.kind < b.kind;
                  if (a.source != b.source) return a.source < b.source;
                  return a.target < b.target;
              });
    ordered_json an_arr = ordered_json::array();
    for (const auto& v : anomalies) {
        ordered_json o;
        o["detail"] = v.detail;
        o["kind"] = v.kind;
        o["source"] = v.source;
        o["target"] = v.target;
        an_arr.push_back(o);
    }
    report["app_anomalies"] = an_arr;

    ordered_json cyc_arr = ordered_json::array();
    for (const auto& comp : non_trivial) cyc_arr.push_back(comp);
    report["component_cycles"] = cyc_arr;

    ordered_json inv = ordered_json::array();
    for (const auto& a : components) {
        ordered_json o;
        o["id"] = a.id;
        o["app_id"] = a.app_id;
        o["kind"] = a.kind;
        o["topic_class"] = a.topic_class;
        o["retry_budget"] = a.retry_budget;
        inv.push_back(o);
    }
    report["component_inventory"] = inv;

    ordered_json taint_arr = ordered_json::array();
    for (const auto& a : components) {
        ordered_json o;
        const auto& rs = taint_reasons[a.id];
        std::vector<std::string> v(rs.begin(), rs.end());
        std::sort(v.begin(), v.end());
        o["component_id"] = a.id;
        o["reasons"] = v;
        o["tainted"] = !v.empty();
        taint_arr.push_back(o);
    }
    report["failing_audit"] = taint_arr;

    std::vector<ScheduleEntry> all_runs;
    for (auto& [rid, runs] : plan) for (auto& r : runs) all_runs.push_back(r);
    std::sort(all_runs.begin(), all_runs.end(),
              [](const ScheduleEntry& a, const ScheduleEntry& b){
                  if (a.component_id != b.component_id) return a.component_id < b.component_id;
                  if (a.tick != b.tick) return a.tick < b.tick;
                  return a.origin < b.origin;
              });
    ordered_json sr_arr = ordered_json::array();
    for (const auto& r : all_runs) {
        ordered_json o;
        o["component_id"] = r.component_id;
        o["origin"] = r.origin;
        o["tick"] = r.tick;
        sr_arr.push_back(o);
    }
    report["invoke_schedule"] = sr_arr;

    ordered_json bp_arr = ordered_json::array();
    for (const auto& ch : clusters) {
        ordered_json o;
        o["cluster"] = ch.cluster;
        o["seed_component"] = ch.seed_component;
        bp_arr.push_back(o);
    }
    report["retry_pin_clusters"] = bp_arr;

    std::sort(overrides.begin(), overrides.end(),
              [](const OverrideEntry& a, const OverrideEntry& b){
                  if (a.component_id != b.component_id) return a.component_id < b.component_id;
                  return a.tick < b.tick;
              });
    ordered_json ov_arr = ordered_json::array();
    for (const auto& o : overrides) {
        ordered_json e;
        e["component_id"] = o.component_id;
        e["subscription_id"] = o.subscription_id;
        e["tick"] = o.tick;
        e["tier"] = o.tier;
        ov_arr.push_back(e);
    }
    report["subscription_overrides"] = ov_arr;

    std::sort(broadcasts.begin(), broadcasts.end(),
              [](const BroadcastRow& a, const BroadcastRow& b){
                  if (a.source_component != b.source_component) return a.source_component < b.source_component;
                  if (a.tick != b.tick) return a.tick < b.tick;
                  return a.target_component < b.target_component;
              });
    ordered_json pr_arr = ordered_json::array();
    for (const auto& t : broadcasts) {
        ordered_json o;
        o["source_component"] = t.source_component;
        o["target_component"] = t.target_component;
        o["tick"] = t.tick;
        pr_arr.push_back(o);
    }
    report["broadcast_trace"] = pr_arr;

    auto sorted_doc = sort_object_recursive(report);
    write_canonical_no_newline(output_path, sorted_doc);
    return 0;
}
CPP

g++ -std=c++17 -O2 -Wall -Wextra -I/usr/include \
    /app/src/main.cpp -o /app/build/component_auditor

/app/build/component_auditor /app/dpaudit /app/component_audit.json
