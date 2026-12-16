# Hosting Big Walking on your always-on PC (beginner guide)

**What you'll end up with:** a game at `https://bigwalk.yourdomain.com`. One person starts an online island and copies its crew invite from Settings; friends open that invite in Chrome / Safari (laptop or phone) and press **Continue saved crew** to join the same island with proximity voice. Your PC does the hosting; nothing needs to be opened on your router.

**Existing setup:** if your PC already runs cloudflared and Cloudflare Access for `bigwalk.yourdomain.com`, keep that connector and policy. Read the existing-setup note in section 4, then sections 5–7 for crew saves and voice. You do not need a second tunnel.

**How it works (one paragraph):** the game is a website plus a small multiplayer "room server". Both run as **one program** on your PC, listening on port **3000**. A free tool from Cloudflare called a **tunnel** connects your PC *outwards* to Cloudflare, and Cloudflare gives you a secure `https://` address that forwards to that program. Because the PC calls out (instead of the internet calling in), you don't touch your router, and you get the HTTPS that browsers require before they allow microphones.

```
friends' browsers ──https──▶ Cloudflare ◀──tunnel── your PC ──▶ Big Walking (port 3000)
```

---

## Private Release Quick-Start

1. **Play on your Mac or Wi-Fi.** From the checkout, install dependencies once with `npm ci` on Node 24, then run `npm run release:private`. Use the LAN address printed by the launcher on other devices. The launcher builds the web client on the first run. Use `-- --build` after changing code. For same-Wi-Fi HTTPS, run `npm run release:private -- --https` and use the printed HTTPS address. Accept the proxy's self-signed certificate warning on each test device. For a remote playtest with `cloudflared` installed, run `npm run release:private -- --tunnel` and share the printed `trycloudflare.com` URL with your crew. Anyone with that URL can join until you stop the launcher.
2. **Update the always-on PC.** For the Compose-managed connector at `bigwalk.yourdomain.com`, run this from the PC's checkout on `main` after pulling updates:

   ```bash
   git pull --ff-only origin main && docker compose --profile tunnel up -d --build
   ```

   To stamp the container with its source commit, set `APP_COMMIT` in the Compose environment to the output of `git rev-parse --short HEAD` before building. Set `APP_VERSION` there to override the default container version, `0.2.0-private.1`.
