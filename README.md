# SLAArbiter

A GenLayer Intelligent Contract and public site that settles **official status-page and incident-report evidence** against a frozen SLA clause.

A caller freezes one official https status, incident, or service-event page plus an SLA clause. When `adjudicate` runs, GenLayer validators independently render that page and use Optimistic Democracy comparative consensus (`gl.eq_principle.prompt_comparative`) to agree on `BREACHED`, `COMPLIANT`, or `UNCLEAR`. The contract stores that agreed verdict. It does not consult a hostname table, and an LLM is not used only to explain a precomputed result.

This is an evidence reading of public pages. **It is not an SLA credit, not measured uptime, and not a compensation decision.**

## Live deployment (Studionet, chain 61999)

- Contract: [`0xA9687300B3A0243670AB30E073e18546e9E72fC5`](https://explorer-studio.genlayer.com/address/0xA9687300B3A0243670AB30E073e18546e9E72fC5)
- Deploy transaction: [`0x7a8663247d451fcd15646fa92ef8546c5a25804d68247c000f8d050dacc655c5`](https://explorer-studio.genlayer.com/tx/0x7a8663247d451fcd15646fa92ef8546c5a25804d68247c000f8d050dacc655c5) — `FINALIZED`, `MAJORITY_AGREE`, leader execution `SUCCESS`
- Deployer: `0xcd1DabF73cC80EDeE8BA664c34A5d636b6e407f9`
- Contract source SHA-256: `7696a314ca64cc2fdb65886c734b5c5815e6fe0869de6f51c555f6ca2a9b2c70`
- RPC: `https://studio.genlayer.com/api`
- Explorer: https://explorer-studio.genlayer.com
- Source: https://github.com/ytao7420-cmyk/sla-arbiter
- Public site: https://sla-arbiter.vercel.app

Verified on-chain read-back after the consensus writes finalized:

| Case | Source | Verdict | Consensus write | Status |
| --- | --- | --- | --- | --- |
| `sa-1` | [AWS official service-event summary 12721](https://aws.amazon.com/message/12721/) | `BREACHED` | [`0x5592aa50b7e130d99aa1a934850fe9cd2a8cbd7b472fd16ec52c514a9b9beec3`](https://explorer-studio.genlayer.com/tx/0x5592aa50b7e130d99aa1a934850fe9cd2a8cbd7b472fd16ec52c514a9b9beec3) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |
| `sa-2` | [GitHub official status API](https://www.githubstatus.com/api/v2/status.json) | `COMPLIANT` | [`0xa9d3e0c91aa6e69bfb025f196247d9f1bd2f58d60fd5104d6667cb5ea38bbfd2`](https://explorer-studio.genlayer.com/tx/0xa9d3e0c91aa6e69bfb025f196247d9f1bd2f58d60fd5104d6667cb5ea38bbfd2) | `FINALIZED` / `MAJORITY_AGREE` / leader `SUCCESS` |

`get_case` on both ids returns `SETTLED` plus the validator-agreed rationale and source quote. The same contract stored opposite verdicts for two official public sources, which is what comparative consensus produced — not a hostname or keyword table. Full receipts are in `artifacts/evidence.json`.

## Architecture

```
open_case        ->  freeze official https source + SLA clause (verdict empty)
adjudicate       ->  each validator: web.render + exec_prompt
                 ->  prompt_comparative requires an identical verdict label
                 ->  store SETTLED + the agreed verdict, quote, and rationale
get_case / views ->  public read-back of that consensus state
```

Details: [docs/architecture.md](docs/architecture.md).

## Reproduce tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
npm install
npm test
npm run build
```

The Python tests run the contract against a local stub. They prove input validation, the one-shot settlement path, and — critically — that an official multi-hour outage URL still stores `COMPLIANT` when consensus returns that label. The frontend tests check that the site targets Studionet 61999 and that secrets are not embedded.

## Repository layout

- `contracts/sla_arbiter.py` — Intelligent Contract
- `tests/` — contract and frontend tests
- `web/src/` — public site source (live Studionet read-back)
- `artifacts/` — deployment and evidence records (no keys)
- `docs/` — architecture notes

## Disclaimer

SLAArbiter does not authenticate page authorship, does not move funds, and does not replace an official SLA credit process. Demo cases use public official status and incident pages.
