// Stage or publish a seal directory (seed.tle + manifest.json) to Arweave via Turbo.
//   node seal/upload.mjs <sealdir>            DRY RUN (default): sign offline with a throwaway key, no network
//   SLB_ARWEAVE_JWK=<path> SLB_PUBLISH_APPROVED=<who-date> node seal/upload.mjs <sealdir> --publish
// Publishing is public and permanent under cloudlabworks: Alex-gated (CONSTITUTION Art. II.4).
// Both items stay under the Turbo free-tier size (100 KiB each), checked below.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { createRequire } from "node:module";
const require = createRequire(path.join(path.dirname(new URL(import.meta.url).pathname), "js/package.json"));
const Arweave = require("arweave");
const { createData, ArweaveSigner } = require("@dha-team/arbundles");

const [dir, flag] = process.argv.slice(2);
if (!dir) { console.error("usage: node seal/upload.mjs <sealdir> [--publish]"); process.exit(2); }
const ct = fs.readFileSync(path.join(dir, "seed.tle"));
const manText = fs.readFileSync(path.join(dir, "manifest.json"));
const man = JSON.parse(manText);
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
if (sha(ct) !== man.ciphertext_sha256) { console.error("ciphertext hash mismatch"); process.exit(1); }
const FREE = 100 * 1024;
for (const [n, b] of [["seed.tle", ct], ["manifest.json", manText]]) {
  if (b.length > FREE) { console.error(`${n} ${b.length} B exceeds free tier`); process.exit(1); }
}
const base = [
  { name: "App-Name", value: "Sealed-Lane-Bench" },
  { name: "SLB-Manifest-Version", value: String(man.manifest_version) },
  { name: "SLB-Drand-Chain", value: man.drand.chain_hash },
  { name: "SLB-Drand-Round", value: String(man.drand.round) },
  { name: "SLB-Ciphertext-SHA256", value: man.ciphertext_sha256 },
];
const ctTags = [...base, { name: "Content-Type", value: "application/x-tlock-armor" }, { name: "SLB-Part", value: "ciphertext" }];
const manTags = (ctId) => [...base, { name: "Content-Type", value: "application/json" }, { name: "SLB-Part", value: "manifest" },
  { name: "SLB-Ciphertext-Tx", value: ctId }];

if (flag !== "--publish") {
  const jwk = await Arweave.init({}).wallets.generate(); // throwaway, memory only
  const signer = new ArweaveSigner(jwk);
  const a = createData(ct, signer, { tags: ctTags }); await a.sign(signer);
  const b = createData(manText, signer, { tags: manTags(a.id) }); await b.sign(signer);
  const ok = (await a.isValid()) && (await b.isValid());
  console.log(JSON.stringify({ mode: "dry-run", ciphertext: { id: a.id, bytes: a.getRaw().length }, manifest: { id: b.id, bytes: b.getRaw().length }, valid: ok }));
  console.log("DRYRUN=" + (ok ? "ok" : "fail") + " (ids are from a throwaway key; nothing was sent)");
  process.exit(ok ? 0 : 1);
}

if (!process.env.SLB_PUBLISH_APPROVED || !process.env.SLB_ARWEAVE_JWK) {
  console.error("REFUSED: publishing needs SLB_PUBLISH_APPROVED (Alex's approval ref) and SLB_ARWEAVE_JWK"); process.exit(3);
}
const { TurboFactory } = await import(require.resolve("@ardrive/turbo-sdk"));
const turbo = TurboFactory.authenticated({ privateKey: JSON.parse(fs.readFileSync(process.env.SLB_ARWEAVE_JWK, "utf8")) });
const r1 = await turbo.upload({ data: ct, dataItemOpts: { tags: ctTags } });
const r2 = await turbo.upload({ data: manText, dataItemOpts: { tags: manTags(r1.id) } });
const rec = { approved: process.env.SLB_PUBLISH_APPROVED, uploaded_utc: new Date().toISOString(), ciphertext_tx: r1.id, manifest_tx: r2.id,
  winc: [r1.winc, r2.winc], unlock_utc: man.drand.unlock_utc };
fs.writeFileSync(path.join(dir, "arweave.json"), JSON.stringify(rec, null, 2) + "\n");
console.log(JSON.stringify(rec));
