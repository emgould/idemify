"""Single-user, single-event-loop host with a synthetic calendar."""
import asyncio
from dataclasses import dataclass, replace
from typing import Awaitable, Callable

from idemify import Registry


@dataclass(frozen=True)
class Event:
    title: str
    hour: int
    revision: int = 0


@dataclass(frozen=True)
class Request:
    agent: str
    uri: str
    before: Event
    hour: int

    @property
    def scope(self):
        return self.agent, "reschedule", self.uri

    def prompt(self):
        return (
            f"{self.agent} wants to reschedule {self.before.title} on January 12, 2027 "
            f"from {self.before.hour:02}:00 to {self.hour:02}:00 UTC.\n{self.uri}\n"
            "Choose once for this change or session for future time changes "
            "by this agent to this event until disconnect."
        )


class Calendar:
    def __init__(self):
        definition = Registry.load("registry.json").definition("calendar", "google.com", "event")
        self.events = {}
        self.keys = {}
        for ref, title in [("board", "Quarterly Board Review"), ("team", "Team Planning")]:
            uri = definition.identify({"calendar_id": "work", "event_id": ref})
            self.keys[ref] = uri
            self.events[uri] = Event(title, 10)
        self.grants = set()
        self.epoch = 0

    def revoke(self):
        self.grants.clear()
        self.epoch += 1

    async def execute(self, agent: str, ref: str, action: str, hour: int,
                      ask: Callable[[Request], Awaitable[str]]) -> str:
        # The authenticated host supplies agent. Tools cannot set the principal or URI.
        if agent not in ("Agent A", "Agent B") or ref not in self.keys:
            return "denied"
        uri = self.keys[ref]
        before = self.events[uri]
        if action == "read":
            return f"{before.title} at {before.hour:02}:00 UTC"
        if action != "reschedule" or type(hour) is not int or not 0 <= hour < 24:
            return "denied"
        if before.hour == hour:
            return "unchanged"

        req = Request(agent, uri, before, hour)
        epoch = self.epoch
        decision = "saved"
        if req.scope not in self.grants:
            try:
                decision = await asyncio.wait_for(ask(req), timeout=60)
            except Exception:
                # Unsupported elicitation, timeout or transport failure. Never retry a write.
                return "denied"
            if decision not in ("once", "session"):
                return "denied"

        # No await between revalidation and the synthetic write. A real provider
        # needs its own permission check and a conditional write against this revision.
        if self.epoch != epoch or self.events.get(uri) != before:
            return "stale"
        self.events[uri] = replace(before, hour=req.hour, revision=before.revision + 1)
        if decision == "session":
            self.grants.add(req.scope)
        return f"moved to {req.hour:02}:00 UTC ({decision})"