3. **Check the running release.** Open [local health](http://127.0.0.1:3000/health) and [local version](http://127.0.0.1:3000/version), or `https://bigwalk.yourdomain.com/health` and `https://bigwalk.yourdomain.com/version`. Both routes report `ok`, version, commit, uptime in seconds, and the active crew count. Compare `commit` with `git rev-parse --short HEAD`. An unstamped container reports `unknown`.

The launcher saves to `data/saves` by default. Use `-- --isolated` for test saves under `.cache/private-release-saves`, or `-- --save-dir <path>` for a custom directory. Run one server per save directory. Stop the launcher with Ctrl+C.

---

## 0. Before you start (one-time, ~10 minutes)

1. **Keep the PC awake.** Windows: *Settings → System → Power* → Screen and sleep → set **"When plugged in, put my device to sleep after"** to **Never**. Linux: disable suspend in power settings.
2. **Turn it back on after power cuts (optional but nice).** In the PC's BIOS/UEFI setup, look for **"Restore on AC Power Loss" → Power On**.
3. **Get the game onto the PC.** Clone the repository on your always-on PC:
   - Install Git (Windows: <https://git-scm.com/download/win>), then in a terminal:
     ```bash
     git clone https://github.com/justinbaffico-svg/big-walk-archipelago.git
     cd big-walk-archipelago
     ```
   - (Or fork the repository first if you want to maintain your own customizations.)

---

## 1. Install Docker (runs the game in a tidy box that restarts by itself)

- **Windows 10/11:** install **Docker Desktop** from <https://www.docker.com/products/docker-desktop/>. Accept the WSL 2 prompt, reboot if asked. Then open Docker Desktop → ⚙️ Settings → General → tick **"Start Docker Desktop when you sign in"**.
  - Windows also needs to sign in by itself after a reboot for this to work: search *"netplwiz"* or set up automatic sign-in (optional; otherwise just log in after a restart).
- **Ubuntu / Linux mini PC:**
  ```bash
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker $USER   # then log out and back in
  ```
  Docker starts on boot automatically on Linux.
- **Mac:** Docker Desktop, same as Windows.

Check it worked: `docker --version` should print a version.

---

## 2. First run — play on your home Wi-Fi only

In a terminal inside the `big-walk-archipelago` folder:

```bash
docker compose up -d --build
```

The first build takes a few minutes. Then:

- On the PC itself: open <http://localhost:3000>.
- From a phone/laptop on the **same Wi-Fi**: find the PC's local address (Windows: run `ipconfig` and look for **IPv4 Address**, e.g. `192.168.1.42`; Linux: `hostname -I`) and open `http://192.168.1.42:3000`.
  - Windows may pop up a firewall question — click **Allow**.

> Voice chat will **not** work on this plain `http://` LAN address from other devices (browsers only allow the mic on `https://` or `localhost`). Step 3 or 4 fixes that.

Useful commands:

| What | Command |
| --- | --- |
| See if it's running | `docker compose ps` |
| See the server's messages | `docker compose logs -f game` |
| Stop it | `docker compose down` |
| Start it again | `docker compose up -d` |

---

## 3. Instant public link for a test night (no account needed)

```bash
docker compose --profile quick up -d --build
docker compose logs quicktunnel
```

In the log, look for a line containing **`https://something-random.trycloudflare.com`**. That's your link — send it to friends. The HTTPS page allows microphone permission; cross-network voice may also need TURN (section 7).

Downsides: the address **changes every time** the PC or Docker restarts, and Cloudflare doesn't guarantee these quick tunnels. Great for trying things out; use step 4 for the real thing.

---

## 4. Your own permanent address (recommended)

You need a free Cloudflare account and a domain name (about $10/year — buying it *through* Cloudflare is simplest).

1. **Create a Cloudflare account** at <https://dash.cloudflare.com/sign-up>.
2. **Get a domain:** Dashboard → **Domain Registration → Register Domains** and buy one (e.g. `yourdomain.com`). If you already own a domain elsewhere, use **Add a domain** and follow the steps to point its nameservers at Cloudflare.
3. **Create the tunnel:** Dashboard → **Zero Trust** (left menu) → **Networks → Tunnels** → **Create a tunnel** → choose **Cloudflared** → name it `big-walking` → Save.
4. **Copy the token:** on the "Install and run a connector" screen, pick any OS. The command shown ends with a very long string after `--token` (it starts with `eyJ…`). Copy **only that long string**.
5. **Put the token on the PC:** in the repo folder, copy `.env.example` to a new file named `.env` and paste it:
   ```
   CLOUDFLARE_TUNNEL_TOKEN=eyJhIjoi...the whole long thing...
   ```
6. **Point an address at the game:** back in the tunnel's settings, open **Public Hostnames** (newer dashboards call it **Published application routes**) → **Add**:
   - Subdomain: `bigwalk` (or your chosen subdomain)
   - Domain: `yourdomain.com`
   - Service type: **HTTP**, URL: **`game:3000`**
   - Save.
7. **Start everything:**
   ```bash
   docker compose --profile tunnel up -d --build
   ```
8. Open **`https://bigwalk.yourdomain.com`**. 🎉 That's the link you share.

The tunnel shows **HEALTHY** in the Cloudflare dashboard when it's connected.

### Running with Cloudflare Tunnel + Access

Open **`https://bigwalk.yourdomain.com`** in the browser, sign in through Cloudflare Access (if enabled), then share the crew invite from that same address. Allow each friend's identity in your Access policy. Keep the page, `/crew`, `/config`, the Colyseus matchmaking endpoints and WebSocket upgrades on this same hostname and under the same Access application. This avoids a second hostname's login/cookie requirements.

The room server address **`wss://bigwalk.yourdomain.com`** is correct. `https://` serves the website and enables the browser microphone permission; `wss://` carries the live game connection. They use the same public hostname. The tunnel's local target can remain **`http://localhost:3000`** when cloudflared runs directly on the PC, or **`http://game:3000`** when both services run in Compose. HTTPS at the browser does not require a local HTTPS certificate on the PC. Cloudflare documents [Tunnel WebSocket support](https://developers.cloudflare.com/cloudflare-one/faq/cloudflare-tunnels-faq/) and [proxied WebSocket behavior](https://developers.cloudflare.com/network/websockets/).

The browser checks the **page's** secure context before enabling its microphone, even if the game socket is secure. Each friend still needs to allow microphone access. See [MDN's microphone requirements](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia). Cloudflare Access protects entry to the website; voice media uses WebRTC between players (or a TURN relay), so the tunnel alone does not guarantee voice across every network. [ICE/STUN/TURN](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API/Protocols) handle those paths; see section 7.

Cloudflare can terminate WebSockets during maintenance, and PCs/phones can lose connectivity. Reload the saved invite after a disconnect; the crew code identifies the island independently of the temporary room ID.

---

## 4b. Same-Wi-Fi playtest on a dev machine (no Docker, no domain)

For a quick test night where everyone is on your Wi-Fi: `npm run build`, then `npm run start -w @bigwalk/server -- --port 3000` and, in a second terminal, `npm run playtest:https`. It prints `https://<your-wifi-address>:3443/`. Everyone (including you) opens that address and accepts the one-time certificate warning, and phone microphones work. Nothing is published to the internet.

---

## 5. Sending friends to the right game and saving progress

- One person opens **`https://bigwalk.yourdomain.com`**, starts a new online island, then copies the **crew invite** from Settings and sends that exact link to the other three. Keep the crew save code too. The invite includes `?save=CODE`, so it finds the same island after everyone leaves or the server restarts. A crew is **four players**; a full crew shows an error instead of starting a different island.
- To return later, open that invite or enter the code on the title screen. A code belongs to the server that created it. A new island gets another code and leaves the old save intact. An unknown, damaged or unsupported save shows an error; it does not silently replace your progress.
- If someone disconnects, reload the same invite to rejoin. They spawn at the safe starting shore, with empty hands. Their held or stowed items are released by the shared simulation when they leave. Player locations, stacks and inventories are not personal save slots.
- Shortcut link (skips the title screen): `https://bigwalk.yourdomain.com/?autostart=1&online=1&bots=0`. Bots (`bots=1`–`3`) are for solo testing only.
- Voice: each person turns on the **🎙️ Mic** chip (or **Settings → Microphone**) and allows the microphone. You hear people within ~30 m. For longer range, pick up one of the **physical walkies** on the starter path and hold **T** (controller: Options + Triangle) to talk to anyone holding a radio on the same channel.
- **Settings** shows a diagnostics line (`voice links · hearing · voice output`) that tells you whether voice connected.
- Solved puzzles, reward gourds, keys and hub/tower progression are saved on the hosting PC. If everyone leaves, rejoining the code restores this progress and puts everyone at the starting shore. Unfinished puzzle attempts restart open and fresh, so nobody returns to a sealed or half-finished attempt. Offline solo practice remains temporary.
- The server saves immediately after a solve, every 60 seconds while active, on a departure, and on room disposal or a normal server shutdown. A sudden power failure can lose changes since the last completed save. Settings reports save success or an error; if saving fails, keep the server running and check its logs.

---

## 5b. Where saves live and how to back them up

With Docker Compose, `./data` on the hosting PC is mounted at `/app/data`, and `SAVE_DIR=/app/data/saves`. Crew files are `data/saves/CODE.json`. Container rebuilds and `docker compose down` keep this host folder. `git pull` also leaves the ignored `data/` folder in place. Keep the same `SAVE_DIR` after every restart or update; changing it selects a different save store. Never run `git clean -fdx` in a hosting checkout: it removes ignored saves and local configuration. **Cloudflare Tunnel and Access do not store game saves:** the PC's disk does. Keep the PC and its disk available. Run one game-server process per save directory; this file store is for one host process, not a multi-server cluster.

Without Docker, the default is `data/saves` inside this checkout, independent of the shell's current directory. You can set an absolute `SAVE_DIR` environment variable before starting the server. If you move or re-clone the repository, copy that save directory too. `.env` is read by Docker Compose; for a direct Node launch, export variables in the service or terminal.

For a consistent backup, stop the game normally, copy the **entire `data/` folder** to your backup location, then start the game again. To restore, stop the game, restore the folder to the same place, and restart. Preserve failed/corrupt files for diagnosis rather than deleting them. Save codes provide access to a crew island; keep invitations inside your friend group and keep `data/` out of Git/public file hosting.

---

## 6. Updating the game after new changes

After pulling new changes, stop the game normally and back up `data/`. On the PC, in the repo folder with no unfinished local edits:

```bash
git switch main
git pull --ff-only origin main
docker compose --profile tunnel up -d --build
```

(Use `--profile quick` instead if you're on the quick tunnel, or no profile for LAN-only.) Anyone playing gets disconnected for ~30 seconds while it restarts.

---

## 7. Voice chat for friends on phones / office networks (optional TURN relay)

Most home networks connect voice directly between players. Some mobile networks and offices block that; those players will see others but not hear them. A **TURN relay** fixes it:

1. Sign up for a TURN service with a free tier (e.g. Cloudflare Realtime TURN, or Metered.ca "Open Relay"). They give you URLs, a username and a credential.
2. Add them to `.env`:
   ```
   TURN_URLS=turn:relay.example.com:3478,turns:relay.example.com:5349
   TURN_USERNAME=your-user
   TURN_CREDENTIAL=your-password
   ```
3. `docker compose --profile tunnel up -d --force-recreate game` to apply the new environment. The game hands these to every browser automatically (you can check at `https://bigwalk.yourdomain.com/config`).

---

## 8. Safety notes

- The tunnel means **no ports are open on your router**; Cloudflare only forwards web traffic for that one address to that one program.
- Anyone with the link can join. To make it invite-only, add **Cloudflare Access** (Zero Trust → Access → Applications → Self-hosted → your `bigwalk.yourdomain.com` address → allow a list of emails). Friends then confirm their email once before playing.
- Keep `.env` private (it's already in `.gitignore`, so it won't be uploaded to GitHub).

---

## 9. Troubleshooting

| Problem | Fix |
| --- | --- |
| `docker: command not found` | Docker Desktop isn't installed or isn't running — open it and wait for the whale icon to stop animating. |
| Page doesn't load on `localhost:3000` | `docker compose ps` — is `game` "Up (healthy)"? If not, `docker compose logs game` to inspect the server output. |
| `https://bigwalk...` shows a Cloudflare error 1033 / 502 | The tunnel can't reach the game: check the Public Hostname service is exactly `game:3000` (HTTP), and that you started with `--profile tunnel`. |
| Friends see "Couldn't reach the room server" | Open `https://bigwalk.yourdomain.com` and complete Access login first. Check the tunnel target, server logs and WebSockets setting; share a new code-based invite rather than an old temporary room-ID invite. |
| Voice: nobody hears anyone | Must be the `https://` link; each person turns the **Mic** on and allows it; on phones, unmute the ringer. Open Settings: `(failed)` after *voice links* → add a TURN relay (section 7); `voice output blocked` → tap the game once. |
| Voice: echo/feedback | Wear headphones, or move apart in-game (voice fades out past ~30 m). |
| Everything stopped after a reboot | Windows: Docker Desktop must start at sign-in and the PC must be signed in. Then `docker compose --profile tunnel up -d`. |

---

## Without Docker (alternative)

If Docker won't install on your PC:

1. Install **Node.js 24 LTS** from <https://nodejs.org>.
2. In the `big-walk-archipelago` folder:
   ```bash
   npm ci
   npm run build
   npm run start -w @bigwalk/server -- --port 3000
   ```
3. Keep it running and auto-start it: `npm install -g pm2`, then `pm2 start npm --name big-walking -- run start -w @bigwalk/server -- --port 3000`, then `pm2 save` (Windows: also `npm install -g pm2-windows-startup && pm2-startup install`; Linux: `pm2 startup` and run the command it prints).
4. Tunnel: install **cloudflared** (<https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/>), then run the "install connector" command from step 4 above **as administrator** — it installs itself as a service. Point the Public Hostname at **`http://localhost:3000`** instead of `game:3000`.
