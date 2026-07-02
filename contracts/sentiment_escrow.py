# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *

import json
import typing
from dataclasses import dataclass


@allow_storage
@dataclass
class EscrowRecord:
    submission_text: str
    target_emotion: str
    verdict: str  # MATCH | PARTIAL_MATCH | MISMATCH
    confidence: bigint
    literary_analysis: str


def _normalize_verdict(verdict: str) -> str:
    v = str(verdict or "").strip().upper()
    if "PARTIAL" in v or "PART" in v:
        return "PARTIAL_MATCH"
    if "MISMATCH" in v or "MIS" in v or "FAIL" in v or "NO" in v:
        return "MISMATCH"
    if "MATCH" in v:
        return "MATCH"
    return "MISMATCH"


def _normalize_confidence(conf_val: typing.Any) -> int:
    try:
        c = int(conf_val)
    except Exception:
        c = 0
    return max(0, min(100, c))


class Contract(gl.Contract):
    records: TreeMap[str, EscrowRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

    @gl.public.write
    def evaluate_submission(self, submission_text: str, target_emotion: str) -> None:
        if not submission_text or not submission_text.strip():
            raise gl.vm.UserError("submission_text must not be empty")
        if not target_emotion or not target_emotion.strip():
            raise gl.vm.UserError("target_emotion must not be empty")

        text_clean = submission_text.strip()
        emotion_clean = target_emotion.strip()

        def leader_fn() -> str:
            prompt = f"""You are a highly perceptive literary critic panel.
Evaluate whether the submission text successfully and authentically evokes the target emotion through its tone, pacing, and vocabulary.

TARGET EMOTION:
---
{emotion_clean}
---

CREATOR'S SUBMISSION TEXT:
---
{text_clean}
---

Rules for classification:
- Assign "MATCH" if the text strongly and authentically evokes the target emotion, demonstrating high-quality creative writing.
- Assign "PARTIAL_MATCH" if the text has elements of the target emotion but lacks intensity, is generic, or evokes conflicting feelings.
- Assign "MISMATCH" if the text completely fails to evoke the target emotion, or evokes an entirely opposite feeling (e.g. comedic text when target is fear).
- Assign a confidence score from 0 to 100 representing how confident you are in this qualitative assessment.
- Provide a brief literary analysis (maximum 200 characters) explaining your critique.

Respond ONLY with a valid JSON object matching the following structure:
{{
  "verdict": "MATCH" | "PARTIAL_MATCH" | "MISMATCH",
  "confidence": <integer 0-100>,
  "literary_analysis": "analysis message string"
}}"""
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            if not isinstance(res, dict):
                res = {}

            verdict = _normalize_verdict(res.get("verdict", "MISMATCH"))
            confidence = _normalize_confidence(res.get("confidence", 0))
            literary_analysis = str(res.get("literary_analysis", "")).strip()[:200]
            if not literary_analysis:
                literary_analysis = "No literary analysis provided."

            return json.dumps({
                "verdict": verdict,
                "confidence": confidence,
                "literary_analysis": literary_analysis
            }, sort_keys=True)

        def validator_fn(leader_res: typing.Any) -> bool:
            if not isinstance(leader_res, gl.vm.Return):
                return False
            try:
                leader_data = json.loads(leader_res.calldata)
            except Exception:
                return False

            leader_verdict = _normalize_verdict(leader_data.get("verdict"))
            leader_confidence = _normalize_confidence(leader_data.get("confidence"))

            try:
                mine_json = leader_fn()
                mine_data = json.loads(mine_json)
            except Exception:
                return False

            mine_verdict = _normalize_verdict(mine_data.get("verdict"))
            mine_confidence = _normalize_confidence(mine_data.get("confidence"))

            if leader_verdict != mine_verdict:
                return False

            if abs(leader_confidence - mine_confidence) > 15:
                return False

            return True

        raw_result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        payload = json.loads(raw_result)

        rid = str(self.next_id)
        self.records[rid] = EscrowRecord(
            submission_text=text_clean,
            target_emotion=emotion_clean,
            verdict=_normalize_verdict(payload.get("verdict")),
            confidence=bigint(_normalize_confidence(payload.get("confidence"))),
            literary_analysis=str(payload.get("literary_analysis")).strip()[:200]
        )
        self.next_id = self.next_id + bigint(1)

    @gl.public.view
    def get_record(self, record_id: str) -> str:
        if record_id not in self.records:
            raise gl.vm.UserError("Escrow record not found")
        
        record = self.records[record_id]
        return json.dumps({
            "id": record_id,
            "submission_text": record.submission_text,
            "target_emotion": record.target_emotion,
            "verdict": record.verdict,
            "confidence": int(record.confidence),
            "literary_analysis": record.literary_analysis
        })

    @gl.public.view
    def get_total_records(self) -> int:
        return int(self.next_id)
