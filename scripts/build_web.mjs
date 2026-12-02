import { build } from "esbuild";
import { cpSync, mkdirSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dist = join(root, "web/dist");
mkdirSync(dist, { recursive: true });
mkdirSync(join(dist, "artifacts"), { recursive: true });

cpSync(join(root, "web/src/index.html"), join(dist, "index.html"));
cpSync(join(root, "web/src/styles.css"), join(dist, "styles.css"));

const deploymentSrc = existsSync(join(root, "artifacts/deployment.json"))
  ? join(root, "artifacts/deployment.json")
  : join(root, "artifacts/deployment.template.json");
cpSync(deploymentSrc, join(dist, "artifacts/deployment.json"));
if (existsSync(join(root, "artifacts/evidence.json"))) {
  cpSync(join(root, "artifacts/evidence.json"), join(dist, "artifacts/evidence.json"));
}

await build({
  entryPoints: [join(root, "web/src/app.js")],
  bundle: true,
  format: "esm",
  outfile: join(dist, "app.js"),
  platform: "browser",
  target: ["es2022"],
  minify: true,
  legalComments: "none",
});

const html = readFileSync(join(dist, "index.html"), "utf8").replace(
  "./app.js",
  "./app.js?v=" + Date.now().toString(36),
);
writeFileSync(join(dist, "index.html"), html);
console.log("built", dist);
