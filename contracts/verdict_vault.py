# v0.1.0
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import json

from genlayer import *


class VerdictVault(gl.Contract):
    """Evidence-backed claim resolution.

    Anyone can submit a factual claim together with a public evidence URL.
    Validators fetch the page, judge whether the evidence supports the claim
    with an LLM under the comparative equivalence principle, and store the
    resulting verdict on-chain as JSON. Verdicts are append-only: once a
    claim is resolved it can never be edited or deleted, so the vault is a
    public, auditable record of what was claimed, what evidence was cited,
    and how the network judged it.
    """

    verdicts: TreeMap[str, str]
    total: u256

    def __init__(self) -> None:
        self.total = u256(0)

    @gl.public.write
    def resolve_claim(self, claim: str, evidence_url: str) -> str:
        claim = claim.strip()
        evidence_url = evidence_url.strip()
        if len(claim) < 10 or len(claim) > 500:
            raise Exception("Claim must be between 10 and 500 characters")
        if len(evidence_url) > 500 or not (
            evidence_url.startswith("https://") or evidence_url.startswith("http://")
        ):
            raise Exception("Evidence must be a public http(s) URL")
        if " " in evidence_url:
            raise Exception("Evidence URL must not contain spaces")

        def judge() -> dict:
            page = gl.nondet.web.get(evidence_url).body.decode("utf-8", "ignore")
            task = f"""You are an impartial fact-checker for an on-chain verdict.
Judge ONLY from the evidence page below. Do not use outside knowledge.

Claim:
{claim}

Evidence URL: {evidence_url}
Evidence page content (may be truncated):
{page[:12000]}

Answer with JSON only, in exactly this shape:
{{"verdict": "SUPPORTED" or "REFUTED" or "UNCLEAR",
  "confidence": integer 0-100,
  "reasoning": "one or two sentences citing what the page actually says"}}

Use SUPPORTED only if the page directly establishes the claim, REFUTED only
if the page directly contradicts it, and UNCLEAR if the page is irrelevant,
ambiguous, or does not settle the claim."""
            result = gl.nondet.exec_prompt(task, response_format="json")
            if isinstance(result, str):
                result = json.loads(result)
            return result

        judged = gl.eq_principle.prompt_comparative(
            judge,
            "The verdict field must be exactly the same. The confidence "
            "field may differ by at most 20 points. The reasoning wording "
            "may differ as long as it reaches the same conclusion.",
        )

        verdict = str(judged.get("verdict", "UNCLEAR")).upper().strip()
        if verdict not in ("SUPPORTED", "REFUTED", "UNCLEAR"):
            verdict = "UNCLEAR"
        try:
            confidence = int(judged.get("confidence", 0))
        except Exception:
            confidence = 0
        confidence = max(0, min(100, confidence))
        reasoning = str(judged.get("reasoning", ""))[:600]

        verdict_id = str(int(self.total) + 1)
        record = {
            "id": verdict_id,
            "claim": claim,
            "evidence_url": evidence_url,
            "verdict": verdict,
            "confidence": confidence,
            "reasoning": reasoning,
            "submitter": gl.message.sender_address.as_hex,
        }
        self.verdicts[verdict_id] = json.dumps(record)
        self.total = u256(int(self.total) + 1)
        return verdict_id

    @gl.public.view
    def get_total(self) -> int:
        return int(self.total)

    @gl.public.view
    def get_verdict(self, verdict_id: str) -> str:
        if verdict_id not in self.verdicts:
            return ""
        return self.verdicts[verdict_id]

    @gl.public.view
    def get_recent(self, count: int) -> str:
        """Return the newest verdicts as a JSON array string."""
        if count < 1:
            count = 1
        if count > 20:
            count = 20
        records = []
        current = int(self.total)
        while current >= 1 and len(records) < count:
            key = str(current)
            if key in self.verdicts:
                records.append(json.loads(self.verdicts[key]))
            current -= 1
        return json.dumps(records)
