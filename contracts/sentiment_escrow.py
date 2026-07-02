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


class Contract(gl.Contract):
    records: TreeMap[str, EscrowRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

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
