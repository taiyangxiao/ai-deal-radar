# 提交文案（英文，填表时照抄；地址/handle 已回填，剩余待填项已标明）

提交入口有两处，都要做：
1. **app.merryshipmas.com**（项目登记 + Feedback 2/2/1 门槛 + live link）：
   在 /ms/build 登记项目、选 Fetch.ai 主赛道、粘贴 Agentverse profile URL、
   拿 tester link 互评。Submit 在过完 2/2/1 后解锁。
2. **ASI:One submission agent**（Fetch.ai hackpack 要求）：在 ASI:One 里找
   "Merry Shipmas Submission" agent（Online 选手任选一个城市的 submission
   agent），按表单填：project name、location (Online)、contacts、team size
   (1)、GitHub、demo video、Agentverse URL、shared chat URL（可选）。

截止：2026-12-20 07:59 UTC = 12-20 15:59 北京时间（12-19 23:59 PT）。

---

**Project name:** AI Deal Radar

**One-liner:** Hire an agent in ASI:One to hunt verified free AI offers —
ranked by value × urgency, with claim checklists and trap warnings.

**Main Challenge:** Fetch.ai — Get your agent hired
**Power-Ups:** none (add Nebius only if you also wire Token Factory; it then
requires the public repo, which we already have)

**Live link (ASI:One handle):** @ai-deal-radar — https://asi1.ai/ai/ai-deal-radar
**Agentverse profile:** https://agentverse.ai/agents/details/agent1q0ncgzqgdt6ayk9znpx5gc3h6a643h8sewwlrdfvxkrvp0arjzavz9gp692/playground/profile
**Agent address:** agent1q0ncgzqgdt6ayk9znpx5gc3h6a643h8sewwlrdfvxkrvp0arjzavz9gp692
**GitHub repo:** 待填（公开 repo `ai-deal-radar` 上传后回填链接）
**Demo video:** 待填（录制上传 YouTube unlisted / Loom 后回填链接）
**Team ID:** 待填（提交后保存回填）
**Example prompt:** new user in China, free AI API credits, no card

**Problem:** Free AI offers (API credits, memberships, server credits,
freebies) are scattered, expire fast, and hide traps — region locks, card
requirements, auto-charge after gift quota. Checking each one manually
against provider pages takes hours and people still claim dead deals.

**What it does:** Inside ASI:One chat, the user states region / status /
category / budget. The agent runs a deterministic tool pipeline — intent
parsing, filtering a library verified against providers' own pages (expired
entries auto-hidden), value × urgency ranking with deadline countdowns —
and returns a claim checklist per offer: how to claim, threshold, exact
cost and traps, deadline, link, last-verified date and source. Bilingual
EN/ZH. If nothing verified matches, it says so instead of inventing deals.

**Why hire it:** It does the verification work a person would otherwise do
by hand, answers in seconds with an immediate acknowledgement, and its
honesty rules (sourced entries, expiry guard, honest-empty) make it
trustworthy enough to act on. Built on a real daily workflow: the builder
runs a welfare-radar patrol and an AI-freebies account (@helloxiaoby1);
this agent productizes that verified pipeline for anyone in ASI:One.

**Tech:** Python uAgents + Agent Chat Protocol (ACP 0.3.0), Agentverse
hosted, deterministic stdlib engine (no LLM, no API key — no hallucinated
offers, <15s SLA with fallback). Public repo includes offline tests and
local run instructions.

**Starting point / prior work:** Offer-verification workflow and recent
verified entries come from the builder's pre-existing welfare radar
(Dec 16–18 checks); all agent code, ranking engine and library format were
built during Merry Shipmas (Dec 18–19).

**Feedback 2/2/1:** Given 2/2 · Received 1/2 so far · 1 change built (v2,
below), to be linked in the app once v2 is live on Agentverse.

**What Feedback taught you:** A peer tester (@hongxin) said the flow was
smooth and liked the focus on free AI offers, the value-by-urgency ranking,
and how the claim checklist saves time — but asked that the top result's
eligibility and deadline be impossible to miss before starting to sign up.
That taught me the checklist buried the two facts that decide whether a
deal is even claimable. In v2 the top pick now opens with a banner —
"⚠️ TOP PICK — check before you sign up: eligibility: … · deadline: … ·
cost: …" (Chinese version likewise) — surfacing eligibility tags, region,
deadline countdown, and whether it costs money before the detailed
checklist, while the rest of the ranking keeps its existing format.
