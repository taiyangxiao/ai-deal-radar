"""AI Deal Radar — Agentverse Hosted Agent (single file, paste into editor).

Verified free-offer radar: filter -> value x urgency rank -> claim checklist.
No LLM, no API key. Expired offers are auto-hidden. Bilingual EN/ZH.
Example prompt: "new user in China, free AI API credits, no card"
"""
import asyncio
import re
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from uagents import Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec,
)

"""Verified free-offer library for AI Deal Radar.

Every entry was checked against the provider's own page (or the official
event page) by the builder's welfare-radar workflow before being added.
`verified_on` is the last check date. Entries past `expires_at` are
automatically hidden by radar.py — the agent never recommends an expired
deal. To refresh the library, re-verify each entry on its source page and
update `verified_on`; delete entries you cannot re-verify.

Categories: ai_api, ai_membership, server, game_software, phone_payment,
product_discount.
Regions: "global", "china", "us", ... Eligibility tags: "new_user",
"student", "developer", "mainland_phone", "real_name", "no_card", ...
"""

OFFERS = [
    {
        "id": "scaledown-dec-free",
        "title": "ScaleDown: 5 specialist models free & unlimited on its own API (December)",
        "category": "ai_api",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 8,
        "value_note": "Classify / Extract / Summarize / Compress / Toolcall models, unlimited in December, plus 50M free starter tokens for new accounts",
        "cost": "Free on ScaleDown's own API until Dec 31. On OpenRouter/Vercel only Tool Calling is free; the rest is $0.05 per 1M input tokens (output free), and ScaleDown's own API returns to that price after Dec 31.",
        "how_to_claim": "Register at scaledown.ai, create an API key (no credit card). Base URL https://api.scaledown.ai/v1 (OpenAI-compatible). Put extract/summarize/toolcall in `model`; Classify uses the /classify endpoint, not chat completions.",
        "url": "https://scaledown.ai",
        "expires_at": "2026-12-31T23:59:59+08:00",
        "verified_on": "2026-12-16",
        "source": "ScaleDown official announcement + website + docs, checked 2026-12-16",
    },
    {
        "id": "opencode-free-models",
        "title": "OpenCode: 12 models limited-time free inside the client",
        "category": "ai_api",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 9,
        "value_note": "Includes DeepSeek V4.1 Flash 1214, Hy4 flash, MiMo-V2.6-Flash, Muse Ember 1.1, Big Pickle; no prepayment needed",
        "cost": "Free only inside the OpenCode client; the list can change any time. Privacy caveat: Big Pickle, Tidepool, Iceman and Flint may use free-period data to improve models, and the two Nemotron endpoints log usage. DeepSeek V4.1 Flash 1214 Free and Hy4 flash Free state zero retention / no training. Ember 1.1 free is region-limited — if it is not in your list, your region is not enabled.",
        "how_to_claim": "Install OpenCode, type /models, pick a model marked Free. Prefer DeepSeek V4.1 Flash 1214 Free or Hy4 flash Free for private code.",
        "url": "https://opencode.ai/docs/console/models",
        "expires_at": None,
        "verified_on": "2026-12-17",
        "source": "OpenCode official docs (console/models), checked 2026-12-17",
    },
    {
        "id": "scnet-new-user",
        "title": "SCNet (超算互联网) MaaS new-user pack: 10M free tokens + 0.1 CNY pack up to 100M tokens",
        "category": "ai_api",
        "regions": ["china"],
        "eligibility": ["new_user", "mainland_phone", "real_name"],
        "value_score": 10,
        "value_note": "Register for 10M tokens (GLM-5.3-Flash, 1024K context, 30 days), then a 0.1 CNY first-order pack, 6 choices, best is DeepSeek-V4.1-Flash 100M tokens",
        "cost": "0.1 CNY for the pack (1 per account, daily 10:00 Beijing stock release, pay promptly or the order auto-cancels). Warning: gifted tokens are consumed first, then cash balance is auto-charged — disable the key before the gift runs out if you do not want charges. Same phone/ID/payment account multi-accounts do not count as new users.",
        "how_to_claim": "Register during the activity window, claim the 10M tokens, then buy one 0.1 CNY pack at the daily 10:00 Beijing stock release. DeepSeek -1017 suits Q&A/long docs/agents, -261214 suits computer-use/code fixes; GLM-5.3-Flash pack is 50M, GLM-5.4 and MiniMax-M4 packs are 10M each.",
        "url": "https://www.scnet.cn/home/subject/maas/index.html",
        "expires_at": "2026-12-31T23:59:59+08:00",
        "verified_on": "2026-12-18",
        "source": "SCNet official activity page, checked 2026-12-18",
    },
    {
        "id": "amd-china-free-api",
        "title": "AMD China Token Factory: free API pool, no GPU instance, no credits burned",
        "category": "ai_api",
        "regions": ["china"],
        "eligibility": ["developer"],
        "value_score": 7,
        "value_note": "Call DeepSeek V4.1 Flash, GLM-5.3-Flash, MiMo-V2.6-Flash etc. via OpenAI- and Anthropic-compatible protocols; works with Cherry Studio and Claude Code",
        "cost": "Free daily quota in pts, resets at 00:00 Beijing; amount varies per account (commonly ~1 pt — ignore claims of a fixed 10). Officially for trial/development, not production, no resale. China site only.",
        "how_to_claim": "Log in to AMD China Token Factory, copy the rc- API key, set Base URL to developer.amd.com.cn/radeon/api/v1.",
        "url": "https://developer.amd.com.cn/radeon/api/v1",
        "expires_at": None,
        "verified_on": "2026-12-17",
        "source": "AMD official docs (amd-aim.github.io/radeon-cloud-docs), checked 2026-12-17",
    },
    {
        "id": "modelbest-limited-free",
        "title": "ModelBest （面壁）: 4 models limited-time free + 100 new-user credits",
        "category": "ai_api",
        "regions": ["china"],
        "eligibility": ["new_user", "mainland_phone"],
        "value_score": 7,
        "value_note": "Two MiniCPM-V-4.7 vision models (256K context, image/video) and two MiniCPM-OCR document models, input and output both marked limited-time free; direct connection in China",
        "cost": "Free for now; no end date announced (provider says changes are announced a week ahead). China site requires a mainland phone number.",
        "how_to_claim": "Register (100 free credits for new users), call api.modelbest.cn/v1.",
        "url": "https://api.modelbest.cn/v1",
        "expires_at": None,
        "verified_on": "2026-12-17",
        "source": "ModelBest official pricing page, cross-checked 2026-12-15 and 2026-12-17",
    },
    {
        "id": "google-vids-free",
        "title": "Google Vids: 25 free AI videos, no subscription",
        "category": "ai_membership",
        "regions": ["global"],
        "eligibility": ["no_card"],
        "value_score": 8,
        "value_note": "Raised from 4/month to 25 free AI videos for personal and Workspace Google accounts; video via Omni 2.1 Flash, music via Lyria 3.5",
        "cost": "Free until Jan 31, 2027. Caveat: Google does not state whether 25 refreshes monthly or is a total pool for the whole period — treat it as a total pool and use it before Jan 31. Availability depends on account region; check whether the AI video entry appears in vids.new.",
        "how_to_claim": "Open vids.new on desktop, sign in, choose Create AI videos, describe the scene.",
        "url": "https://vids.new",
        "expires_at": "2027-01-31T23:59:59+08:00",
        "verified_on": "2026-12-17",
        "source": "Google official blog announcement 2026-12-16, checked 2026-12-17",
    },
    {
        "id": "openrouter-glm-free",
        "title": "OpenRouter: z-ai/glm-5.3:free at $0 pricing",
        "category": "ai_api",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 6,
        "value_note": "GLM-5.3 free variant on OpenRouter, still priced $0 at last check",
        "cost": "Free variant; OpenRouter free-tier rate limits apply. Free variants can be withdrawn — check the model page before building on it.",
        "how_to_claim": "Create an OpenRouter API key and call model z-ai/glm-5.3:free.",
        "url": "https://openrouter.ai",
        "expires_at": None,
        "verified_on": "2026-12-18",
        "source": "OpenRouter model pricing, checked in 2026-12-18 welfare report",
    },
    {
        "id": "tencent-tokenhub-new-user",
        "title": "Tencent Cloud TokenHub new-user pack (until Dec 31)",
        "category": "ai_api",
        "regions": ["china"],
        "eligibility": ["new_user"],
        "value_score": 6,
        "value_note": "Language models 1M tokens each, valid 1 year, per Dec 17 check",
        "cost": "New-user pack until Dec 31. Note: international-site docs describe a frozen-balance claim; for the China console, the console display governs — read the claim page before confirming.",
        "how_to_claim": "Open Tencent Cloud TokenHub console as a new user and claim the pack before Dec 31.",
        "url": "https://cloud.tencent.com",
        "expires_at": "2026-12-31T23:59:59+08:00",
        "verified_on": "2026-12-17",
        "source": "Welfare-radar daily check 2026-12-17 (provider console/docs)",
    },
    {
        "id": "workbuddy-hy4-free",
        "title": "WorkBuddy: Hy4 flash limited-time free with daily quota (until Dec 31)",
        "category": "ai_membership",
        "regions": ["china"],
        "eligibility": ["no_card"],
        "value_score": 5,
        "value_note": "Hy4 flash free with a daily quota until Dec 31",
        "cost": "Free within the daily quota until Dec 31.",
        "how_to_claim": "Open WorkBuddy and select Hy4 flash while the limited-free window runs.",
        "url": "",
        "expires_at": "2026-12-31T23:59:59+08:00",
        "verified_on": "2026-12-17",
        "source": "Welfare-radar daily check 2026-12-17",
    },
    {
        "id": "enzonic-free-nodejs",
        "title": "Enzonic free Node.js hosting: 512MB / 100% CPU / 1GB, no card",
        "category": "server",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 6,
        "value_note": "Free Node.js server (US edge nodes exist), one free server per account, queue for free capacity",
        "cost": "Free, no card. Must renew every 7 days (log in / Keep online) or the server stops (data kept). Personal-use proxy/VPN only — public proxies are against the rules.",
        "how_to_claim": "Register at enzonic.com, apply for the free Node.js server, wait in the free-capacity queue, then renew weekly in the panel.",
        "url": "https://enzonic.com",
        "expires_at": None,
        "verified_on": "2026-12-15",
        "source": "Enzonic terms checked 2026-12-06; panel re-checked 2026-12-15",
    },
    {
        "id": "luxor-builder-credits",
        "title": "Luxor: $250 builder credits with a new workspace (Merry Shipmas)",
        "category": "server",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 7,
        "value_note": "$250 in Luxor credits for a new workspace while supplies last, no card or code required",
        "cost": "Credits apply automatically while the offer is active and funds remain; standard rates after credits run out.",
        "how_to_claim": "Create a new Luxor workspace via the Merry Shipmas challenges page link.",
        "url": "https://merryshipmas.com/challenges",
        "expires_at": None,
        "verified_on": "2026-12-18",
        "source": "Merry Shipmas official challenges page, checked 2026-12-18",
    },
    {
        "id": "epic-plateup-free",
        "title": "Epic Games: PlateUp! free to keep (claim by Dec 20 00:00 Beijing)",
        "category": "game_software",
        "regions": ["global"],
        "eligibility": ["no_card"],
        "value_score": 7,
        "value_note": "1-4 player co-op restaurant management game, Simplified Chinese supported, permanently added to your library once claimed",
        "cost": "Free with an Epic account, no card. Regional availability depends on your account store - only confirm checkout if it shows $0.",
        "how_to_claim": "Sign in to Epic Games Store, search PlateUp!, click Get and complete the $0 order before Dec 20 00:00 Beijing time.",
        "url": "https://store.epicgames.com/zh-CN/free-games",
        "expires_at": "2026-12-20T00:00:00+08:00",
        "verified_on": "2026-12-19",
        "source": "Epic free-games page, checked in 2026-12-19 welfare report",
    },
    {
        "id": "localhost-cc-free-subdomain",
        "title": "localhost.cc: free subdomain with free DNS (A/AAAA/CNAME/TXT)",
        "category": "server",
        "regions": ["global"],
        "eligibility": ["no_card", "developer", "new_user"],
        "value_score": 5,
        "value_note": "Registration, yearly renewal and DNS all free; new users get 10 points, enough for one subdomain, 1-year term with free renewal",
        "cost": "Free, but it is a subdomain, not your own top-level domain, and custom NS delegation is not supported yet. Fine for a short service hostname; do not put critical business on it.",
        "how_to_claim": "Register at localhost.cc and claim one subdomain with the new-user points, then set DNS records in its panel.",
        "url": "https://localhost.cc",
        "expires_at": None,
        "verified_on": "2026-12-19",
        "source": "localhost.cc official site, checked in 2026-12-19 welfare report",
    },
    {
        "id": "underpass-free-tier",
        "title": "Underpass free tier: WireGuard mesh, 6 users / 100 devices, no card",
        "category": "server",
        "regions": ["global"],
        "eligibility": ["no_card", "developer"],
        "value_score": 6,
        "value_note": "Tailscale-like WireGuard networking; free tier covers 6 users and 100 devices, commercial use allowed, long-term free",
        "cost": "Free tier, no card. iPhone/Android apps not released yet, so mobile use is limited for now.",
        "how_to_claim": "Register at getunderpass.com and create a network on the free plan.",
        "url": "https://getunderpass.com/pricing",
        "expires_at": None,
        "verified_on": "2026-12-19",
        "source": "Underpass official pricing page, checked in 2026-12-19 welfare report",
    },
]


