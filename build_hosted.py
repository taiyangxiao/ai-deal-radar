"""Bundle offers.py + radar.py + ACP handler into one hosted_agent.py file.

Paste the generated hosted_agent.py into an Agentverse Hosted Agent editor.
In the hosted environment `agent` is pre-created by the platform, so the
bundle must NOT create Agent() or call agent.run().
Run: python build_hosted.py
"""

HEADER = '''"""AI Deal Radar — Agentverse Hosted Agent (single file, paste into editor).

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

'''

FOOTER = '''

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
'''


def strip_imports(src: str, drop_prefixes) -> str:
    lines = []
    for line in src.splitlines():
        if any(line.startswith(p) for p in drop_prefixes):
            continue
        lines.append(line)
    return "\n".join(lines).strip() + "\n"


def main():
    offers = open("offers.py", encoding="utf-8").read()
    radar_src = open("radar.py", encoding="utf-8").read()
    radar_body = strip_imports(radar_src, (
        "import re", "from datetime", "try:", "except ImportError",
        "    from offers", "    OFFERS =",
    ))
    out = HEADER + offers.strip() + "\n\n\n" + radar_body + FOOTER
    open("hosted_agent.py", "w", encoding="utf-8").write(out)
    print(f"hosted_agent.py written ({len(out)} bytes)")


if __name__ == "__main__":
    main()
