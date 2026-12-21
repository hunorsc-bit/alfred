"""num_ctx: a helyi modell kontextusablaka mindig beállítva megy az Ollamának (B32)."""

import http.server
import json
import threading
import unittest

from alfred.llm import DEFAULT_NUM_CTX, NUM_CTX_MAX, NUM_CTX_MIN, OllamaLLM, num_ctx_from_env


class _Echo(http.server.BaseHTTPRequestHandler):
    bodies = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        _Echo.bodies.append(json.loads(self.rfile.read(n)))
        self.send_response(200); self.end_headers()
        self.wfile.write((json.dumps({"message": {"content": "ok"}, "done": True}) + "\n").encode())


class NumCtxEnvTests(unittest.TestCase):
    def test_default_when_missing_or_invalid(self):
        self.assertEqual(num_ctx_from_env({}), DEFAULT_NUM_CTX)
        self.assertEqual(num_ctx_from_env({"ALFRED_NUM_CTX": ""}), DEFAULT_NUM_CTX)
        self.assertEqual(num_ctx_from_env({"ALFRED_NUM_CTX": "sok"}), DEFAULT_NUM_CTX)

    def test_value_and_clamping(self):
        self.assertEqual(num_ctx_from_env({"ALFRED_NUM_CTX": " 16384 "}), 16384)
        self.assertEqual(num_ctx_from_env({"ALFRED_NUM_CTX": "512"}), NUM_CTX_MIN)
        self.assertEqual(num_ctx_from_env({"ALFRED_NUM_CTX": "1000000"}), NUM_CTX_MAX)


class NumCtxRequestTests(unittest.TestCase):
    def setUp(self):
        _Echo.bodies.clear()
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Echo)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.host = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown()

    def test_chat_sends_num_ctx_in_every_mode(self):
        llm = OllamaLLM(model="t", host=self.host, num_ctx=12288)
        self.assertEqual(llm.chat([{"role": "user", "content": "x"}]), "ok")
        llm.chat([{"role": "user", "content": "x"}], json_mode=True, max_tokens=8)
        self.assertEqual([b["options"]["num_ctx"] for b in _Echo.bodies], [12288, 12288])
        self.assertEqual(_Echo.bodies[1]["options"]["num_predict"], 8)

    def test_default_used_without_argument(self):
        llm = OllamaLLM(model="t", host=self.host)
        self.assertGreaterEqual(llm.num_ctx, NUM_CTX_MIN)
        self.assertLessEqual(llm.num_ctx, NUM_CTX_MAX)


if __name__ == "__main__":
    unittest.main()
