# sudo-rs: what its proof takes as given

Notes and scripts for [sudo-rs has a proof. What does it prove?](https://appliedverification.dev/sudo-rs) Run on 24 December 2026.

## The real programs

[linux/groups.sh](linux/groups.sh) asks whether a user named mallory, who is in the `contractors` group, can become root. Output: [linux/results.txt](linux/results.txt).

| Rule for | Members | sudo-rs 0.2.13 | Patched 0.2.13, 0.2.14, 0.2.16 | Original sudo 1.9.17p2 |
|---|---|---|---|---|
| Everyone except `contractors` | 52 | Refused | Refused | Refused |
| Everyone except `contractors` | 53 | **Allowed** | Refused | Refused |
| Same, with the group written as a number | 53 | Refused | Refused | Refused |
| Only `contractors` | 53 | **Refused** | Allowed | Allowed |
| `!%contractors, ALL` (entries swapped) | 6 | Allowed | Allowed | Allowed |

- Machine: Ubuntu 26.04.1, ARM. The threshold depends on the length of the members' names; ours are 10 letters.
- Packages: Ubuntu `0.2.13-0ubuntu1`, `0.2.13-0ubuntu1.3` and `0.2.14-1ubuntu4`, and Debian `0.2.16-1`. Distributions can add their own patches.
- To rerun, put those `.deb` files next to the script in a **throwaway** Linux machine and run it as root. It installs test copies of `sudo` in `/opt` and adds a user.

## The proof

[proof/sudoers.mlw](proof/sudoers.mlw) is unchanged from sudo-rs commit [`86f3874`](https://github.com/trifectatechfoundation/sudo-rs/blob/86f38748ccf4cb3097d5b95fc0c54b0f9948126f/proofs/sudoers.mlw). We used the versions its author lists: Why3 1.8.0, Alt-Ergo 2.6.0 and Z3 4.15.0.

| File | Goals proved | Log |
|---|---|---|
| The original | 119 of 121 | [proof-results.txt](proof/proof-results.txt) |
| Our copy with extra steps | 149 of 149 | [proof-steps-results.txt](proof/proof-steps-results.txt) |

The two left are a limit of our setup, not a sign of a mistake in the proof. Its author says harder goals need extra handling, and the project doesn't save the session that did it, so we added our own steps. [sudoers_steps.mlw](proof/sudoers_steps.mlw) adds steps in between and leaves the claims unchanged. Why3 had to prove every added step.

To rerun, build [check.ml](proof/check.ml) against Why3's library as `tools/bin/check`, list both provers in `tools/why3.conf`, then run `python3 proof/run.py` from this folder. Each file takes about 12 minutes.

## A proof of the group check

[proof/membership.mlw](proof/membership.mlw) is our own small model of the check that went wrong. The rule: any answer must be true, and giving up needs a good reason. Output: [membership-results.txt](proof/membership-results.txt).

| Version of the check | Result |
|---|---|
| 0.2.13: any failure means "not a member" | Fails. A separate goal proves that this answer is wrong for a member whose group's reply doesn't fit |
| 0.2.14: retry with more space, other failures mean "not a member" | Fails only for "other failures" |
| Stop with an error on any other failure | Passes |
| Always stop with an error | Fails, as it should. It passes a looser rule that only covers the answers, which was our first version |

It was written after the bug was known, and it is not the Rust code. What the operating system promises is an assumption. The maintainers [discussed the "other failures" case](https://github.com/trifectatechfoundation/sudo-rs/issues/1730) and found no practical way to trigger it. To rerun, use `python3 proof/run.py proof/membership.mlw`; three failures are expected.

## The Rust functions

`python3 logic/run.py` needs only `rustc` and takes seconds. It compiles sudo-rs's real `find_item` and `get_aliases` with a small harness, and compares them with writing every alias out in full. All 491,619 small cases that meet the proof's assumptions agree. With a deliberate bug, 55,536 disagree. This is testing, not proof.

## License

`logic/source/mod.rs` and the `.mlw` files come from [sudo-rs](https://github.com/trifectatechfoundation/sudo-rs), under [Apache-2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT).