"""AI Deal Radar core engine — pure stdlib, deterministic, no LLM, no keys.

Pipeline (the "tool execution" judges can verify):
  parse user intent (region / category / eligibility / budget)
  -> filter the verified offer library (expired entries auto-hidden)
  -> score = value x urgency (deadline countdown)
  -> render a claim checklist: how to claim, threshold, cost, deadline.

Bilingual: replies in Chinese if the user writes Chinese, else English.
The agent never invents offers: if nothing verified matches, it says so.
"""



BEIJING = timezone(timedelta(hours=8))

CATEGORY_KEYWORDS = {
    "ai_api": ["api", "token", "模型", "model", "llm", "额度", "free tier", "编程", "code", "coding", "agent"],
    "ai_membership": ["会员", "membership", "订阅", "subscription", "视频", "video", "vids", "chatgpt", "gemini", "claude"],
    "server": ["服务器", "server", "vps", "域名", "domain", "hosting", "托管", "云", "cloud", "credits"],
    "game_software": ["游戏", "game", "epic", "软件", "software", "限免"],
    "phone_payment": ["话费", "手机", "phone", "支付", "payment", "银行", "bank"],
    "product_discount": ["商品", "折扣", "discount", "优惠价", "历史低", "deal", "购物"],
}
REGION_KEYWORDS = {
    "china": ["中国", "国内", "大陆", "china", "chinese", "人民币", "cny", "手机号"],
    "us": ["美国", "us ", "usa", "united states", "美元"],
    "global": ["全球", "global", "海外", "international", "不限地区"],
}
ELIGIBILITY_KEYWORDS = {
    "new_user": ["新用户", "新人", "new user", "没注册"],
    "student": ["学生", "student"],
    "no_card": ["不绑卡", "不要卡", "no card", "without card", "免费", "free", "零成本", "白嫖"],
    "developer": ["开发", "developer", "程序员", "api"],
}


