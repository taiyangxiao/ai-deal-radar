"""AI Deal Radar — uAgents + Agent Chat Protocol (ACP) agent for ASI:One.

Local / mailbox mode:
  cp .env.example .env   # set a private, stable AGENT_SEED (never commit it)
  pip install -r requirements.txt
  python agent.py --local-test "国内新用户，AI API 免费额度，不绑卡"
  python agent.py        # then connect Mailbox in the Agent Inspector

No LLM and no API key are required: replies come from the deterministic
radar engine (filter -> value x urgency rank -> claim checklist), so the
agent answers in well under the 15s SLA and never hallucinates an offer.
"""

import asyncio
import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

from dotenv import load_dotenv

import radar

load_dotenv()

AGENT_NAME = os.getenv("AGENT_NAME", "ai-deal-radar")
AGENT_SEED = os.getenv("AGENT_SEED", "")
AGENT_PORT = int(os.getenv("AGENT_PORT", "8001"))
AGENT_MAILBOX = os.getenv("AGENT_MAILBOX", "true").lower() == "true"
SLA_SECONDS = float(os.getenv("AGENT_SLA_SECONDS", "15"))


def run_specialist_task(text: str) -> str:
    """The real work: verified-offer search + ranking + claim checklist."""
    return radar.reply(text)


def local_test(text: str) -> int:
    print(run_specialist_task(text))
    return 0


def main() -> int:
    if "--local-test" in sys.argv:
        idx = sys.argv.index("--local-test")
        text = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "free AI API credits, no card"
        return local_test(text)
    if "--address" in sys.argv:
        # Print the deterministic agent1q... address for this seed.
        from uagents.crypto import Identity
        seed = AGENT_SEED or "ai-deal-radar-dev-seed-change-me"
        print(Identity.from_seed(seed, 0).address)
        return 0

    from uagents import Agent, Context, Protocol
    from uagents_core.contrib.protocols.chat import (
        ChatAcknowledgement,
        ChatMessage,
        TextContent,
        chat_protocol_spec,
    )

    if not AGENT_SEED:
        print("WARNING: AGENT_SEED not set — address will change every restart. "
              "Set a private stable seed in .env before registering on Agentverse.")
    agent = Agent(
        name=AGENT_NAME,
        seed=AGENT_SEED or None,
        port=AGENT_PORT,
        mailbox=AGENT_MAILBOX,
        publish_agent_details=True,
    )
    protocol = Protocol(spec=chat_protocol_spec)

    @protocol.on_message(ChatMessage)
    async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
        # Immediate acknowledgement (hackathon SLA requirement).
        await ctx.send(sender, ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
        text = msg.text() or ""
        try:
            answer = await asyncio.wait_for(
                asyncio.to_thread(run_specialist_task, text), timeout=SLA_SECONDS)
        except Exception as exc:  # clean fallback, never hang silently
            ctx.logger.warning(f"radar failed: {exc}")
            answer = ("Sorry, my offer index hiccuped. Try again, e.g. "
                      "'free AI API credits in China, no card'.")
        await ctx.send(sender, ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=answer)],
        ))

    @protocol.on_message(ChatAcknowledgement)
    async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    agent.include(protocol, publish_manifest=True)
    print(f"{AGENT_NAME} address: {agent.address}")
    print(f"Agentverse profile: https://agentverse.ai/agents/details/{agent.address}/profile")
    agent.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
