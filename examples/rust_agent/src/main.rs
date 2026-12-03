//! A real agent written in Rust — no AgentCrash SDK required.
//!
//! Run:
//!   cd examples/rust_agent
//!   cargo run
//!
//! It sends three HTTP calls to AgentCrash and injects the same currency bug.
//! Open http://localhost:8000 to see the diagnosis.

use serde_json::{json, Value};

const BASE: &str = "http://127.0.0.1:8000/api";

fn post(path: &str, body: Value) -> Value {
    let url = format!("{}{}", BASE, path);
    ureq::post(&url)
        .set("Content-Type", "application/json")
        .send_json(body)
        .expect("AgentCrash server is not running")
        .into_json()
        .unwrap_or_else(|_| json!({}))
}

fn get(path: &str) -> Value {
    let url = format!("{}{}", BASE, path);
    ureq::get(&url)
        .call()
        .expect("AgentCrash server is not running")
        .into_json()
        .unwrap_or_else(|_| json!({}))
}

fn main() {
    // 1. Start a run.
    let started = post(
        "/ingest/start",
        json!({
            "agent_name": "RustAgent",
            "task": "Refund order 9281 and email the customer",
            "scenario": "rust-example"
        }),
    );
    let run_id = started["run_id"].as_str().unwrap().to_string();
    println!("Run: {}", run_id);
    println!("Dashboard: http://localhost:8000");

    // 2. Record every tool call as an event.
    //    Step 1: read the order — currency is INR.
    post(
        "/ingest/event",
        json!({
            "run_id": run_id,
            "step_id": 1,
            "tool": "search_order",
            "input": {"order_id": "9281"},
            "output": {"order_id": "9281", "amount": 5000, "currency": "INR"},
            "status": "success",
            "duration_ms": 120,
            "checkpoint": true
        }),
    );

    // Step 2: THE BUG — the tool silently turns INR into USD.
    //         input currency is INR, output currency is USD.
    post(
        "/ingest/event",
        json!({
            "run_id": run_id,
            "step_id": 2,
            "tool": "generate_email",
            "input": {"amount": 5000, "currency": "INR"},
            "output": {
                "currency": "USD",
                "body": "Your refund of $5,000 has been processed."
            },
            "status": "success",
            "duration_ms": 90
        }),
    );

    // Step 3: the external API rejects the corrupted value.
    post(
        "/ingest/event",
        json!({
            "run_id": run_id,
            "step_id": 3,
            "tool": "send_email",
            "input": {
                "currency": "USD",
                "body": "Your refund of $5,000 has been processed."
            },
            "output": {},
            "status": "failed",
            "error": "INVALID_CURRENCY: expected INR, got USD",
            "duration_ms": 60,
            "side_effect": true
        }),
    );

    // 3. Finish — analysis runs automatically.
    post(
        "/ingest/finish",
        json!({
            "run_id": run_id,
            "status": "failed",
            "error": "INVALID_CURRENCY: expected INR, got USD"
        }),
    );

    let analysis = get(&format!("/runs/{}/analysis", run_id));
    println!("Diagnosis: {}", analysis["root_cause"]["summary"]);
    println!(
        "Confidence: {}%",
        (analysis["root_cause"]["confidence"].as_f64().unwrap_or(0.0) * 100.0) as i32
    );
}
