import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import AsyncMock

from mail_policy import Draft, MailHost


class MailTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.host = MailHost(["alex@example.org", "sam@example.org"], "ask")
        self.ask = AsyncMock(return_value=True)
        self.mixed = Draft(("alex@example.org",), ("sam@example.org",), ("lee@example.net",))

    async def test_listed(self):
        self.assertEqual(self.host.key("alex@EXAMPLE.ORG"), "idemify:mail/recipients/alex%40example.org")
        draft = Draft(("alex@EXAMPLE.ORG",), (), ("sam@example.org",))
        await self.host.send(draft, self.ask)
        self.assertEqual(self.host.outbox, [draft])
        self.ask.assert_not_awaited()

    async def test_no_partial_send_or_implicit_aliases(self):
        self.host.configure(["alex@example.org"], "reject")
        for bad in ("Alex@example.org", "alex+tag@example.org", "a.lex@example.org",
                    "alex@example.org.evil", "lee@example.net"):
            for msg in (Draft((bad,)), Draft(("alex@example.org",), (bad,)),
                        Draft(("alex@example.org",), (), (bad,))):
                self.assertEqual(await self.host.send(msg, self.ask), "blocked")
        self.assertFalse(self.host.outbox)
        self.ask.assert_not_awaited()

    async def test_empty_and_invalid(self):
        for dest in [(), ("x",), ("A <alex@example.org>",), ("a@b.co\r\nBcc: x@y.co",),
                     ("alex@example.org,lee@example.net",), ("a..b@example.org",)]:
            self.assertEqual(await self.host.send(Draft(dest), self.ask), "blocked")
        self.ask.assert_not_awaited()
        self.assertFalse(self.host.outbox)

    async def test_exact_draft_only(self):
        self.ask.side_effect = [True, False, "yes", TimeoutError()]
        for _ in range(4):
            await self.host.send(self.mixed, self.ask)
        self.assertEqual(self.ask.await_count, 4)
        self.assertEqual(self.host.outbox, [self.mixed])
        self.assertIs(self.host.outbox[0], self.mixed)
        with self.assertRaises(FrozenInstanceError):
            self.mixed.bcc = ()

    async def test_policy_change_cancels_approval(self):
        async def update(message):
            self.host.configure([], "reject")
            return True

        self.assertEqual(await self.host.send(self.mixed, update), "stale")
        self.assertFalse(self.host.outbox)