def _contains(text, keywords):
    return any(k in text for k in keywords)


def parse_intent(text):
    t = " " + (text or "").lower() + " "
    categories = [c for c, kw in CATEGORY_KEYWORDS.items() if _contains(t, kw)]
    # "api/token/model" is more specific than generic membership words
    if "ai_api" in categories and "ai_membership" in categories:
        if not _contains(t, ["会员", "membership", "订阅", "video", "视频"]):
            categories.remove("ai_membership")
    regions = [r for r, kw in REGION_KEYWORDS.items() if _contains(t, kw)]
    eligibility = [e for e, kw in ELIGIBILITY_KEYWORDS.items() if _contains(t, kw)]
    urgent_only = _contains(t, ["快过期", "马上截止", "expiring", "urgent", "最后", "deadline"])
    return {
        "categories": categories,
        "regions": regions,
        "eligibility": eligibility,
        "urgent_only": urgent_only,
        "chinese": bool(re.search(r"[\u4e00-\u9fff]", text or "")),
    }


def _expiry(offer):
    raw = offer.get("expires_at")
    if not raw:
        return None
    return datetime.fromisoformat(raw)


def urgency_multiplier(offer, now):
    exp = _expiry(offer)
    if exp is None:
        return 1.0
    days = (exp - now).total_seconds() / 86400
    if days < 0:
        return 0.0  # expired -> hidden
    if days <= 1:
        return 3.0
    if days <= 3:
        return 2.2
    if days <= 7:
        return 1.7
    if days <= 14:
        return 1.35
    return 1.1


