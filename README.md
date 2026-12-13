# ⛏️ Gnome's Gold

**Treasure-dig hunts under the Gnome Tavern — a Gno.land realm where the host
cannot move the gold, cannot farm the diggers, and cannot keep the pot by
staying silent.**

Built for the **Gnome Tavern Hackathon** (Gno.land × DoraHacks, Dec 2026).
Testnet only (Onyx, `onyx-1`). Independent project, not affiliated with
Gno.land or DoraHacks.

| | |
|---|---|
| Realm | `gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold` |
| Live page | https://onyx.testnets.gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold — **live**, hunt #1 "Under the old oak" completed on-chain: gold found in cell 12, 12 GNOT pot paid to the finder at reveal (height 1841868) |
| Network | Onyx testnet, chain `onyx-1`, RPC `https://rpc.onyx.testnets.gno.land:443` |
| Toolchain | Gno **v1.8.1** (`gno`, `gnokey`, `gnodev`) |
| License | MIT |

## The game in 30 seconds

1. **Bury.** A host picks one cell of a 5×5 grid and a secret salt, publishes
   only `sha256("gnomesgold:v1:<cell>:<salt>")`, and locks a prize seed
   (≥ 1 GNOT) in escrow. The hash commitment means the treasure cell is
   fixed before the first dig — it can never be moved.
2. **Dig.** Anyone except the host pays the fixed dig fee to claim one cell.
   Each cell can be dug once; every fee joins the pot.
3. **Reveal.** When digging ends, the host reveals cell + salt. The realm
   checks it against the commitment and pays the whole pot (seed + all dig
   fees) to whoever dug the treasure cell, in the same transaction.

## Why the host cannot cheat

Most on-chain games ask you to trust the host. This one is designed so you
don't have to:

| Host trick | What the realm does |
|---|---|
| Move the gold after seeing digs | Impossible — cell is bound by the hash commitment published at creation |
| Close early and keep dig fees | Early close + no finder ⇒ dig fees are **refunded**, host only reclaims the seed. Closing early can never farm diggers |
| Never reveal, keep the pot | After the 48h reveal window anyone calls `SettleGhost` and the **entire pot is split among diggers**, pro-rata per dig. Silence pays the diggers |
| Dig their own hunt | Host address is barred from digging (a second address is possible on any chain — that's why every host has a public record: hosted / found / ghosted, on the leaderboard) |
| Reveal a different cell | Reveal must hash to the exact commitment or the transaction reverts |

No admin keys, no rake, no randomness, no oracle. The only secret in the
system is the host's salt.

### Payout table

| Outcome | Who gets what |
|---|---|
| Treasure dug | Finder takes seed + all dig fees |
| Unfound, hunt ran its term (deadline or full grid) | Host reclaims seed + dig fees |
| Unfound, host closed early | Host reclaims seed, dig fees refunded |
| Host never reveals | Pot split among diggers, pro-rata per dig |
| Canceled before any dig | Seed refunded to host |

## Play it

Get test GNOT from the faucet: https://faucet.gno.land (pick **Onyx**,
100 GNOT per claim). Then either use the realm's **Actions** tab on gnoweb
with a wallet, the static helper page in [`web/index.html`](web/index.html)
(computes your commitment locally, builds the commands), or `gnokey`:

```bash
PKG=gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold
RPC=https://rpc.onyx.testnets.gno.land:443

# 1. Host: bury gold. Compute the commitment LOCALLY (never via a public
#    node — it would learn your cell and salt):
python3 scripts/commitment.py --gen            # strong random salt
python3 scripts/commitment.py 12 <your-salt>   # -> commitment hex

gnokey maketx call -pkgpath $PKG -func CreateHunt \
  -send 10000000ugnot \
  -args "Under the old oak" -args "third row, they say" \
  -args <commitment-hex> -args 1000000 -args 24 \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote $RPC mykey

# 2. Digger: claim cell 12 of hunt 1 (send exactly the dig fee)
gnokey maketx call -pkgpath $PKG -func Dig \
  -send 1000000ugnot -args 1 -args 12 \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote $RPC mykey

# 3. Host: close digging, then reveal (finder is paid in this transaction)
gnokey maketx call -pkgpath $PKG -func CloseHunt -args 1 \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote $RPC mykey
gnokey maketx call -pkgpath $PKG -func Reveal -args 1 -args 12 -args <your-salt> \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote $RPC mykey

# 4. If the host ghosts past the reveal window, anyone settles:
gnokey maketx call -pkgpath $PKG -func SettleGhost -args 1 \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -chainid onyx-1 -remote $RPC mykey
```

Browse hunts, grids and the leaderboard for free on gnoweb — the realm
renders its own pages (`Render`): home, `hunt/<id>`, `rules`, `leaderboard`.

## API

