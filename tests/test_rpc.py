import json
import unittest
from unittest.mock import patch
from app.rpc import Aria2RPC

class FakeResponse:
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self):
        return json.dumps({"jsonrpc":"2.0","id":"nexdownload","result":"gid-123"}).encode()

class RPCTests(unittest.TestCase):
    @patch("urllib.request.urlopen", return_value=FakeResponse())
    def test_add_uri_uses_auth_and_multi_connection_options(self, mocked):
        rpc = Aria2RPC(secret="secret")
        gid = rpc.add_uri("https://example.org/archive.zip", "C:/Downloads", connections=16)
        self.assertEqual(gid, "gid-123")
        request = mocked.call_args.args[0]
        body = json.loads(request.data.decode())
        self.assertEqual(body["method"], "aria2.addUri")
        self.assertEqual(body["params"][0], "token:secret")
        self.assertEqual(body["params"][2]["split"], "16")

if __name__ == "__main__":
    unittest.main()
