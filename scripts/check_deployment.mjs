import { createHash } from "node:crypto";
import { readdir, readFile } from "node:fs/promises";
import { relative, sep } from "node:path";

const root = new URL("../app/", import.meta.url);
const args = process.argv.slice(2);
const hashMode = args.includes("--hash");
const base = (args.find((arg) => !arg.startsWith("--")) || "https://ni-dreambook.ncz1993107.workers.dev/").replace(/\/$/, "");
const skip = new Set(["_headers", "_redirects"]);
const concurrency = 8;
const retries = 3;

async function files(dir) {
  const entries = await readdir(dir, { withFileTypes: true });
  const out = [];
  for (const entry of entries) {
    const path = new URL(entry.name + (entry.isDirectory() ? "/" : ""), dir);
    if (entry.isDirectory()) out.push(...await files(path));
    else out.push(path);
  }
  return out;
}

function pathFor(file) {
  return relative(new URL("../app/", import.meta.url).pathname, file.pathname).split(sep).join("/");
}

function digest(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function localPathFor(route) {
  if (route === "") return "index.html";
  if (route === "api/status") return "api/status.json";
  if (route.endsWith("/")) return `${route}index.html`;
  return route;
}

async function probe(path) {
  const local = hashMode ? await readFile(new URL(localPathFor(path), root)) : null;
  const localDigest = local && digest(local);
  let last = "";
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const response = await fetch(`${base}/${path}`, {
        method: hashMode ? "GET" : "HEAD",
        redirect: "follow",
        signal: AbortSignal.timeout(30_000),
      });
      if (response.ok) {
        if (!hashMode) return { path, status: response.status };
        const remote = Buffer.from(await response.arrayBuffer());
        if (remote.length === local.length && digest(remote) === localDigest) return { path, status: response.status };
        last = `content mismatch (local ${local.length}, remote ${remote.length})`;
      } else {
        last = `HTTP ${response.status}`;
      }
      if (response.status < 500 && response.status !== 429) break;
    } catch (error) {
      last = error.message;
    }
    await new Promise((resolve) => setTimeout(resolve, attempt * 500));
  }
  return { path, status: "failed", error: last };
}

const all = (await files(root))
  .map(pathFor)
  .filter((path) => !skip.has(path) && !path.endsWith(".part") && !path.includes(".part."));
const routes = new Set(["", "api/status"]);
for (const path of all) if (path.endsWith("/index.html")) routes.add(path.slice(0, -"index.html".length));
const checks = [...new Set([...all, ...routes])];
let cursor = 0;
const results = [];
async function worker() {
  while (cursor < checks.length) results.push(await probe(checks[cursor++]));
}
await Promise.all(Array.from({ length: concurrency }, worker));
const failed = results.filter((result) => result.status === "failed");
console.log(JSON.stringify({ base, mode: hashMode ? "sha256" : "head", checked: checks.length, files: all.length, failed: failed.length, failures: failed }, null, 2));
if (failed.length) process.exitCode = 1;
