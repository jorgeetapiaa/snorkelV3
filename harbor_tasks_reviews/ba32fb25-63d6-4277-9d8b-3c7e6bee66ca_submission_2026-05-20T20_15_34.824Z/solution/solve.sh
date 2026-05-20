#!/usr/bin/env bash
# Reference oracle for cpp-resource-pool-checkout-replay-medium.
set -euo pipefail

INCLUDE_DIR="/app/include"
SRC_DIR="/app/src"
BUILD_DIR="/app/build"
DATA_DIR="/app/data"
OUT_DIR="/app/output"
BINARY="${BUILD_DIR}/poolsim"

mkdir -p "${INCLUDE_DIR}" "${SRC_DIR}" "${BUILD_DIR}" "${OUT_DIR}"

cat > "${INCLUDE_DIR}/types.hpp" <<'HPP_EOF'
#pragma once
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace pool {

using u32 = std::uint32_t;
using u64 = std::uint64_t;

struct Slot {
    int slot_id;
    std::string occupant_id;  // empty when idle
    u64 expires_at;
    bool occupied;
};

struct QueueEntry {
    std::string request_id;
    u64 ttl_ticks;
    u64 enqueued_seq;
};

struct Dispatch {
    u64 seq;
    std::string request_id;
    int slot_id;
    u64 expires_at;
};

struct Diag {
    u64 seq;
    std::string code;
    std::string severity;
    std::string request_id;
    std::string detail;
};

struct Policy {
    bool drop_on_queue_full;
    u64 max_queue_depth;
    bool track_dispatches;
};

}  // namespace pool
HPP_EOF

cat > "${SRC_DIR}/main.cpp" <<'CPP_EOF'
#include "../include/types.hpp"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <nlohmann/json.hpp>
#include <set>
#include <sstream>
#include <string>
#include <unordered_set>
#include <vector>

using json = nlohmann::json;