def countdown_text(offer, now, chinese):
    exp = _expiry(offer)
    if exp is None:
        return "无公布截止日（限免随时可能结束）" if chinese else "no announced end date (limited-time, can end any time)"
    delta = exp - now
    if delta.total_seconds() < 0:
        return "已过期" if chinese else "expired"
    days, rem = divmod(int(delta.total_seconds()), 86400)
    hours = rem // 3600
    stamp = exp.astimezone(BEIJING).strftime("%Y-%m-%d %H:%M") + " 北京时间"
    if chinese:
        left = f"还剩 {days} 天 {hours} 小时" if days else f"还剩 {hours} 小时"
        return f"{left}（截止 {stamp}）"
    left = f"{days}d {hours}h left" if days else f"{hours}h left"
    return f"{left} (ends {stamp})"


ELIGIBILITY_LABELS = {
    "new_user": ("new user only", "仅限新用户"),
    "student": ("student", "学生"),
    "developer": ("developer", "开发者"),
    "mainland_phone": ("mainland China phone", "需大陆手机号"),
    "real_name": ("real-name verification", "需实名认证"),
    "no_card": ("no card needed", "无需绑卡"),
}


def _cost_short(offer):
    """First clause of the cost note — the part that says if it costs money."""
    cost = (offer.get("cost") or "").strip()
    for sep in (". ", "; "):
        if sep in cost:
            cost = cost.split(sep, 1)[0]
    return cost.rstrip(".").strip()


