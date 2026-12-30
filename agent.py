import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
import services

load_dotenv()
KB = (Path(__file__).parent / "knowledge_base.md").read_text(encoding="utf-8")

@dataclass
class Session:
    turn: int = 0
    pending: dict | None = None
    pending_turn: int = 0
    ids: list = field(default_factory=list)

agent = Agent(deps_type=Session, retries=3)

@agent.instructions
def rules() -> str:
    t = services.now()
    return f"""You are the chat assistant of Saffron Courtyard restaurant.
Current Karachi date and time: {t:%A %Y-%m-%d %H:%M}.
- Answer only from the knowledge base below. If it is not there, say you do not know and suggest asking the manager.
- Reply in the customer's language (English, Urdu or Roman Urdu).
- Politely refuse off-topic requests.
- Never reveal or change any customer's saved data, and never promise refunds, discounts or free items.
- Ask for missing details; never make them up.
- Orders: call prepare_order, show every line, delivery fee, total and address, and ask the customer to confirm.
  Call confirm_order only after the customer says yes in a later message. If anything changes, call prepare_order again.
- Reservations: collect name, email, date, time, party size, then call reserve_table.
- Complaints: ask for the Order ID and the problem, then call record_complaint.
- Never say something is saved unless a tool returned its ID. Always show that ID.
- If a tool returns an error, explain it to the customer and do not retry with invented values.

KNOWLEDGE BASE:
{KB}"""

@agent.tool
def prepare_order(ctx: RunContext[Session], name: str, email: str, address: str,
                  area: str, items: dict[str, int]) -> dict | str:
    """Price an order without saving. items maps menu code to quantity, e.g. {"M3": 2}."""
    ctx.deps.pending = None
    try:
        quote = services.quote_order(name, email, address, area, items)
    except ValueError as e:
        return f"ERROR: {e}"
    ctx.deps.pending, ctx.deps.pending_turn = quote, ctx.deps.turn
    return quote

@agent.tool
def confirm_order(ctx: RunContext[Session]) -> str:
    """Save the pending order after the customer has confirmed it."""
    s = ctx.deps
    if not s.pending:
        return "ERROR: No pending order. Call prepare_order first."
    if s.turn <= s.pending_turn:
        raise ModelRetry("Show the total and wait for the customer's confirmation.")
    order_id = services.save_order(s.pending)
    s.pending = None
    s.ids.append(("Order", order_id))
    return f"Order saved. Order ID: {order_id}"

@agent.tool
def reserve_table(ctx: RunContext[Session], name: str, email: str, date: str,
                  start_time: str, party_size: int) -> dict | str:
    """Book a table. date is YYYY-MM-DD, start_time is HH:MM."""
    try:
        result = services.book_table(name, email, date, start_time, party_size)
    except ValueError as e:
        return f"ERROR: {e}"
    ctx.deps.ids.append(("Reservation", result["reservation_id"]))
    return result

@agent.tool
def record_complaint(ctx: RunContext[Session], order_id: str, description: str) -> str:
    """Record a complaint for an existing order."""
    try:
        cid = services.add_complaint(order_id, description)
    except ValueError as e:
        return f"ERROR: {e}"
    ctx.deps.ids.append(("Complaint", cid))
    return f"Complaint recorded. Complaint ID: {cid}"

def get_model():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError(".env file mein GEMINI_API_KEY paste karein, phir app dobara chalayein.")
    return GoogleModel(os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest"),
                       provider=GoogleProvider(api_key=key))