namespace {

[[noreturn]] void die(const std::string& m) {
    std::cerr << "poolsim: " << m << '\n';
    std::exit(1);
}

const std::set<std::string>& valid_event_types() {
    static const std::set<std::string> S{"checkout", "checkin", "tick", "pool_resize"};
    return S;
}

int sev_rank(const std::string& s) {
    if (s == "error") return 3;
    if (s == "warn") return 2;
    if (s == "note") return 1;
    return 0;
}

bool id_chars_ok(const std::string& s) {
    if (s.empty() || s.size() > 32) return false;
    for (char c : s) {
        bool ok = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                  (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-';
        if (!ok) return false;
    }
    return true;
}

void check_keys(const json& obj, const std::vector<std::string>& need, const std::string& ctx) {
    if (!obj.is_object()) die(ctx + ": not object");
    if (obj.size() != need.size()) die(ctx + ": wrong key count");
    for (const auto& k : need) if (!obj.contains(k)) die(ctx + ": missing " + k);
}

pool::u64 require_uint(const json& v, pool::u64 max_val, const std::string& ctx) {
    if (!v.is_number_integer()) die(ctx + ": not integer");
    long long n = v.get<long long>();
    if (n < 0) die(ctx + ": negative");
    if ((pool::u64)n > max_val) die(ctx + ": too large");
    return (pool::u64)n;
}

std::string require_string(const json& v, const std::string& ctx) {
    if (!v.is_string()) die(ctx + ": not string");
    return v.get<std::string>();
}

bool require_bool(const json& v, const std::string& ctx) {
    if (!v.is_boolean()) die(ctx + ": not bool");
    return v.get<bool>();
}

json load_json(const std::string& p) {
    std::ifstream f(p);
    if (!f) die("cannot open " + p);
    json j;
    try { f >> j; } catch (std::exception& e) { die(std::string("parse ") + p + ": " + e.what()); }
    return j;
}

void parse_pool(const json& jp, std::string& name, int& size) {
    check_keys(jp, {"initial_size", "name"}, "pool_root");
    name = require_string(jp["name"], "pool.name");
    if (!id_chars_ok(name)) die("invalid pool name: " + name);
    pool::u64 sz = require_uint(jp["initial_size"], 1024, "initial_size");
    if (sz < 1) die("initial_size < 1");
    size = (int)sz;
}

pool::Policy parse_policy(const json& jp) {
    check_keys(jp, {"drop_on_queue_full", "max_queue_depth", "track_dispatches"}, "policy");
    pool::Policy p;
    p.drop_on_queue_full = require_bool(jp["drop_on_queue_full"], "drop_on_queue_full");
    p.max_queue_depth = require_uint(jp["max_queue_depth"], 1024, "max_queue_depth");
    p.track_dispatches = require_bool(jp["track_dispatches"], "track_dispatches");
    return p;
}

struct Sim {
    std::string name;
    int size = 0;
    std::vector<pool::Slot> slots;
    std::vector<pool::QueueEntry> queue;
    pool::Policy policy{};
    pool::u64 now_ticks = 0;
    std::vector<pool::Dispatch> dispatches;
    std::vector<pool::Diag> diagnostics;
    pool::u64 reclaimed_total = 0;
    std::map<std::string, int> held;
    std::unordered_set<std::string> queued;

    void init_slots() {
        slots.clear();
        for (int i = 0; i < size; ++i)
            slots.push_back({i, "", 0, false});
    }

    void emit_diag(pool::u64 seq, const std::string& code, const std::string& severity,
                   const std::string& rid, const std::string& detail) {
        diagnostics.push_back({seq, code, severity, rid, detail});
    }

    int smallest_idle() const {
        for (size_t i = 0; i < slots.size(); ++i)
            if (!slots[i].occupied) return (int)i;
        return -1;
    }

    void assign(pool::u64 seq, const std::string& rid, pool::u64 ttl, int slot_idx) {
        auto& s = slots[slot_idx];
        s.occupied = true;
        s.occupant_id = rid;
        s.expires_at = now_ticks + ttl;
        dispatches.push_back({seq, rid, s.slot_id, s.expires_at});
        held[rid] = s.slot_id;
        emit_diag(seq, "N_DISPATCHED", "note", rid, std::to_string(s.slot_id));
    }

    void drain_queue(pool::u64 seq) {
        while (!queue.empty()) {
            int idx = smallest_idle();
            if (idx < 0) break;
            auto head = queue.front();
            queue.erase(queue.begin());
            queued.erase(head.request_id);
            assign(seq, head.request_id, head.ttl_ticks, idx);
        }
    }

    void on_checkout(pool::u64 seq, const json& ev) {
        check_keys(ev, {"request_id", "seq", "ttl_ticks", "type"}, "checkout");
        std::string rid = require_string(ev["request_id"], "request_id");
        if (!id_chars_ok(rid)) die("invalid request_id: " + rid);
        pool::u64 ttl = require_uint(ev["ttl_ticks"], 100000, "ttl_ticks");
        if (ttl < 1) die("ttl_ticks < 1");
        if (held.count(rid) || queued.count(rid))
            die("request_id reused while active: " + rid);
        int idx = smallest_idle();
        if (idx >= 0) {
            assign(seq, rid, ttl, idx);
            return;
        }
        if ((pool::u64)queue.size() < policy.max_queue_depth) {
            queue.push_back({rid, ttl, seq});
            queued.insert(rid);
            emit_diag(seq, "W_QUEUED", "warn", rid, "");
            return;
        }
        if (policy.drop_on_queue_full) {
            emit_diag(seq, "W_DROPPED_QUEUE_FULL", "warn", rid, "");
        } else {
            emit_diag(seq, "E_QUEUE_FULL", "error", rid, "");
        }
    }

    void on_checkin(pool::u64 seq, const json& ev) {
        check_keys(ev, {"request_id", "seq", "type"}, "checkin");
        std::string rid = require_string(ev["request_id"], "request_id");
        if (!id_chars_ok(rid)) die("invalid request_id in checkin: " + rid);
        auto it = held.find(rid);
        if (it != held.end()) {
            int slot_id = it->second;
            held.erase(it);
            auto& s = slots[slot_id];
            s.occupied = false;
            s.occupant_id.clear();
            s.expires_at = 0;
            drain_queue(seq);
            return;
        }
        if (queued.count(rid)) {
            for (auto qit = queue.begin(); qit != queue.end(); ++qit) {
                if (qit->request_id == rid) {
                    queue.erase(qit);
                    break;
                }
            }
            queued.erase(rid);
            emit_diag(seq, "W_QUEUED_CANCEL", "warn", rid, "");
            return;
        }
        emit_diag(seq, "W_UNKNOWN_REQ_CHECKIN", "warn", rid, "");
    }

    void on_tick(pool::u64 seq, const json& ev) {
        check_keys(ev, {"seq", "type"}, "tick");
        now_ticks++;
        for (auto& s : slots) {
            if (s.occupied && s.expires_at <= now_ticks) {
                std::string rid = s.occupant_id;
                emit_diag(seq, "W_TTL_RECLAIMED", "warn", rid, std::to_string(s.slot_id));
                reclaimed_total++;
                held.erase(rid);
                s.occupied = false;
                s.occupant_id.clear();
                s.expires_at = 0;
            }
        }
        drain_queue(seq);
    }

    void on_resize(pool::u64 seq, const json& ev) {
        check_keys(ev, {"new_size", "seq", "type"}, "pool_resize");
        pool::u64 ns = require_uint(ev["new_size"], 1024, "new_size");
        if (ns < 1) die("new_size < 1");
        int new_size = (int)ns;
        if (new_size == size) {
            emit_diag(seq, "W_RESIZE_NOOP", "warn", "", std::to_string(new_size));
            return;
        }
        if (new_size > size) {
            for (int i = size; i < new_size; ++i)
                slots.push_back({i, "", 0, false});
            size = new_size;
            drain_queue(seq);
            return;
        }
        while (size > new_size && !slots.back().occupied) {
            slots.pop_back();
            size--;
        }
        if (size != new_size) {
            emit_diag(seq, "W_RESIZE_PARTIAL", "warn", "", std::to_string(size));
        }
    }

    void step(const json& ev, pool::u64 expected_seq) {
        if (!ev.is_object() || !ev.contains("seq") || !ev.contains("type"))
            die("event missing seq/type");
        pool::u64 seq = require_uint(ev["seq"], 0xFFFFFFFFu, "seq");
        if (seq != expected_seq) die("non-dense seq");
        std::string t = require_string(ev["type"], "type");
        if (!valid_event_types().count(t)) die("bad type: " + t);
        if (t == "checkout") on_checkout(seq, ev);
        else if (t == "checkin") on_checkin(seq, ev);
        else if (t == "tick") on_tick(seq, ev);
        else on_resize(seq, ev);
    }
};

std::string canonical_dump(const json& j) {
    std::string s = j.dump(2, ' ', true);
    s.push_back('\n');
    return s;
}

void write_canonical(const std::string& path, const json& j) {
    std::ofstream f(path);
    if (!f) die("cannot open output: " + path);
    f << canonical_dump(j);
    if (!f) die("write error: " + path);
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: poolsim <input_dir> <output_dir>\n";
        return 2;
    }
    std::string in_dir = argv[1];
    std::string out_dir = argv[2];

    json pool_j = load_json(in_dir + "/pool.json");
    json ev_j = load_json(in_dir + "/events.json");
    json pol_j = load_json(in_dir + "/policy.json");

    Sim sim;
    parse_pool(pool_j, sim.name, sim.size);
    sim.init_slots();
    sim.policy = parse_policy(pol_j);

    check_keys(ev_j, {"events"}, "events_root");
    if (!ev_j["events"].is_array()) die("events: not array");
    pool::u64 expected = 0;
    for (const auto& ev : ev_j["events"]) {
        sim.step(ev, expected);
        expected++;
    }

    json state_out;
    {
        json slot_arr = json::array();
        for (const auto& s : sim.slots) {
            json row;
            row["slot_id"] = s.slot_id;
            if (s.occupied) {
                row["occupant_id"] = s.occupant_id;
                row["expires_at"] = s.expires_at;
            } else {
                row["occupant_id"] = nullptr;
                row["expires_at"] = nullptr;
            }
            slot_arr.push_back(row);
        }
        json q_arr = json::array();
        for (const auto& q : sim.queue) {
            json row;
            row["enqueued_seq"] = q.enqueued_seq;
            row["request_id"] = q.request_id;
            row["ttl_ticks"] = q.ttl_ticks;
            q_arr.push_back(row);
        }
        state_out["current_size"] = sim.size;
        state_out["name"] = sim.name;
        state_out["now_ticks_final"] = sim.now_ticks;
        state_out["queue"] = q_arr;
        state_out["slots"] = slot_arr;
    }

    json disp_out;
    {
        std::vector<pool::Dispatch> dv = sim.policy.track_dispatches
            ? sim.dispatches : std::vector<pool::Dispatch>{};
        std::sort(dv.begin(), dv.end(),
                  [](const pool::Dispatch& a, const pool::Dispatch& b) {
                      if (a.seq != b.seq) return a.seq < b.seq;
                      return a.slot_id < b.slot_id;
                  });
        json arr = json::array();
        for (const auto& d : dv) {
            json row;
            row["expires_at"] = d.expires_at;
            row["request_id"] = d.request_id;
            row["seq"] = d.seq;
            row["slot_id"] = d.slot_id;
            arr.push_back(row);
        }
        disp_out["dispatches"] = arr;
    }

    json diag_out;
    {
        std::sort(sim.diagnostics.begin(), sim.diagnostics.end(),
                  [](const pool::Diag& a, const pool::Diag& b) {
                      if (a.seq != b.seq) return a.seq < b.seq;
                      int ra = sev_rank(a.severity), rb = sev_rank(b.severity);
                      if (ra != rb) return ra > rb;
                      if (a.code != b.code) return a.code < b.code;
                      if (a.request_id != b.request_id) return a.request_id < b.request_id;
                      return a.detail < b.detail;
                  });
        json arr = json::array();
        for (const auto& d : sim.diagnostics) {
            json row;
            row["code"] = d.code;
            row["detail"] = d.detail;
            row["request_id"] = d.request_id;
            row["seq"] = d.seq;
            row["severity"] = d.severity;
            arr.push_back(row);
        }
        diag_out["diagnostics"] = arr;
    }

    json sum_out;
    {
        int idle = 0;
        for (const auto& s : sim.slots) if (!s.occupied) idle++;
        int occ = sim.size - idle;
        sum_out["current_size_final"] = sim.size;
        sum_out["dispatches_total"] = (pool::u64)sim.dispatches.size();
        sum_out["events_total"] = (pool::u64)ev_j["events"].size();
        if (ev_j["events"].empty()) {
            sum_out["max_seq"] = nullptr;
        } else {
            sum_out["max_seq"] = expected - 1;
        }
        sum_out["now_ticks_final"] = sim.now_ticks;
        sum_out["queue_length_final"] = (pool::u64)sim.queue.size();
        sum_out["reclaimed_total"] = sim.reclaimed_total;
        sum_out["slots_idle_final"] = idle;
        sum_out["slots_occupied_final"] = occ;
    }

    write_canonical(out_dir + "/pool_state.json", state_out);
    write_canonical(out_dir + "/dispatches.json", disp_out);
    write_canonical(out_dir + "/pool_diagnostics.json", diag_out);
    write_canonical(out_dir + "/summary.json", sum_out);
    return 0;
}
CPP_EOF

g++ -std=c++17 -O2 -Wall -Wextra -I"${INCLUDE_DIR}" "${SRC_DIR}/main.cpp" -o "${BINARY}"

"${BINARY}" "${DATA_DIR}" "${OUT_DIR}"
