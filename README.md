<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/github/header-dark.svg">
  <img src="docs/github/header-light.svg" alt="Big Walking Archipelago" width="100%">
</picture>

A four-player browser game by **[Justin Baffico](https://baffico.me/)**

**[Explore solo](https://bigwalk.baffico.me/)** &ensp;·&ensp; [Try a puzzle here](#try-one-of-the-puzzles) &ensp;·&ensp; [Project walkthrough](https://baffico.me/projects/big-walk/) &ensp;·&ensp; [Host on Cloudflare](https://github.com/justinbaffico-svg/big-walking-server) &ensp;·&ensp; [Host with Docker](#quick-start)

[![Three colorful walkers on the trail, one pointing a bright yellow beam across the screen](docs/screenshots/hero-crew-plaza.jpg)](https://bigwalk.baffico.me/)

My friends and I finished House House’s *Big Walk* and wanted another island. I ended up building an archipelago.

I taught middle school computer science before I went into instructional design. You can probably spot the teacher in these 21 puzzles. Figuring something out is only half the job. How do you help a friend see what you see?

## Try one of the puzzles

**How many little black heads are lit up across both pictures?** In the game, you get 3½ seconds. Each player can see only one side.

| Your view | Your friend’s view |
| :---: | :---: |
| [![East side of Blue Signal. Five towers show one, one, two, zero and zero heads.](docs/screenshots/signal-east.jpg)](docs/screenshots/signal-east.jpg) | [![West side of Blue Signal. Five towers show two, two, one, two and three heads.](docs/screenshots/signal-west.jpg)](docs/screenshots/signal-west.jpg) |

<details>
<summary><strong>Check your count</strong></summary>

**14.** Four on the east side and ten on the west. In the game you have to agree on a total, dial it in and submit it. The pattern changes on the next attempt.

</details>

### What I changed after playtesting

During a playtest, the instructions for using the walkie-talkie covered the very thing the player needed to describe.

| Before | After |
| :---: | :---: |
| ![The radio controls cover the middle row of lamps](docs/screenshots/signal-before.jpg) | ![With the prompt gone, the player can see all five towers while holding the radio](docs/screenshots/signal-after.jpg) |

I changed the [radio prompt](packages/client/src/ui/Hud.tsx) to disappear after three seconds. The channel stays visible in the corner. I also closed a loophole in [Blue Signal](packages/shared/src/puzzles/11-blue-signal.ts) that let a third player run between the two sides and read both sets of lights.

## How would you describe the third symbol?

| The pattern you see | The tiles your friend can reach |
| :---: | :---: |
| ![The target sequence of five hand-drawn symbols in the Orange Barn](docs/screenshots/barn-target.jpg) | ![Nine symbol tiles hang on the other side of the soundproof glass](docs/screenshots/barn-rack.jpg) |

In the [Orange Barn](packages/shared/src/puzzles/10-orange-barn.ts), you’re looking at the answer and your friend has the pieces. You can see each other through the window, but the glass cuts off voice chat. Try drawing that third symbol in the air.

## A walk around the islands

| Grab a radio | Pick a trail |
| :--- | :--- |
| ![Three walkers wave next to the yellow radios on the starting beach](docs/screenshots/shore-crew.jpg) | ![A signpost at a fork in the trail points toward Red Tower, Hoop and HQ, and Checkers](docs/screenshots/bridge-crew.jpg) |
| Match channels to talk when you’re too far apart to hear each other. | Split up at the fork. Good luck agreeing on what “over by the tree” means. |

| Find the live microphone | Make a pattern |
| :--- | :--- |
| ![Microphone stands under the striped roof of the sound check dome](docs/screenshots/mic-dome.jpg) | ![Blue kettles mark squares on the other side of a red window in a four-player session](docs/screenshots/coop-puzzle-room.jpg) |
| Try each mic until your friend in the headphones raises a hand. | Arrange the blue kettles so your partner can copy the pattern onto a button panel. |

| Pass it uphill | Bring it home |
| :--- | :--- |
| ![Two walkers wait on a grassy slope during the heavy ball relay at sunset](docs/screenshots/ball-relay.jpg) | ![The crew celebrates the fourth green gourd beside the unlocked lighthouse key machine](docs/screenshots/lighthouse-crew.jpg) |
| The ball is too heavy to carry uphill. Hand it off and run ahead for the next pass. | Four green gourds unlock the key that gets the crew across the drawbridge. |

*These are in-game captures. The posed group shots use test companions. The online puzzle shots come from multiplayer playtests.*

## How I built it

- **One world, several viewpoints.** [Three.js and React](packages/client/src) draw the world in each browser. The [Colyseus server](packages/server/src/IslandRoom.ts) runs the puzzles and broadcasts [changes to the world](packages/shared/src/net/snapshotDelta.ts) 20 times a second.
- **Sound as a game mechanic.** [WebRTC voice](packages/client/src/comms/VoiceComms.ts) fades with distance. Handheld radios extend your range, but some puzzle rooms block even those.
- **Different ways to play.** The [input manager](packages/client/src/core/InputManager.ts) switches between keyboard and mouse, touch and controllers during play.
- **Two ways to test a puzzle.** [Automated solvers](packages/shared/test/puzzles) check that a crew can earn the reward. First-person playtests catch things like the radio prompt blocking a clue.

[![The lighthouse beam sweeps over the trees and a campfire at dusk](docs/screenshots/lighthouse-dusk.jpg)](https://bigwalk.baffico.me/)

**[Play the solo explorer](https://bigwalk.baffico.me/)** · [See more of my projects](https://baffico.me/projects/) · [Visit my arcade](https://coin.baffico.me/)

Big Walking is an unofficial, non-commercial fan project inspired by House House’s *Big Walk*. It is not affiliated with House House. Free for personal, non-commercial use under the [PolyForm Noncommercial License 1.0.0](LICENSE.md); see the [fan project notice](NOTICE.md).

---

## Quick Start

**Want to play with up to three friends without leaving a computer on?** Use the [Cloudflare version](https://github.com/justinbaffico-svg/big-walking-server#host-a-game-for-friends). The steps below run the server on your own computer.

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

Only use a quick tunnel with disposable saves and no relay credentials. Anyone with its address can access the island list. Open the printed HTTPS address, choose **Start a new island**, then **Invite**. Friends open the full link and choose **Join with code**. Stop the temporary tunnel with `docker compose --profile quick down` before using a protected hostname.

### 3. Permanent Self-Hosted Server (Cloudflare Tunnel + Access)

1. Copy `.env.example` to `.env` and set `CLOUDFLARE_TUNNEL_TOKEN` (and optional `TURN_URLS` / `TURN_USERNAME` / `TURN_CREDENTIAL` for mobile/office voice).
2. Protect the whole hostname with Cloudflare Access before publishing it. Point your Cloudflare Tunnel Public Hostname (`bigwalk.yourdomain.com`) at `http://game:3000`.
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
