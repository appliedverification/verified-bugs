# Does checking a balance change it?

A synthetic one-token bucket starts empty. One token costs 100 ms of elapsed time. Checking updates the timestamp. No tokens are spent between checks.

Run `z3 refill/check.smt2` from the repository root. Expected answers in order:

1. **sat** confirms both concrete observations. Rounding down at every check leaves zero after 90 ms. Repeating the same transition from zero leaves zero forever. Waiting 180 ms without checking fills the bucket.
2. **unsat** rules out any two nonnegative integer intervals where splitting the wait changes the final balance under the corrected rule. Keep milliseconds of credit up to 100. Repeated application covers any finite partition.
3. **unsat** rules out out-of-range balances and failure to fill after enough time. The second condition excludes a rule that always returns zero.

This is an integer model. Production clocks, overflow, concurrent updates, spending and scheduling are outside the claim.
