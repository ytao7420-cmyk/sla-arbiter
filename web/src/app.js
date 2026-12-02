import { createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";

const $ = (id) => document.getElementById(id);

function explorerTx(explorer, hash) {
  if (!hash) return "";
  const base = (explorer || "https://explorer-studio.genlayer.com").replace(/\/$/, "");
  return `${base}/tx/${hash}`;
}

function explorerAddress(explorer, address) {
  const base = (explorer || "https://explorer-studio.genlayer.com").replace(/\/$/, "");
  return `${base}/address/${address}`;
}

function short(value) {
  const text = String(value || "");
  if (text.length <= 18) return text;
  return `${text.slice(0, 10)}…${text.slice(-8)}`;
}

function badge(label) {
  const cls = String(label || "OPEN").toUpperCase();
  return `<span class="badge ${cls}">${cls}</span>`;
}

async function loadArtifact() {
  const response = await fetch("./artifacts/deployment.json", { cache: "no-store" });
  if (!response.ok) throw new Error("deployment artifact is missing");
  return response.json();
}

function makeClient() {
  if (!studionet || studionet.id !== 61999) {
    throw new Error("genlayer-js studionet chain id is not 61999");
  }
  return createClient({ chain: studionet, endpoint: "https://studio.genlayer.com/api" });
}

async function readContract(client, address, functionName, args = []) {
  return client.readContract({
    address,
    functionName,
    args,
    stateStatus: "finalized",
  });
}

function renderCase(item, explorer) {
  const quote = item.status === "SETTLED"
    ? `<blockquote>${escapeHtml(item.source_quote || "No source quote stored.")}<cite>${escapeHtml(item.status_page_url)}</cite></blockquote>`
    : `<p class="meta">This case is open. A verdict appears only after consensus finalizes <code>adjudicate</code>.</p>`;
  const tx = item.adjudicateTx
    ? `<p class="tx">Consensus write:
        <a href="${explorerTx(explorer, item.adjudicateTx)}" rel="noopener">${short(item.adjudicateTx)}</a>
        · ${escapeHtml(item.adjudicateStatus || "see receipt")}
      </p>`
    : "";
  const openTx = item.openTx
    ? `<p class="tx">Opened in
        <a href="${explorerTx(explorer, item.openTx)}" rel="noopener">${short(item.openTx)}</a>
      </p>`
    : "";
  return `<article class="case">
    <div class="case-top">
      <h3>${escapeHtml(item.id)}</h3>
      ${badge(item.verdict || item.status)}
    </div>
    <p>${escapeHtml(item.sla_clause || "")}</p>
    <p class="meta">Status ${escapeHtml(item.status)}${item.verdict ? ` · verdict decided by validator consensus: ${escapeHtml(item.verdict)}` : ""}</p>
    ${quote}
    ${item.rationale ? `<p>${escapeHtml(item.rationale)}</p>` : ""}
    ${openTx}
    ${tx}
  </article>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function main() {
  const artifact = await loadArtifact();
  const address = artifact.contractAddress;
  const explorer = artifact.explorer || "https://explorer-studio.genlayer.com";
  $("contract-address").innerHTML = address
    ? `<a href="${explorerAddress(explorer, address)}" rel="noopener">${address}</a>`
    : "Not deployed yet.";
  $("deploy-tx").innerHTML = artifact.deploymentTx
    ? `Deploy tx <a href="${explorerTx(explorer, artifact.deploymentTx)}" rel="noopener">${short(artifact.deploymentTx)}</a>`
    : "Waiting for a Studionet deployment.";
  $("explorer-link").href = explorer;

  if (!address) {
    $("owner-address").textContent = "Unavailable until deploy.";
    $("case-list").innerHTML = `<p class="meta">The live contract address will appear here after Studionet deployment.</p>`;
    return;
  }

  const client = makeClient();
  const [owner, count, ids] = await Promise.all([
    readContract(client, address, "get_owner"),
    readContract(client, address, "case_count"),
    readContract(client, address, "list_case_ids"),
  ]);
  $("owner-address").innerHTML = `<a href="${explorerAddress(explorer, owner)}" rel="noopener">${owner}</a>`;
  $("case-count").textContent = `${count} case${String(count) === "1" ? "" : "s"} stored on-chain`;

  const evidenceCases = new Map((artifact.cases || []).map((item) => [item.id, item]));
  const records = [];
  for (const id of ids || []) {
    const live = await readContract(client, address, "get_case", [id]);
    records.push({ ...evidenceCases.get(id), ...live, id: live.id || id });
  }
  if (!records.length) {
    $("case-list").innerHTML = `<p class="meta">No cases have been settled on this contract yet.</p>`;
    return;
  }
  $("case-list").innerHTML = records.map((item) => renderCase(item, explorer)).join("");
}

main().catch((error) => {
  console.error(error);
  const list = $("case-list");
  if (list) {
    list.innerHTML = `<p class="error">Live read failed: ${escapeHtml(error.message || error)}. Recorded deployment metadata is still shown when present.</p>`;
  }
});
