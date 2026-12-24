# curl fixed a decompression bug twice. Could a proof have caught the first fix?

On June 27, 2022, curl shipped a security fix. Its [advisory for CVE-2022-32206](https://curl.se/docs/CVE-2022-32206.html) promised a maximum of five chained compression algorithms. On January 8, 2023, a researcher reported that the limit could still be exceeded. The [second advisory, CVE-2023-23916](https://curl.se/docs/CVE-2023-23916.html), credits Patrick Monnerat with reporting and patching the issue.

I went back to the release that made the original promise. Would a checker have rejected it with only information available in June 2022?

## Write the contract before looking at the counter

The first advisory gives us the number five. HTTP gives us the unit of account. [RFC 9110 §5.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-5.2) defines how repeated field lines combine, and [§8.4](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.4) defines Content-Encoding as a list. Both were published in June 2022. Splitting the same list across lines should leave its meaning unchanged.

Start with five available slots. Each requested decoding stage consumes one. Crossing a header boundary consumes nothing and replenishes nothing. When no slots remain, refuse another stage. This is the [policy function](proof.txt) checked for all three revisions.

The security requirement is the upper bound. I added a functional requirement that the limiter itself permit all five valid stages. That prevents an implementation that simply refuses all compressed responses from passing. For mixed encoding types I use one budget per request, as the patched C does. The same-field case alone suffices to establish the historical failure.

## Replay the release

| Source | Six stages across multiple headers | Five in one header | AnTT contract |
| --- | --- | --- | --- |
| [7.84.0, June 2022](first/checker.log) | Accepted all six | Refused the fifth | Failed |
| [Parent of the fix](before/checker.log) | Accepted all six | Refused the fifth | Failed |
| [Patched source](after/checker.log) | Refused the sixth | Accepted all five | Passed |

The first version initialized a local counter each time the stack builder ran. It also incremented before comparing with the limit. The [patch](https://github.com/curl/curl/commit/119fb187192a9ea13dc90d9d20c215fc82799ab9) moves the count into the request and compares before incrementing. The distinction between accepted stages and the value stored after a refusal matters. The code increments even when refusing. The proof terminates at that refusal.

## Where the C enters the proof

1. [extract.py](extract.py) copies the full HTTP implementation of Curl_build_unencoding_stack verbatim from each pinned content_encoding.c into a test translation unit. It includes the original limit and, where applicable, the request counter declaration from urldata.h.
2. Clang parses the function. The extractor reads the counter's storage, initializer, prefix or postfix increment, threshold and rejection branch from the syntax tree. It fills three holes in one shared AnTT template. Inspect the [first release](first/src/Lib.antt) and [fixed output](after/src/Lib.antt), especially restart and compared.
3. Separately, Clang compiles those original C function bodies with [stand-ins](harness.h) for surrounding curl facilities. The [driver](test.c) counts real linked writer nodes and records the function's return status. No network requests or decompression occur. For each revision, AnTT checks 97 generated equalities against those observations, including mixed ordering, empty lists, and split lists. All 291 comparisons passed, including on the two revisions that fail the policy.
4. The theorem exact uses structural induction. Given any remaining sequence and any accepted depth from zero through five, the increasing counter must give the same sequence of insertions and final status as the decreasing budget. The boundary case requires the induction hypothesis to survive the next invocation. The original reset destroys that relationship. The separate capFromStart and legal checks establish concrete disagreements from a fresh request, so this failure cannot be explained solely by a poor choice of invariant.

The patched run admitted all 113 declarations with zero holes. Each older version had four direct proof failures and one dependent theorem that could not be checked. The 97 fixture equalities per version are included in those totals.

## Why prove this if a test could catch it?

A hundred abstract stage-or-boundary events already have 2¹⁰⁰ possible strings. Many are equivalent or terminate early. A single regression test could expose this defect and a small finite-state model checker could verify the simplified policy. The useful part of induction is the guarantee for every finite sequence without choosing a test length. It does not imply that other verification methods would be infeasible.

## A proof that would not have caught it

[weak/src/Lib.antt](weak/src/Lib.antt) keeps the buggy 7.84.0 runner and proves a narrower claim: on any single header line, at most five stages are accepted (`singleLineAtMostFive`). Its trace type has no header boundary. AnTT admits every declaration with zero holes ([checker.log](weak/checker.log)). The same file also proves that three two-stage header lines accept six (`escape`). The weaker proof is true; it simply cannot see the bug because the contract left header boundaries out.

## Which change to the contract catches what

The full contract differs from the weak one in two ways: it covers header boundaries, and it requires the first five stages to succeed. [check_contracts.py](check_contracts.py) tests them separately.

| Contract | Code | AnTT |
| --- | --- | --- |
| [One line, at most five](weak/src/Lib.antt) | 7.84.0 | Admitted |
| [One line, exactly the slot policy](contracts/line-exact/src/Lib.antt) | 7.84.0 | Rejected, off-by-one only |
| [One line, exactly the slot policy](contracts/line-exact-hypothetical/src/Lib.antt) | Hypothetical: 7.84.0 with `++counter` changed to `counter++` | Admitted, still accepts 2 + 2 + 2 |
| [Whole request, at most five](contracts/request-cap/src/Lib.antt) | 7.84.0 | Rejected, header reset |
| [Whole request, at most five](contracts/request-cap-patched/src/Lib.antt) | Patched | Admitted |

curl never shipped the hypothetical version. The script makes that one edit in a temporary copy, extracts its counter, and compiles and runs it. It also checks that every model's counter matches the C it describes.

## Exactly what was verified

This is a **source-derived proof of the limiter plus compiled C regression tests**. The universally quantified theorem is about the extracted transition function. AnTT does not validate the C-to-AnTT translation. The handwritten template assumes that calls mark header boundaries, each relevant name reaches the guard once, successful allocation adds one writer, the same zero-initialized request persists and the first error ends processing. Empty elements and reader-level chunk handling contribute no writer events. Natural arithmetic agrees on live paths because the counter only needs to reach six. The proof excludes parser correctness, memory management, request lifetime, codec behavior and a bound on total decompressed bytes. The compiled fixtures check examples of the abstraction. They do not establish its equivalence for every C execution.

The defensible counterfactual is that **this contract and check would have rejected curl 7.84.0 before the second report**. Merely adopting a proof assistant would not have selected the invariant.

## Reproduce

Run `python3 chain/verify.py` from the parent workspace with Python 3, Clang and the AnTT release binary. Historical proof failures are expected. Then run `python3 chain/check_contracts.py` for the weak proof and the contract comparison. The main runner checks input hashes, regenerates the AnTT files and captures fresh checker logs. It fails on a missing expected rejection, fixture disagreement or patched proof failure.

For a standalone copy, place the chain directory next to an anthropics/rattle checkout. Build with Rustup Cargo.

```sh
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
(cd rattle/antt && cargo build --release -p antt -p antt-core)
python3 chain/verify.py
python3 chain/check_contracts.py
```

The vendored files are lib/content_encoding.c and lib/urldata.h from [curl-7_84_0](https://github.com/curl/curl/tree/curl-7_84_0/lib), [4858e7a](https://github.com/curl/curl/tree/4858e7af1c741df997d417d695467717bc9c5a5b/lib) and [119fb18](https://github.com/curl/curl/tree/119fb187192a9ea13dc90d9d20c215fc82799ab9/lib). See [hashes](SHA256SUMS) and [curl license](COPYING).