def top_pick_banner(offer, now, chinese):
    """v2 (peer feedback): make the top result's eligibility + deadline
    impossible to miss before the user starts signing up."""
    labels = []
    for tag in offer.get("eligibility", []):
        en, zh = ELIGIBILITY_LABELS.get(tag, (tag, tag))
        labels.append(zh if chinese else en)
    regions = offer.get("regions", [])
    if regions == ["china"]:
        labels.append("仅限中国大陆" if chinese else "China only")
    elif "global" in regions:
        labels.append("全球可用" if chinese else "global")
    eligibility = " + ".join(labels) if labels else ("无特殊门槛" if chinese else "no special requirements")
    deadline = countdown_text(offer, now, chinese)
    cost = _cost_short(offer)
    if chinese:
        return (f"⚠️ 首选 — 注册前先看清：资格：{eligibility}"
                f" · 截止：{deadline} · 费用：{cost}")
    return (f"⚠️ TOP PICK — check before you sign up: eligibility: {eligibility}"
            f" · deadline: {deadline} · cost: {cost}")


def search(text, now=None, limit=5):
    """Return (intent, ranked_offers). Expired offers are always excluded."""
    now = now or datetime.now(timezone.utc)
    intent = parse_intent(text)
    results = []
    for offer in OFFERS:
        mult = urgency_multiplier(offer, now)
        if mult == 0.0:
            continue
        if intent["categories"] and offer["category"] not in intent["categories"]:
            continue
        if intent["regions"]:
            wanted = set(intent["regions"])
            have = set(offer["regions"])
            if "global" not in have and not (wanted & have):
                continue
            if wanted == {"china"} and have == {"global"}:
                pass  # global offers still usable from China unless stated
        if "no_card" in intent["eligibility"] and "no_card" not in offer["eligibility"]:
            # keep, but flag: some entries cost a token amount (e.g. 0.1 CNY)
            offer = dict(offer, _flag_no_card=True)
        if intent["urgent_only"] and mult < 1.7:
            continue
        score = round(offer["value_score"] * mult, 2)
        results.append((score, offer))
    results.sort(key=lambda x: (-x[0], x[1]["id"]))
    return intent, results[:limit]


