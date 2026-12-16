# Big Walking Archipelago

**[Explore Open World Live (No Login)](https://bigwalk.baffico.me/)** · **[Project Page & Walkthrough](https://baffico.me/projects/big-walk/)** · **[Self-Hosting Guide](./HOSTING.md)** · **[MIT License](./LICENSE)**

![Big Walking companions waving and pointing](docs/screenshots/hero-crew-plaza.jpg)

> **Fan Tribute & Non-Commercial Notice:** Inspired by **House House's award-winning *Big Walk*** — a strictly non-commercial hobby project built after finishing the game and wanting DLC to keep exploring and solving co-op puzzles with friends. All code, procedural 3D geometry, shaders, physics, and puzzle logic in this repository are original; this project is not affiliated with, endorsed by, or connected to House House in any way.

**Big Walking Archipelago** is a browser-based 4-player 3D co-op puzzle archipelago with spatial WebRTC proximity voice, physical 4-channel walkie-talkies, persistent crew save codes, and 21+ cooperative mechanical and communication puzzles across an open island world. Play the solo open-world explorer instantly at [bigwalk.baffico.me](https://bigwalk.baffico.me/), or self-host the full 4-player server for your crew with one Docker command.

---

## Engineering Highlights

- **Deterministic Shared Physics & Puzzle Simulation (`packages/shared`)** — One authoritative kinematic character controller, terrain/collider world, item-carrying/stacking system, and puzzle state machine shared verbatim across the Colyseus server, Three.js browser client, and automated bot harness.
- **Low-Bandwidth Colyseus Delta Snapshots (`packages/server`)** — Schema delta snapshots paired with `permessage-deflate` cut per-tick wire payload from **20.2 KB → 375 B/tick** (~**59 kbps/player**), keeping 4-player sessions snappy even over cellular or tunneled home connections.
- **Spatial WebRTC Proximity Voice + Physical Walkie-Talkies** — Mesh WebRTC audio attenuated by in-world distance (~30 m falloff) plus physical 4-channel handheld radios you pick up in the world and key (`T` / `Options + Triangle`) to talk across cliffs, domes, and sealed puzzle rooms, with optional TURN relay support for strict mobile/office NATs.
- **21+ Co-Op Puzzles Verified by Automated 2/3/4-Bot Solvers (1,370+ Tests)** — Every puzzle room and progression gate is continuously exercised by headless 2-, 3-, and 4-bot solvers with perception-gated honesty checks, alongside room persistence and checkpoint integration suites (`docs/CHEAT_SHEET.md`).
- **WebGL `<StaticBatch>` & Pooled-Light Pipeline (`packages/client`)** — Procedural architecture, foliage, and landmark meshes are merged through a static batching pass with pooled dynamic lights so the full archipelago stays smooth on laptops and phones alike.
- **4-Mode Hot-Swapping Input** — Seamlessly switches mid-stride between **Keyboard + Mouse**, **DualSense / Xbox Gamepads**, **Mobile Touch Controls**, and **Backbone / Mobile Controllers** with live on-screen prompts.

---

## Screenshots

| Starting Shore & Starter Path | Lighthouse Hub Plaza | Cooperative Puzzle Room |
| :---: | :---: | :---: |
| ![Crew gathered on the starting shore](docs/screenshots/shore-crew.jpg) | ![Crew waving at the lighthouse hub plaza](docs/screenshots/lighthouse-crew.jpg) | ![Co-op puzzle room mechanics](docs/screenshots/coop-puzzle-room.jpg) |

---

## Quick Start

### 1. Docker Compose — Home Wi-Fi / LAN

```bash
git clone https://github.com/justinbaffico-svg/big-walk-archipelago.git
cd big-walk-archipelago
docker compose up -d --build
```

Open `http://localhost:3000` (or `http://<your-lan-ip>:3000` on the same Wi-Fi). Persistent crew saves live in `./data/saves`.

### 2. Instant HTTPS Link for a Test Night (Quick Tunnel, No Account)

Browsers require `https://` for microphone access on non-localhost devices. Spin up an instant Cloudflare Quick Tunnel alongside the game server:

```bash
docker compose --profile quick up -d --build
docker compose logs quicktunnel
```

Copy the printed `https://....trycloudflare.com` URL and share it with up to 3 friends.

### 3. Permanent Self-Hosted Server (Cloudflare Tunnel + Optional Access)

1. Copy `.env.example` to `.env` and set `CLOUDFLARE_TUNNEL_TOKEN` (and optional `TURN_URLS` / `TURN_USERNAME` / `TURN_CREDENTIAL` for mobile/office voice).
2. Point your Cloudflare Tunnel Public Hostname (`bigwalk.yourdomain.com`) at `http://game:3000`.
3. Launch both services:

```bash
docker compose --profile tunnel up -d --build
```

See the full step-by-step **[Self-Hosting Guide](./HOSTING.md)** for Docker Desktop auto-start, Cloudflare Access invite-only policies, save backups, TURN voice relay setup, and non-Docker Node.js / `pm2` hosting.

### 4. Local Development, Tests & Solo Open-World Build

Requires **Node.js 24** (see `.nvmrc`):

```bash
npm ci

# Run server + Vite client together
npm run dev

# Run the full test suite (physics, 21+ puzzle bot solvers, client & server tests)
npm test

# Build the static solo open-world explorer (no backend required, deployed to bigwalk.baffico.me)
npm run build:explore
```

Need to jump straight to a landmark or puzzle room? See [`docs/CHEAT_SHEET.md`](./docs/CHEAT_SHEET.md) for all `CP-*` and `EX-*` checkpoint codes.

---

## AI Agent Setup Prompt

Want **Claude Code**, **Codex**, or **Antigravity** to set up and host this for your crew? Paste this prompt into your agent:

```text
Clone https://github.com/justinbaffico-svg/big-walk-archipelago.git into a clean folder and help me host it for a 4-player co-op session following HOSTING.md.
1. Check whether Docker (`docker compose version`) or Node 24 (`node -v`) is available on this machine.
2. Ask me whether I want:
   (a) Home Wi-Fi LAN only (`docker compose up -d --build`),
   (b) An instant HTTPS test link (`docker compose --profile quick up -d --build`), or
   (c) A permanent domain with Cloudflare Tunnel (`docker compose --profile tunnel up -d --build`, plus optional TURN voice relay in `.env`).
3. Configure `.env` from `.env.example` (never commit `.env`), start the stack, verify `/health` and `/version` return OK, and print the exact URL and crew-invite instructions for my friends.
```

---

## Repository Structure

```text
packages/
  shared/     # Deterministic terrain, physics, items, puzzle evaluators & 2/3/4-bot solvers
  server/     # Authoritative Colyseus room server, WebRTC signaling, crew save store & /config
  client/     # Three.js / React 3D client, StaticBatch renderer, WebRTC voice & 4-mode input
scripts/      # Integration verifiers, HTTPS LAN proxy, checkpoint & cheat-sheet generators
docs/         # Checkpoint cheat sheet & screenshots
HOSTING.md    # Beginner-friendly Docker, Cloudflare Tunnel & TURN voice self-hosting guide
```

---

Built by **Justin Baffico** — [Project Walkthrough](https://baffico.me/projects/big-walk/) · [coin.baffico.me](https://coin.baffico.me/) · [@Justin_Baffico](https://x.com/Justin_Baffico)
