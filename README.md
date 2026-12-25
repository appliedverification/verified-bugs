# Verified Bugs

Can a contract written from public documentation distinguish a historical security fix from its follow-up? Each study includes the evidence needed to challenge its answer.

## 01 · curl’s five-stage limit

[Read the experiment](chain/README.md) · [Inspect the contract](chain/proof.txt) · [See the results](chain/results.json) · [A valid proof that misses the bug](chain/weak/src/Lib.antt)

Run the commands in the study from this directory. A successful run reproduces the historical failures and checks the patched model. The C fixtures use dummy codecs and run offline. The checker verifies a model derived from selected C expressions. Its trust boundary includes the extractor and the surrounding handwritten logic.

## 02 · What sudo-rs's proof takes as given

[Read the study](sudo-rs/README.md) · [See the results](sudo-rs/linux/results.txt). A proved rule engine gave the wrong answer when a group lookup failed.

## How to read a result

- **Policy** records what we expect from a fresh request.
- **Observed** records how many writers the isolated C function added and how it returned.
- **Proof** records whether AnTT accepted the model theorem. A rejected proof alone says little. Look for an observable disagreement with the policy.
- **Coverage** counts fixture executions. Multiple fixtures may represent the same abstract trace.

For future comparisons, hold the contract, fixtures and source revisions fixed. Report human edits, assumptions, runtime and tool versions separately. A model proof and a proof over language semantics answer different questions.

Claude, Anthropic’s AI model, helped build these studies. AnTT, the proof checker, is part of [Rattle](https://github.com/anthropics/rattle), an unmaintained research preview from Anthropic.

Upstream curl files retain their [original license](chain/COPYING).

## Lab note · Rate limiter rounding

[Check a one-token bucket with Z3](refill/README.md). A synthetic exercise in choosing a useful contract, separate from the historical studies.