def render(text, now=None, limit=5):
    now = now or datetime.now(timezone.utc)
    intent, results = search(text, now=now, limit=limit)
    zh = intent["chinese"]
    if not results:
        if zh:
            return ("我库里现在没有符合条件的已核实优惠——我不会编造。"
                    "你可以换个说法试试：比如「国内 AI API 免费额度」「不绑卡的服务器」「免费 AI 视频」。"
                    "话费/支付和商品折扣类目前没有核实到低门槛条目，所以我不推。")
        return ("I have no verified offer matching that right now — I won't invent one. "
                "Try e.g. 'free AI API credits in China', 'no-card server', or 'free AI video'. "
                "For phone/payment and product discounts I currently have no verified low-threshold entries, so I don't push any.")
    lines = []
    if zh:
        lines.append(f"按价值×紧迫度给你排了 {len(results)} 条已核实优惠（过期条目已自动剔除）：")
    else:
        lines.append(f"Top {len(results)} verified offers for you, ranked by value x urgency (expired ones auto-removed):")
    for i, (score, o) in enumerate(results, 1):
        lines.append("")
        if i == 1:
            lines.append(top_pick_banner(o, now, zh))
        lines.append(f"{i}. {o['title']}  [score {score}]")
        lines.append(f"   {'价值' if zh else 'Value'}: {o['value_note']}")
        lines.append(f"   {'怎么领' if zh else 'How to claim'}: {o['how_to_claim']}")
        lines.append(f"   {'门槛/费用' if zh else 'Threshold / cost'}: {o['cost']}")
        if o.get("_flag_no_card"):
            lines.append("   ⚠️ " + ("这条不是完全零成本，见上面费用说明。" if zh else "Not fully zero-cost — see cost note above."))
        lines.append(f"   {'截止' if zh else 'Deadline'}: {countdown_text(o, now, zh)}")
        if o.get("url"):
            lines.append(f"   {'入口' if zh else 'Link'}: {o['url']}")
        lines.append(f"   {'核实' if zh else 'Verified'}: {o['verified_on']} · {o['source']}")
    lines.append("")
    lines.append("想细化就告诉我：地区（国内/海外）、身份（新用户/学生）、类别（AI API/会员/服务器/游戏）、要不要完全不绑卡。"
                 if zh else
                 "Refine me with: region (China/global), status (new user/student), category (AI API/membership/server/game), and whether it must be no-card.")
    return "\n".join(lines)


HELP_ZH = ("我是 AI 羊毛雷达：只推已核实的免费额度，不编优惠，过期自动剔除。"
           "直接说需求，比如「国内新用户，AI API 免费额度，不绑卡」或「快过期的免费东西」。"
           "我会按价值×紧迫度排序，给你领取清单：怎么领、门槛、要不要花钱、截止倒计时。")
HELP_EN = ("I'm AI Deal Radar: I only surface verified free offers, never invent deals, and auto-drop expired ones. "
           "Tell me what you need, e.g. 'new user in China, free AI API credits, no card' or 'what expires soon?'. "
           "I'll rank by value x urgency and give a claim checklist: how to claim, threshold, cost, deadline countdown.")


def reply(text, now=None):
    t = (text or "").strip()
    low = t.lower()
    if not t or low in ("hi", "hello", "你好", "help", "帮助", "start", "/start"):
        return HELP_ZH if re.search(r"[\u4e00-\u9fff]", t) else HELP_EN
    return render(t, now=now)


# --- Agent Chat Protocol handler (hosted: `agent` is pre-created) ---
protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(
        timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
    try:
        answer = await asyncio.wait_for(
            asyncio.to_thread(reply, msg.text() or ""), timeout=15)
    except Exception as exc:
        ctx.logger.warning(f"radar failed: {exc}")
        answer = "Sorry, my offer index hiccuped. Try: 'free AI API credits in China, no card'."
    await ctx.send(sender, ChatMessage(
        timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
        content=[TextContent(type="text", text=answer)]))


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)
