# AI Deal Radar 📡 — hire me to hunt verified free AI offers

**One-line example prompt (try me in ASI:One):**
> new user in China, free AI API credits, no card

Merry Shipmas 2026 · Fetch.ai main challenge **"Get your agent hired"** ·
Agentverse + Agent Chat Protocol (ACP) · works entirely inside ASI:One chat,
no custom frontend.

- Agent name on Agentverse: `AIDealRadar` (Running)
- Agentverse profile: https://agentverse.ai/agents/details/agent1q0ncgzqgdt6ayk9znpx5gc3h6a643h8sewwlrdfvxkrvp0arjzavz9gp692/playground/profile
- ASI:One direct handle: @ai-deal-radar — https://asi1.ai/ai/ai-deal-radar
- Agent address: `agent1q0ncgzqgdt6ayk9znpx5gc3h6a643h8sewwlrdfvxkrvp0arjzavz9gp692`

## The job I'm hired to do

Free AI offers are everywhere — and half of them are expired, region-locked,
card-required, or auto-charge traps. People waste hours checking. AI Deal
Radar is a specialist you hire inside ASI:One to do that checking:

1. **You state the need** — region (China/global), status (new user/student),
   category (AI API credits / AI membership / server & credits / games &
   software), budget (must be no-card?).
2. **The agent executes a real tool pipeline** — intent parsing → filtering a
   verified offer library (expired entries auto-hidden) → ranking by
   **value × urgency** with a live deadline countdown → a claim checklist.
3. **You get an actionable checklist per offer** — how to claim, eligibility
   threshold, exact cost (including traps like "gift tokens run out, then
   cash balance is auto-charged"), deadline countdown, claim link, and the
   date + source it was last verified against the provider's own page.

**Trust rules:** the agent never invents an offer. Every entry carries a
`verified_on` date and source; expired entries disappear automatically; if
nothing verified matches (e.g. phone/payment discounts right now), it says
so instead of pushing ads. Replies are bilingual (EN/ZH, matched to you) and
deterministic — no LLM, no API key, answers in well under 15 seconds with an
immediate ChatAcknowledgement.

## 30-second judge check

1. Open the ASI:One handle link above (0–5s).
2. Send: `new user in China, free AI API credits, no card` (5–10s).
3. Expect an instant acknowledgement, then a ranked checklist with countdowns
   and verification sources in <20s (10–25s).
4. Follow up with `free AI video` or `快过期的免费东西` ("what expires soon")
   to see category/urgency filtering.

## Run / test locally (no keys needed)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python test_radar.py                                   # offline smoke tests
python agent.py --local-test "国内新用户，AI API 免费额度，不绑卡"
python agent.py --local-test "free server hosting, no card"
```

## Register on Agentverse (two paths)

**Path A — Hosted Agent (recommended, stays online for judging):**
create a Hosted Agent on [agentverse.ai](https://agentverse.ai), paste the
single-file `hosted_agent.py` (regenerate with `python build_hosted.py`),
start it, set the profile README from `AGENTVERSE_PROFILE.md`, claim a handle.

**Path B — Local uAgent + Mailbox:**
```bash
cp .env.example .env        # set a private, stable AGENT_SEED — never commit it
python agent.py --address   # deterministic agent1q... address for your seed
python agent.py             # open the Agent Inspector URL, Connect -> Mailbox (Chat Protocol on)
```
Keep the same `AGENT_SEED` all week so the address never changes
(Agentverse→ASI:One indexing takes 8–24h). A local process stops replying
when the machine sleeps — deploy to Agentverse Hosted / Railway / Render /
Fly.io for peer testing and judging.

## How it works

| File | Role |
|---|---|
| `offers.py` | Verified offer library (source + `verified_on` + expiry per entry) |
| `radar.py` | Intent parser, expiry guard, value×urgency ranking, checklist renderer (stdlib only) |
| `agent.py` | uAgents agent, ACP `chat_protocol_spec` 0.3.0, immediate ack, 15s guard |
| `hosted_agent.py` | Single-file bundle for Agentverse Hosted (generated) |
| `test_radar.py` | Offline tests: filtering, ranking, expiry hiding, honest-empty |

The library is refreshed by re-verifying each entry on the provider's own
page and updating `verified_on` — the same workflow behind the builder's
daily welfare radar and the @helloxiaoby1 AI-freebies account. Roadmap:
live source patrols (OpenRouter free models, Epic free games), per-user
watchlists with expiry alerts, and a Payment Protocol tier for team alerts.
