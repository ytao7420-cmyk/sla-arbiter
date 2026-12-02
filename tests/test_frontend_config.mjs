import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");

function read(path) {
  return readFileSync(join(root, path), "utf8");
}

test("frontend talks to Studionet 61999 and never embeds secrets", () => {
  const source = read("web/src/app.js") + read("web/src/index.html") + read("web/src/styles.css");
  assert.match(source, /61999/);
  assert.match(source, /studio\.genlayer\.com\/api/);
  assert.match(source, /prompt_comparative/);
  assert.doesNotMatch(source, /0x[a-fA-F0-9]{64}/);
  assert.doesNotMatch(source, /PRIVATE_KEY|BEGIN SECRET|mnemonic/i);
});

test("contract source settles only from comparative consensus", () => {
  const source = read("contracts/sla_arbiter.py");
  assert.match(source, /gl\.eq_principle\.prompt_comparative/);
  assert.match(source, /gl\.nondet\.web\.render/);
  assert.match(source, /gl\.nondet\.exec_prompt/);
  assert.doesNotMatch(source, /prompt_non_comparative/);
  assert.doesNotMatch(source, /status_matrix/);
});

test("gitignore keeps tooling and secrets out of git", () => {
  const ignore = read(".gitignore");
  for (const name of [".tools/", ".env", "keystore.json", "node_modules/", "secrets/"]) {
    assert.match(ignore, new RegExp(name.replace(".", "\\.")));
  }
});

test("deployment artifact schema is present after a public build input exists", () => {
  const template = read("artifacts/deployment.template.json");
  const parsed = JSON.parse(template);
  assert.equal(parsed.chainId, 61999);
  assert.equal(parsed.rpc, "https://studio.genlayer.com/api");
  assert.ok(parsed.explorer);
});
