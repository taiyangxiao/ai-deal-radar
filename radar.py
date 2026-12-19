"""AI Deal Radar core engine — pure stdlib, deterministic, no LLM, no keys.

Pipeline (the "tool execution" judges can verify):
  parse user intent (region / category / eligibility / budget)
  -> filter the verified offer library (expired entries auto-hidden)
  -> score = value x urgency (deadline countdown)
  -> render a claim checklist: how to claim, threshold, cost, deadline.

Bilingual: replies in Chinese if the user writes Chinese, else English.
The agent never invents offers: if nothing verified matches, it says so.
"""

import re
from datetime import datetime, timezone, timedelta

try:
    from offers import OFFERS
except ImportError:  # when bundled into the hosted single file
    OFFERS = globals().get("OFFERS", [])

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
