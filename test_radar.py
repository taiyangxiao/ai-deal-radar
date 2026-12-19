"""Offline smoke tests: python test_radar.py (no keys, no network)."""
from datetime import datetime, timezone

import radar
from offers import OFFERS

NOW = datetime(2026, 12, 19, 4, 0, tzinfo=timezone.utc)  # Dec 19 12:00 Beijing


def check(name, cond):
    print(("PASS" if cond else "FAIL"), name)
    assert cond, name


# 1. Library sanity: every entry has source + verified date
check("all offers sourced", all(o["source"] and o["verified_on"] for o in OFFERS))
check("library size >= 10", len(OFFERS) >= 10)

# 2. Chinese China + AI API query returns SCNet near the top, with checklist fields
out = radar.reply("国内新用户，AI API 免费额度", now=NOW)
check("zh china api hits SCNet", "SCNet" in out)
check("checklist fields", "怎么领" in out and "截止" in out and "核实" in out)
check("countdown present", "还剩" in out)

# 3. English no-card server query
out = radar.reply("free server hosting, no card", now=NOW)
check("en server hits Enzonic/Luxor", "Enzonic" in out or "Luxor" in out)

# 4. Expired offers are hidden (simulate after Dec 31)
later = datetime(2027, 1, 5, tzinfo=timezone.utc)
out = radar.reply("国内 AI API 免费额度", now=later)
check("expired SCNet hidden", "SCNet" not in out)
check("expired ScaleDown hidden", "ScaleDown" not in out)

# 5. Unknown category -> honest empty, no invented deal
out = radar.reply("话费支付优惠", now=NOW)
check("phone/payment honest empty", "没有" in out)

# 6. Help / greeting
check("help en", "AI Deal Radar" in radar.reply("hi", now=NOW))
check("help zh", "羊毛雷达" in radar.reply("你好", now=NOW))

# 7. Ranking: urgency boosts soon-expiring high value
intent, results = radar.search("AI API 免费", now=NOW)
check("ranked results non-empty", len(results) > 0)
check("scores descending", all(results[i][0] >= results[i + 1][0] for i in range(len(results) - 1)))

# 8. Vids membership query
out = radar.reply("免费 AI 视频会员", now=NOW)
check("vids hit", "Vids" in out)

# 9. v2 peer-feedback banner: top pick eligibility + deadline impossible to miss
out = radar.reply("new user in China, free AI API credits, no card", now=NOW)
check("en top-pick banner", "⚠️ TOP PICK — check before you sign up: eligibility:" in out)
check("en banner has deadline+cost", "· deadline:" in out and "· cost:" in out)
check("banner only once", out.count("TOP PICK") == 1)
check("banner above item 1", out.index("TOP PICK") < out.index("\n1. "))
out = radar.reply("快过期的免费东西", now=NOW)
check("zh top-pick banner", "⚠️ 首选 — 注册前先看清：资格：" in out)
check("zh banner has deadline+cost", "· 截止：" in out and "· 费用：" in out)
check("zh banner only once", out.count("首选") == 1)

print("\nALL TESTS PASSED")
