# Demo video script — Gnome's Gold (≤ 3:00)

Format: screen recording, English narration (judges), 1080p if possible.
Record AFTER Onyx deploy so every screen is the live testnet. Prepare
before recording: hunt #1 live with 2 digs already in (one miss, one on
the treasure cell), second key ready, web/index.html open in a tab.

| Time | Screen | Narration |
|---|---|---|
| 0:00–0:15 | Realm home on gnoweb (live hunts table) | "This is Gnome's Gold — treasure-dig hunts on Gno.land. A host buries gold in one cell of a five-by-five grid, and locks the prize in escrow. The twist: the host can't cheat." |
| 0:15–0:45 | web/index.html: pick cell 12, generate salt, build command | "The host picks a cell and a secret salt. The browser hashes them locally — only the hash goes on-chain, so the treasure cell is fixed before anyone digs, and nobody can see where it is." |
| 0:45–1:10 | Terminal: CreateHunt tx → OK; refresh gnoweb hunt page | "Creating the hunt locks ten test GNOT in the realm. Here's the hunt page the realm renders itself — pot, dig fee, deadline, and the empty yard." |
| 1:10–1:40 | Terminal: Dig cell 3 (miss), Dig cell 12; refresh grid | "Diggers pay one GNOT to claim a cell. Every fee joins the pot. Two digs in, the grid shows what's been dug — but not where the gold is." |
| 1:40–2:05 | Terminal: CloseHunt, then Reveal 12 + salt → "Gold found… takes the pot of 12 GNOT"; refresh hunt page (🏆) | "The host reveals. The realm checks the reveal against the original hash and pays the whole pot — seed plus dig fees — to whoever dug the treasure cell, in the same transaction." |
| 2:05–2:35 | Rules page on gnoweb | "And if the host tries to cheat? Close early and the dig fees are refunded. Never reveal, and anyone can settle the ghost hunt — the diggers split the pot. Silence doesn't pay." |
| 2:35–3:00 | Leaderboard + repo README | "No admin, no rake, no randomness — just a hash, an escrow, and a grid. Anyone can host a hunt. Code, tests and docs are in the repo. Come dig." |

## Recording checklist

- [ ] Onyx deploy done, hunt #1 seeded (cell 12, salt `tavern-demo-salt-1`
      is public for the demo — say "testnet demo salt" if shown)
- [ ] Digs pre-made from second key so reveal pays a different address
- [ ] Browser zoom 125%, terminal font large, notifications off
- [ ] No private keys, passwords, or seed phrases on screen — ever
- [ ] Export ≤ 3:00, upload (YouTube), paste link into DoraHacks draft
- [ ] Fallback if RPC is slow on recording day: record the same flow on
      local gnodev and say so on screen — but prefer live Onyx