| Function | Who | Send | Effect |
|---|---|---|---|
| `CreateHunt(title, clue, commitment, digFee, durationHours)` | anyone | seed ≥ 1 GNOT | Opens a hunt, returns id |
| `Dig(huntID, cell)` | anyone but host | exactly `digFee` | Claims one cell (0–24, once per hunt) |
| `CloseHunt(huntID)` | host | — | Ends digging early (fees refund if unfound) |
| `CancelHunt(huntID)` | host | — | Refunds seed, only before any dig |
| `Reveal(huntID, cell, salt)` | host | — | Verifies commitment, pays finder or settles unfound |
| `SettleGhost(huntID)` | anyone | — | After reveal window: splits pot among diggers |
| `CommitmentFor(cell, salt)` | view | — | The commitment formula (compute locally!) |
| `HuntCount()`, `PotOf(id)`, `StatusOf(id)`, `EscrowTotal()`, `TotalPaid()`, `StatsOf(addr)` | view | — | Read-only state |

Every state change emits an event (`HuntCreated`, `Dig`, `HuntClosed`,
`HuntWon`, `HuntUnfound`, `HuntGhost`, `HuntCanceled`) so indexers and bots
can follow hunts without scraping Render.

## Security notes

- **Inbound payments** use the official pattern (see Gno's `atomicswap`
  example and effective-gno): payable functions require a direct user call
  (`cur.Previous().IsUserCall()`) before reading `unsafe.OriginSend()`, so a
  payment can never be faked through an intermediate or ephemeral realm.
  Non-payable functions reject attached coins, so funds can't get stuck.
- **Escrow accounting**: `totalEscrow` tracks exactly what live hunts owe;
  `pay()` decrements it first and panics on underflow, reverting the whole
  transaction. Payouts use a fresh `BankerTypeRealmSend` banker per call —
  never stored — which can only spend this realm's own coins.
- **Render** treats titles/clues as attacker-controlled and passes them
  through `sanitize.InlineText` (`gno.land/p/nt/markdown/sanitize/v0`).
- **Bounded state**: title ≤ 80 bytes, clue ≤ 500, digs ≤ 25 per hunt by
  construction, home/leaderboard renders are capped.
- **Salt hygiene**: with 25 cells, the commitment hides the treasure only
  as well as the salt. The helper page and `scripts/commitment.py --gen`
  generate 144-bit salts; a weak or leaked salt lets anyone brute-force
  the cell offline. This is documented in the UI, not hidden.

## Develop

```bash
# Install the toolchain (v1.8.1)
curl -fsSL https://raw.githubusercontent.com/gnolang/gno/master/misc/install.sh | sh -s -- --version v1.8.1

# Tests: gno resolves p/nt imports from a local gno checkout, so run the
# realm from inside one (this is a tooling quirk, not a code problem):
git clone --depth 1 --branch v1.8.1 https://github.com/gnolang/gno.git
cp -r realm gno/examples/gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold
cd gno/examples/gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold
GNOROOT=$PWD/../../../.. gno test -v .     # 11 tests

# Local chain + gnoweb UI with hot reload:
gnodev .                                   # http://localhost:8888
```

Verified locally (2026-12-12): **11/11 `gno test` pass** — full lifecycle
winner-takes-pot, unfound full-term, early-close fee refund, ghost split
with rounding remainder, grid-full auto-close, ghost with no digs, cancel,
guard rails (host dig, wrong fee, duplicate cell, wrong salt, late dig,
coins on non-payable), commitment test vector cross-checked against
Python `hashlib`, and Render sanitization. Also exercised end-to-end on a
local `gnodev` chain: create (10 GNOT seed) → dig miss → dig treasure →
close → reveal paid the 12 GNOT pot to the finder.

## Deploy to Onyx

```bash
# 1. Fund the deploy address from https://faucet.gno.land (Onyx):
#    g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc   (~30 GNOT covers deploy + seed hunt)
# 2. Deploy + seed hunt #1:
./deploy.sh --seed
```

Behind a CONNECT-only egress proxy, `gnokey` cannot reach the RPC
directly; run `python3 scripts/rpc_shim.py` and deploy with
`RPC=http://127.0.0.1:26658 ./deploy.sh --seed`.

## Status

- [x] Realm written, formatted, 11/11 tests green
- [x] End-to-end on local chain (create → dig → close → reveal → payout)
- [x] Static helper frontend (`web/index.html`, no server, local hashing)
- [x] Live on Onyx testnet (deploy height 1806551, enabled by package approver; hunt #1 seeded at height 1841319, pot 12 GNOT after 2 digs)
- [ ] Demo video ≤ 3 min
- [ ] Submit on DoraHacks before **18 Dec 2026, 01:00 UTC**

## Roadmap (retention)

Anyone can host a hunt, so the realm grows without the author: themed hunts
for events and communities, a hosted frontend with wallet digs, hunt
templates (clue packs), and a mainnet deployment if the game finds its
diggers. The rules are immutable and admin-free by design; new features
ship as new realm versions, never by changing live hunts.

## Layout

```
realm/            the Gno realm (gnomesgold.gno, render.gno, tests, gnomod.toml)
web/index.html    static helper: grid picker, local commitment, command builder
scripts/          commitment.py (local hashing), rpc_shim.py (proxy workaround)
deploy.sh         Onyx deploy + optional seed hunt
```
