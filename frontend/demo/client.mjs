// A small client for a running ResearchOS, used by the scripts in this folder.
import { execFileSync } from "node:child_process";

const API = `${process.env.DEMO_SOURCE ?? "http://127.0.0.1:3100"}/api/v1`;
const DATABASE = process.env.DEMO_DATABASE ?? "resai-demo-db-1";

let token;

export async function request(method, path, body) {
  const form = body instanceof FormData || body instanceof URLSearchParams;
  const response = await fetch(API + path, {
    method,
    headers: {
      ...(token && { Authorization: `Bearer ${token}` }),
      ...(body && !form && { "Content-Type": "application/json" }),
    },
    body: form ? body : body && JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`${method} ${path}: ${response.status} ${await response.text()}`);
  }
  return response;
}

export async function call(method, path, body) {
  const response = await request(method, path, body);
  return response.status === 204 ? null : response.json();
}

/** Signs in, after creating the account when it is not there yet. */
export async function signIn() {
  const email = "robin@example.com";
  const password = "sample-library-1";
  const login = () =>
    call("POST", "/auth/login", new URLSearchParams({ username: email, password }));
  const session = await login().catch(async () => {
    await call("POST", "/auth/register", { email, password, full_name: "Robin Example" });
    return login();
  });
  token = session.access_token;
}

/** Asks again until `result` returns something. */
export async function finished(path, result) {
  for (;;) {
    const found = result(await call("GET", path));
    if (found) return found;
    await new Promise((resolve) => setTimeout(resolve, 5000));
  }
}

/** Repeats `make` until the AI model took part; free models are often busy. */
export async function byModel(make) {
  for (;;) {
    const result = await make();
    if (result) return result;
    console.log("The AI model did not answer, trying again in 30 seconds");
    await new Promise((resolve) => setTimeout(resolve, 30_000));
  }
}

/** Runs SQL in the database container and returns the output. */
export const psql = (sql) =>
  execFileSync(
    "docker",
    ["exec", "-i", DATABASE, "psql", "-U", "postgres", "-d", "researchos", "-qtAX"],
    { input: sql, encoding: "utf8", maxBuffer: 1e8 },
  );
