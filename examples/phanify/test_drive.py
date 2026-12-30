import asyncio
import json
import os
import secrets
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock, patch

from drive import Client, ClientSession, CpsError, Registry, StdioServerParameters, coordinate, resource, stdio_client
from idemify_cps import retry_key

ROOT = Path(__file__).resolve().parents[2]
ARGS = ("Fixture", "abc", "demo.txt")
KEY = "idemify:file/google.com/items/abc"


class Drive(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry = Registry.load(ROOT / "registry.json")
        self.cps = Mock()
        self.calls = []

    async def respond(self, session, name, **args):
        self.calls.append(name)
        return {
            "list_agents": {"agents": [{"name": "Fixture"}]},
            "create_conversation": {"conversation_id": "chat"},
            "send_message": {"status": "pending"},
            "poll_message": {"status": "failed"},
            "close_conversation": {},
        }[name]

    async def test_conflict_and_unavailable(self):
        for failure in (CpsError(409, {"code": "conflict"}), TimeoutError()):
            self.calls.clear()
            self.cps.acquire.side_effect = failure
            with patch("drive.call", self.respond), self.assertRaises(type(failure)):
                await coordinate(None, self.cps, self.registry, *ARGS)
            self.assertEqual(self.calls, ["list_agents"])
            self.cps.release.assert_not_called()

    async def test_unknown_turn(self):
        with patch("drive.call", self.respond), self.assertRaises(RuntimeError):
            await coordinate(None, self.cps, self.registry, *ARGS)
        self.assertEqual(self.calls, ["list_agents", "create_conversation", "send_message",
                                      "poll_message", "close_conversation"])
        self.cps.release.assert_not_called()

    async def test_approval_wait(self):
        replies = iter([{"status": "pending", "waiting_for_browser": True}] * 2
                       + [{"status": "completed", "output": {"result": "done"}}])

        async def respond(session, name, **args):
            if name in ("send_message", "poll_message"):
                return next(replies)
            return await self.respond(session, name, **args)

        with patch("drive.call", respond), patch("drive.asyncio.sleep") as pause:
            result = await coordinate(None, self.cps, self.registry, *ARGS)
        self.assertEqual(result, "done")
        self.assertEqual(pause.await_count, 2)
        self.cps.release.assert_called_once()

    async def test_input(self):
        self.assertEqual(resource(self.registry, "abc", "demo.txt"), KEY)
        with self.assertRaises(ValueError):
            await coordinate(None, self.cps, self.registry, "Fixture", "../abc", "demo.txt")
        with patch("drive.call", self.respond), self.assertRaises(ValueError):
            await coordinate(None, self.cps, self.registry, "Unknown", "abc", "demo.txt")
        self.cps.acquire.assert_not_called()

    async def stdio(self, cps):
        params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("fixture.py"))])
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                result = await asyncio.wait_for(coordinate(session, cps, self.registry, *ARGS), 20)
                self.assertEqual(result, "fixture done")

    async def test_stdio(self):
        await self.stdio(self.cps)
        self.cps.release.assert_called_once()
        self.assertEqual(self.cps.acquire.call_args.args[0], KEY)

    @unittest.skipUnless(os.getenv("RUN_CPS_SERVER") == "1", "requires built CPS example")
    async def test_live_contention(self):
        ns, token = str(uuid.uuid4()), secrets.token_hex(32)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        server = subprocess.Popen([ROOT / "examples/cps-server/target/debug/idemify-cps-example"],
            env=dict(os.environ, CPS_DB=str(Path(tmp.name) / "db"), CPS_BIND="127.0.0.1:0",
                     CPS_NAMESPACES=json.dumps({ns: token})), stdout=subprocess.PIPE, text=True)
        try:
            url = "http://" + server.stdout.readline().strip().split()[-1]
            client, rival = Client(url, ns, token), Client(url, ns, token)
            held = rival.acquire(KEY, 30, retry_key())
            with patch("drive.call", self.respond), self.assertRaises(CpsError) as err:
                await coordinate(None, client, self.registry, *ARGS)
            self.assertEqual(err.exception.status, 409)
            self.assertEqual(self.calls, ["list_agents"])
            rival.release(held, retry_key())
            import drive
            original = drive.call

            async def observe(session, name, **kwargs):
                if name in ("send_message", "poll_message"):
                    with self.assertRaises(CpsError) as conflict:
                        await asyncio.to_thread(rival.acquire, KEY, 30, retry_key())
                    self.assertEqual(conflict.exception.status, 409)
                return await original(session, name, **kwargs)

            with patch("drive.call", observe):
                await self.stdio(client)
            self.assertEqual(rival.inspect(KEY)["records"], [])
            rival.release(rival.acquire(KEY, 30, retry_key()), retry_key())
        finally:
            server.kill()
            server.wait()
            server.stdout.close()


if __name__ == "__main__":
    unittest.main()
