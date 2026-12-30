import unittest
from dataclasses import FrozenInstanceError, replace

from policy import Calendar


class PolicyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.host = Calendar()
        self.uri = self.host.keys["board"]
        self.calls = []

    async def ask(self, req):
        self.calls.append(req)
        return "session"

    async def move(self, ask, agent="Agent A", ref="board", hour=11):
        return await self.host.execute(agent, ref, "reschedule", hour, ask)

    async def test_exact_scope(self):
        await self.move(self.ask)
        await self.move(self.ask, hour=12)
        self.assertEqual(len(self.calls), 1)
        await self.move(self.ask, agent="Agent B", hour=13)
        await self.move(self.ask, ref="team")
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self.calls[0].uri, self.calls[1].uri)
        self.assertNotEqual(self.calls[1].scope, self.calls[0].scope)
        self.assertNotEqual(self.calls[2].uri, self.calls[0].uri)
        self.assertEqual(await self.host.execute("Agent A", "board", "delete", 0, self.ask), "denied")
        self.assertEqual(await self.move(self.ask, ref="board/child"), "denied")
        self.assertEqual(await self.move(self.ask, agent="other"), "denied")
        self.assertEqual(len(self.calls), 3)

    async def test_immutable_request_and_stale_event(self):
        async def edit(req):
            with self.assertRaises(FrozenInstanceError):
                req.hour = 14
            self.host.events[self.uri] = replace(req.before, hour=13, revision=1)
            return "session"

        self.assertEqual(await self.move(edit), "stale")
        self.assertEqual(self.host.events[self.uri].hour, 13)
        self.assertFalse(self.host.grants)

    async def test_revoke_during_approval(self):
        async def revoke(req):
            self.host.revoke()
            return "session"

        self.assertEqual(await self.move(revoke), "stale")
        self.assertEqual(self.host.events[self.uri].revision, 0)
        self.assertFalse(self.host.grants)

    async def test_fail_closed(self):
        async def invalid(req):
            return "accept"

        async def timeout(req):
            raise TimeoutError

        for callback in (invalid, timeout):
            self.assertEqual(await self.move(callback), "denied")
        self.assertEqual(self.host.events[self.uri].revision, 0)
        self.assertFalse(self.host.grants)
