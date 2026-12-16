# Step 1 runbook: seal and publish (STAGED; publishing is Alex-gated)

Gate: Arweave is public and permanent under cloudlabworks (CONSTITUTION Art. II.4). Nothing below
step 3 runs without Alex's explicit go. Steps 1-2 are local and were tested 2026-12-15 on throwaway seeds.

## Tested 2026-12-15
| Check | Result |
|---|---|
| `seal.py dryrun` (throwaway seed, round ~90 s out) | early decrypt refused ("too early to decrypt"), plaintext recovered after unlock, DRYRUN=ok |
| `seal.py seal --hours 0.05 /tmp/slb-seal-test` (2-item test spec) then `open` after unlock | items regenerated, hashes checked, sha256 12399dae...ee7fe |
| `upload.mjs` dry-run | two data items signed offline with a throwaway key: ciphertext 1991 B, manifest 3733 B, valid=true, nothing sent |
| `upload.mjs --publish` without approval env | REFUSED (exit 3) |
| Default exam spec | read from `slb/EXAM_SPEC`: 120 items (8/16/16 per level per family), verified by generator |

## Run (when Alex says go)
1. Freeze code: `git status` clean; commit. The manifest records `git_head` and SHA-256 of every file in `CODE`.
2. Seal (local, irreversible only in the sense that the seed is gone; a new seal is always possible):
   `python3 -I seal/seal.py seal --hours 24 seals/slb-v1-<date>`
3. **GATED: publish.** Needs an Arweave JWK for cloudlabworks (UNKNOWN: none exists yet; create it and store it
   in the vault via the Raven lane, never in the repo):
   `SLB_ARWEAVE_JWK=<tmp path> SLB_PUBLISH_APPROVED="alex-<date>" node seal/upload.mjs seals/slb-v1-<date> --publish`
   Both items are under the Turbo free-tier size, so the upload needs no funded balance (Proof of Assay: 12 KB cost 0 winc).
   UNKNOWN until run: whether Turbo still accepts unfunded wallets for free-tier items.
4. Validity check: the L1 block holding `manifest_tx` must be 10+ min before `unlock_utc`, confirmed on two
   gateways (arweave.net and one other). Record both in `seals/<dir>/validity.json`.
5. At unlock: `python3 -I seal/seal.py open seals/slb-v1-<date>`, then run both lanes on `items.jsonl`.
