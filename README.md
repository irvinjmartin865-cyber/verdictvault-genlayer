# VerdictVault

**Evidence-backed claim resolution on GenLayer.** Submit a factual claim and a public evidence URL; GenLayer validators fetch the page themselves, judge whether the evidence supports the claim, and store an append-only verdict on-chain.

- **Live app:** https://irvinjmartin865-cyber.github.io/verdictvault-genlayer/
- **Intelligent Contract:** [`contracts/verdict_vault.py`](contracts/verdict_vault.py)
- **Network:** GenLayer Studionet (`studio.genlayer.com`) — test environment, no real funds

## Why this needs GenLayer

A normal smart contract cannot fetch a web page or judge whether prose supports a claim. VerdictVault uses the two things Intelligent Contracts add:

1. **Web access** — `gl.nondet.web.get(evidence_url)` fetches the cited evidence inside the contract.
2. **LLM judgement under consensus** — `gl.nondet.exec_prompt(...)` returns a structured verdict, and `gl.eq_principle.prompt_comparative(...)` requires validators to agree on the verdict (confidence may differ by at most 20 points, reasoning wording may differ).

The result is a public, auditable record: claim, evidence URL, verdict, confidence, reasoning and submitter — stored as JSON and never editable after the fact.

## Contract interface

| Method | Type | Description |
| --- | --- | --- |
| `resolve_claim(claim, evidence_url)` | write | Validates input (claim 10–500 chars, public http(s) URL), fetches evidence, judges it, stores the verdict and returns its id. |
| `get_verdict(verdict_id)` | view | Returns one verdict record as a JSON string (empty string if unknown). |
| `get_recent(count)` | view | Returns the newest verdicts (1–20) as a JSON array string. |
| `get_total()` | view | Number of verdicts stored. |

Verdicts are `SUPPORTED`, `REFUTED` or `UNCLEAR`. The judging prompt instructs validators to decide **only** from the evidence page: `SUPPORTED` requires the page to directly establish the claim, `REFUTED` requires direct contradiction, and anything irrelevant or ambiguous is `UNCLEAR`.

## Web app

[`index.html`](index.html) is a dependency-light single-page app (genlayer-js loaded from a CDN) that:

- creates a fresh Studionet account in the browser per session and funds it from the Studio faucet (`sim_fundAccount`) — no wallet extension and no real funds;
- submits `resolve_claim` transactions and waits for validator acceptance;
- reads and renders recent verdicts directly from the contract;
- can **deploy your own copy**: it fetches `contracts/verdict_vault.py` from this repository and deploys it with `deployContract`, so the exact contract is reproducible by anyone.

## Run it yourself

1. Open the [live app](https://irvinjmartin865-cyber.github.io/verdictvault-genlayer/), or serve this repo with any static file server.
2. Click **Fill an example**, then **Resolve claim on-chain**, and watch the verdict appear under *Recent verdicts*.
3. Or paste `contracts/verdict_vault.py` into [GenLayer Studio](https://studio.genlayer.com/contracts) and deploy it there.

## Limitations

- Studionet is a test environment; verdicts demonstrate the mechanism and carry no real-world authority.
- One evidence URL per claim, judged from the first ~12,000 characters of the fetched page.
- Session accounts are ephemeral by design, so "submitter" identifies a session, not a person.

## License

MIT
