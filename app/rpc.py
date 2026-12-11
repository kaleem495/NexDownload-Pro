import json
import urllib.request
import urllib.error

class Aria2RPC:
    def __init__(self, port=6800, secret=""):
        self.url = f"http://127.0.0.1:{port}/jsonrpc"
        self.secret = secret

    def call(self, method, params=None):
        params = params or []
        payload = {"jsonrpc":"2.0", "id":"nexdownload", "method":method,
                   "params": (["token:" + self.secret] if self.secret else []) + params}
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type":"application/json"}
        )
        with urllib.request.urlopen(req, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
        if "error" in data:
            raise RuntimeError(data["error"].get("message", "aria2 RPC error"))
        return data.get("result")

    def add_uri(self, uri, directory=None, filename=None, connections=8):
        opts = {"split": str(connections), "max-connection-per-server": str(connections),
                "continue":"true", "auto-file-renaming":"true"}
        if directory: opts["dir"] = directory
        if filename: opts["out"] = filename
        return self.call("aria2.addUri", [[uri], opts])

    def active(self):
        return self.call("aria2.tellActive", [["gid","status","totalLength","completedLength",
            "downloadSpeed","files","errorMessage"]])

    def waiting(self):
        return self.call("aria2.tellWaiting", [0, 100, ["gid","status","totalLength",
            "completedLength","downloadSpeed","files","errorMessage"]])

    def stopped(self):
        return self.call("aria2.tellStopped", [0, 100, ["gid","status","totalLength",
            "completedLength","downloadSpeed","files","errorMessage"]])

    def pause(self, gid): return self.call("aria2.pause", [gid])
    def resume(self, gid): return self.call("aria2.unpause", [gid])
    def remove(self, gid): return self.call("aria2.remove", [gid])
    def remove_result(self, gid): return self.call("aria2.removeDownloadResult", [gid])
    def global_stat(self): return self.call("aria2.getGlobalStat")
