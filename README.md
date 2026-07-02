# Emotional Sentiment Escrow

A decentralized Arts & Publishing primitive built on GenLayer (v0.2.16).

Traditional smart contracts can only release escrow funds based on quantitative, objective milestones (e.g. file size or word count). This primitive allows decentralized literary DAOs or art patrons to fund creators based on the qualitative *emotional impact* of their work. It takes a writer's `submission_text` and a `target_emotion` (e.g. "melancholy", "suspenseful", "triumphant"). It uses a decentralized LLM jury acting as a panel of literary critics to evaluate whether the prose successfully evokes the target emotion, outputting a consensus-backed verdict: `MATCH`, `PARTIAL_MATCH`, or `MISMATCH`.

---

## 🌟 Reusable Escrow Primitive (Beyond a "One-Off Demo")

This contract serves as a subjective quality-assurance and payout gate that can be integrated across multiple creative flows:
1.  **Literary DAOs & Publishing Escrows:** Fund creative writing grants or translation projects, releasing funds only when a submitted chapter meets emotional or stylistic criteria.
2.  **Poetry & Songwriting Bounties:** Automate open bounty competitions for lyrics or poetry designed to evoke specific artistic states.
3.  **Creative Feedback Ledger:** Log critiques and analysis on-chain, providing artists with public, decentralized critique histories.

---

## 🏗️ Storage & State Design

The contract maintains state using GenLayer's persistent storage:
*   **`EscrowRecord` (Struct):** An `@allow_storage @dataclass` holding the submission text, target emotion, verdict (`MATCH`, `PARTIAL_MATCH`, or `MISMATCH`), the validator confidence score (`bigint`), and the natural-language literary analysis.
*   **`records` (TreeMap):** A persistent lookup table mapped from `str(record_id)` to `EscrowRecord`.
*   **`next_id` (bigint):** An auto-incrementing ID tracking the total number of submissions evaluated.

---

## 🤝 Custom Validator Consensus Logic

Evaluating artistic sentiment is naturally subjective. To reach stable consensus that is robust against individual model quirks, the contract uses a **Custom Validator** via `gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`:

```mermaid
graph TD
    A[User calls evaluate_submission] --> B[Leader Node executes leader_fn]
    B --> C[Leader analyzes text and runs LLM critic]
    C --> D[Leader normalizes verdict, confidence, and analysis]
    D --> E[Leader returns normalized JSON string]
    E --> F[Validator Node receives Leader's result]
    F --> G[Validator Node runs validator_fn]
    G --> H[Validator runs its own leader_fn locally]
    H --> I{Do verdicts match & confidence scores differ by <= 15?}
    I -- Yes --> J[Validator votes APPROVED]
    I -- No --> K[Validator votes REJECTED]
    J --> L[Consensus reached: state updated with Leader's payload]
```

### Consensus Rules:
1.  **Normalization:** The LLM's winner verdict is normalized into either `"MATCH"`, `"PARTIAL_MATCH"`, or `"MISMATCH"`. The confidence score is coerced to a `0..100` integer.
2.  **Verdict Category Equality:** The validator checks if its independent run yields the **exact same verdict** (e.g., both agree that the text is a `MATCH`).
3.  **Confidence Score Banding:** The validator checks if its confidence score is within an **absolute difference of 15 points** of the leader's score (`abs(leader_confidence - mine_confidence) <= 15`).
4.  **Literary Analysis Exemption:** The validator **ignores** differences in the qualitative `literary_analysis` string, preventing consensus failure due to harmless synonym variations in the generated explanation text.

---

## 🧪 Edge Case Testing Guidelines

You can test the contract using GenLayer Studio or CLI using the following scenarios:

### 1. Strong Sentiment Match (MATCH Path)
*   **Submission Text:** "The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn."
*   **Target Emotion:** "suspenseful" (or "fear")
*   **Expected Result:** Verdict: `MATCH`, Confidence: `~90-100`, Literary Analysis confirming the successful build of tension.

### 2. Conflicting/Weak Evocation (PARTIAL_MATCH Path)
*   **Submission Text:** "The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn. But then my dog popped out and wagged his tail happily!"
*   **Target Emotion:** "suspenseful"
*   **Expected Result:** Verdict: `PARTIAL_MATCH`, Confidence: `~70-90`, Literary Analysis identifying that the build-up was disrupted or weakened by the resolution.

### 3. Clear Mismatch (MISMATCH Path)
*   **Submission Text:** "The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn."
*   **Target Emotion:** "joy" (or "triumphant")
*   **Expected Result:** Verdict: `MISMATCH`, Confidence: `~90-100`, Literary Analysis noting the absolute mismatch between the eerie text and the target emotion.

### 4. Edge Case: Empty Fields
*   **Inputs:** `submission_text = ""` or `target_emotion = ""`
*   **Expected Result:** The contract throws a `UserError` immediately.

---

## 🌐 Deployment & Test Evidence

*   **Contract Address:** `0x2a7834D87F0Ec37cE0442d8BDc86886cAb05F456`
*   **Network:** `studionet`

### Worked Example (Illustrative Example)

#### Example Call:
```python
contract.evaluate_submission(
    submission_text="The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn.",
    target_emotion="suspenseful"
)
```

#### Expected Output (JSON from `get_record` view):
```json
{
  "id": "0",
  "submission_text": "The shadows stretched long across the floorboards. A soft scrape sounded from inside the locked closet, then the handle began to slowly turn.",
  "target_emotion": "suspenseful",
  "verdict": "MATCH",
  "confidence": 95,
  "literary_analysis": "The text effectively builds tension and fear using short, clipped sentences and eerie vocabulary, successfully evoking suspense."
}
```
*Note: The literary_analysis field is illustrative of the natural language response, while the verdict and confidence band represent the verified consensus values.*
