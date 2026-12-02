// Any language works — this one just uses fetch. No SDK, no API key.
// Run with: node examples/external_agent.js

const BASE = "http://127.0.0.1:8000/api";
const JSON_HEADERS = { "Content-Type": "application/json" };

async function post(path, body) {
  const response = await fetch(BASE + path, {
    method: "POST", headers: JSON_HEADERS, body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

(async () => {
  const { run_id } = await post("/ingest/start", {
    agent_name: "JavaScriptAgent",
    task: "Search the web and summarise pricing",
    scenario: "js-example",
  });
  console.log("Run:", run_id);

  await post("/ingest/event", {
    run_id, step_id: 1, tool: "search_web",
    input: { query: "agent pricing 2026" },
    output: { results: 8 }, duration_ms: 210, checkpoint: true,
  });
  await post("/ingest/event", {
    run_id, step_id: 2, tool: "read_page",
    input: { url: "example.com/pricing" },
    output: { words: 1400 }, duration_ms: 460,
  });
  await post("/ingest/event", {
    run_id, step_id: 3, tool: "summarise",
    input: { words: 1400 },
    output: { summary: "Plans cluster at $29 per seat." },
    duration_ms: 300,
  });

  const result = await post("/ingest/finish", { run_id, status: "success" });
  console.log("Status:", result.status);
  console.log("Dashboard: http://localhost:8000");
})();
