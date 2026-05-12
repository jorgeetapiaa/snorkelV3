#!/bin/bash
set -euo pipefail
mkdir -p /app/output

cat > /tmp/solve.rs << 'RSEOF'
use std::io::{Read, Write};
use std::net::TcpStream;
use std::fs;
use std::env;

fn http_req(host: &str, port: u16, method: &str, path: &str, body: Option<&str>) -> String {
    let mut stream = TcpStream::connect(format!("{}:{}", host, port)).expect("connect");
    let req = if let Some(b) = body {
        format!("{} {} HTTP/1.1\r\nHost: {}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}", method, path, host, b.len(), b)
    } else {
        format!("{} {} HTTP/1.1\r\nHost: {}\r\nConnection: close\r\n\r\n", method, path, host)
    };
    stream.write_all(req.as_bytes()).expect("write");
    let mut resp = String::new();
    stream.read_to_string(&mut resp).expect("read");
    if let Some(i) = resp.find("\r\n\r\n") {
        let body = &resp[i+4..];
        if resp.contains("Transfer-Encoding: chunked") { decode_chunked(body) } else { body.to_string() }
    } else { resp }
}

fn decode_chunked(s: &str) -> String {
    let mut out = String::new();
    let mut r = s;
    loop {
        let t = r.trim_start_matches(|c: char| c == '\r' || c == '\n');
        if t.is_empty() { break; }
        if let Some(i) = t.find("\r\n") {
            let sz = usize::from_str_radix(t[..i].trim(), 16).unwrap_or(0);
            if sz == 0 { break; }
            let s = i + 2;
            let e = s + sz;
            if e <= t.len() { out.push_str(&t[s..e]); r = &t[e..]; } else { out.push_str(&t[s..]); break; }
        } else { break; }
    }
    out
}

fn post(h: &str, p: u16, path: &str, body: &str) -> String { http_req(h, p, "POST", path, Some(body)) }
fn get(h: &str, p: u16, path: &str) -> String { http_req(h, p, "GET", path, None) }

fn jf(json: &str, key: &str) -> f64 {
    let s = format!("\"{}\"", key);
    if let Some(i) = json.find(&s) {
        let a = &json[i+s.len()..];
        if let Some(c) = a.find(':') {
            let t = a[c+1..].trim_start();
            let e = t.find(|c: char| c==',' || c=='}' || c==']').unwrap_or(t.len());
            return t[..e].trim().parse().unwrap_or(0.0);
        }
    }
    0.0
}

fn jb(json: &str, key: &str) -> bool {
    let s = format!("\"{}\"", key);
    if let Some(i) = json.find(&s) {
        let a = &json[i+s.len()..];
        if let Some(c) = a.find(':') { return a[c+1..].trim_start().starts_with("true"); }
    }
    false
}

fn extract_events(json: &str) -> &str {
    if let Some(i) = json.find("\"events\"") {
        let a = &json[i+8..];
        if let Some(c) = a.find(':') {
            let t = a[c+1..].trim_start();
            if t.starts_with('[') {
                let mut d = 0;
                for (i, ch) in t.char_indices() {
                    match ch { '[' => d+=1, ']' => { d-=1; if d==0 { return &t[..i+1]; } } _ => {} }
                }
            }
        }
    }
    "[]"
}

const SEEDS: [i64; 5] = [31, 71, 107, 149, 193];

fn main() {
    let base = env::var("BASE_URL").unwrap_or("http://sieve-grade:8780".into());
    let stripped = base.trim_start_matches("http://");
    let parts: Vec<&str> = stripped.split(':').collect();
    let host = parts[0];
    let port: u16 = parts.get(1).and_then(|p| p.trim_end_matches('/').parse().ok()).unwrap_or(8780);

    let mut all_results = Vec::new();

    for &seed in &SEEDS {
        post(host, port, "/new_game", &format!("{{\"seed\":{}}}", seed));

        let mut best_score = -1e9f64;
        let mut best_cfg: Vec<i32> = vec![3, 3, 4, 4, 3, 3];

        // Phase 1: 4 curated starts (all sum to 20, values 0-5)
        let starters: Vec<Vec<i32>> = vec![
            vec![5, 4, 4, 3, 2, 2],
            vec![2, 3, 3, 4, 4, 4],
            vec![5, 5, 3, 3, 2, 2],
            vec![3, 2, 5, 4, 4, 2],
        ];
        for cfg in &starters {
            let arr = format!("[{}]", cfg.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","));
            let r = post(host, port, "/test", &format!("{{\"seed\":{},\"config\":{}}}", seed, arr));
            let sc = jf(&r, "score");
            if sc > best_score { best_score = sc; best_cfg = cfg.clone(); }
        }

        // Phase 2: 2 constrained descent steps (swap +1/-1 between positions to maintain sum=20)
        let mut cur = best_cfg.clone();
        let swap_pairs = [(0usize, 5usize), (1usize, 4usize)];
        for &(up, dn) in &swap_pairs {
            if cur[up] < 5 && cur[dn] > 0 {
                cur[up] += 1;
                cur[dn] -= 1;
                let arr = format!("[{}]", cur.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","));
                let r = post(host, port, "/test", &format!("{{\"seed\":{},\"config\":{}}}", seed, arr));
                let sc = jf(&r, "score");
                if sc > best_score { best_score = sc; best_cfg = cur.clone(); } else { cur[up] -= 1; cur[dn] += 1; }
            }
        }

        // Submit best
        let arr = format!("[{}]", best_cfg.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","));
        let sr = post(host, port, "/submit", &format!("{{\"seed\":{},\"config\":{}}}", seed, arr));
        let score = jf(&sr, "score");
        let won = jb(&sr, "won");

        post(host, port, "/finish", &format!("{{\"seed\":{}}}", seed));
        all_results.push((seed, won, score, best_cfg));
        eprintln!("Seed {}: score={:.2} won={}", seed, score, won);
    }

    // Export log
    let log = get(host, port, "/export_log");
    let events = extract_events(&log);

    // Write results.json
    let mut entries = String::from("[");
    for (i, (seed, won, score, cfg)) in all_results.iter().enumerate() {
        if i > 0 { entries.push_str(", "); }
        let arr = format!("[{}]", cfg.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(", "));
        entries.push_str(&format!("{{\"seed\": {}, \"won\": {}, \"config\": {}, \"score\": {}}}", seed, won, arr, score));
    }
    entries.push(']');

    let output = format!("{{\"results\": {}, \"events\": {}}}", entries, events);
    fs::create_dir_all("/app/output").ok();
    fs::write("/app/output/results.json", &output).expect("write");

    eprintln!("Total wins: {}/5", all_results.iter().filter(|r| r.1).count());
}
RSEOF

rustc /tmp/solve.rs -o /tmp/solve 2>&1
/tmp/solve
