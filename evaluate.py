"""Evaluate the same fixtures with and without the Ollama adapter."""
import json
import os
from pathlib import Path

import api
import relay

CASES = [
    ("Return policy", "RET-01"), ("How do refunds work?", "RET-01"),
    ("Refund timing", "PAY-02"), ("When will I get my refund?", "PAY-02"),
    ("Shipping and delivery", "SHP-03"), ("How long does delivery take?", "SHP-03"),
    ("My headphones arrived broken", "DMG-04"), ("Damaged item", "DMG-04"),
    ("Change shipping address", "ADR-05"), ("Can I edit my address?", "ADR-05"),
    ("Cancel a shipment", "CAN-06"), ("Cancellation policy", "CAN-06"),
    ("What is the weather?", None), ("How much is shipping?", None),
    ("What is the shipping cost?", None), ("What are your business hours?", None),
]


def evaluate():
    mode = os.getenv("RELAY_MODEL")
    rows = []
    calls = []
    def invoke(prompt):
        output = api.llm(prompt)
        calls.append(output)
        return output
    for text, expected in CASES:
        state = relay.chat(relay.new(), text, invoke if mode else None)
        turn = state["history"][-1]
        key = turn["source"]
        rows.append(dict(prompt=text, expected=expected, actual=key, trace=turn["trace"],
                         exact=key == expected, grounded=turn["answer"] == relay.POLICIES[key][1]
                         if key else "Abstain" in turn["trace"]))
    report = dict(model=mode or "extractive", cases=len(rows), completed_calls=len(calls),
                  correct=sum(r["exact"] for r in rows), grounded=sum(r["grounded"] for r in rows),
                  accepted_generations=sum("LLM · verified" in r["trace"] for r in rows),
                  fallback=sum("Evidence fallback" in r["trace"] for r in rows), examples=rows)
    print({k: v for k, v in report.items() if k != "examples"})
    Path("llm.json" if mode else "eval.json").write_text(json.dumps(report, indent=2))
    assert report["grounded"] == len(rows)
    assert report["correct"] >= 14
    if mode:
        assert len(calls) >= 10


if __name__ == "__main__":
    evaluate()
