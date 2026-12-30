"""Single trusted agent and sending account. No network or mail transport."""
import asyncio
import re
from dataclasses import dataclass

from idemify import Registry

# Deliberately small ASCII subset for a synthetic connector, not a general parser.
ADDRESS = re.compile(
    r"[A-Za-z0-9_+-]+(?:\.[A-Za-z0-9_+-]+)*@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}"
)


@dataclass(frozen=True)
class Draft:
    to: tuple[str, ...]
    cc: tuple[str, ...] = ()
    bcc: tuple[str, ...] = ()
    subject: str = "Project update"
    body: str = "The review is scheduled for Friday."


class MailHost:
    def __init__(self, enabled, outside):
        self.recipient = Registry.load("registry.json").definition("mail", None, "recipient")
        self.outbox = []
        self.configure(enabled, outside)

    def key(self, address):
        if not isinstance(address, str) or len(address) > 254 or not ADDRESS.fullmatch(address):
            raise ValueError("Unsupported address")
        local, domain = address.split("@")
        if len(local) > 64:
            raise ValueError("Unsupported local part")
        return self.recipient.identify({"address": local + "@" + domain.lower()})

    def configure(self, enabled, outside):
        if outside not in ("ask", "reject"):
            raise ValueError("Unknown policy")
        # Replacing this object also invalidates every outstanding prompt.
        self.policy = (frozenset(self.key(a) for a in enabled), outside)

    async def send(self, draft, ask):
        policy = self.policy
        allowed, outside = policy
        fields = (("To", draft.to), ("Cc", draft.cc), ("Bcc", draft.bcc))
        if any(type(group) is not tuple for _, group in fields):
            return "blocked"
        try:
            envelope = [(role, addr, self.key(addr)) for role, group in fields for addr in group]
        except ValueError:
            return "blocked"
        if not envelope:
            return "blocked"
        if any(key not in allowed for _, _, key in envelope):
            if outside == "reject":
                return "blocked"
            # Trusted UI sees the complete draft, including hidden recipients.
            lines = ["Agent A · work account · Allow this exact email once?"]
            for role, address, key in envelope:
                status = "allowed" if key in allowed else "not listed"
                lines.append(f"{role}: {address} ({status})")
            lines.extend([f"Subject: {draft.subject}", f"Body: {draft.body}"])
            try:
                if await asyncio.wait_for(ask("\n".join(lines)), 60) is not True:
                    return "declined"
            except Exception:
                return "blocked"
        if self.policy is not policy:
            return "stale"
        # One atomic simulated dispatch of the same immutable draft. No partial sends.
        self.outbox.append(draft)
        return "simulated send"
