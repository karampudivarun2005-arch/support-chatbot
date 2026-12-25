import json
import tempfile
import threading
import unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from chatbot import ChatStore, KnowledgeBase
from app import make_handler

class RetrievalTests(unittest.TestCase):
    def setUp(self): self.kb=KnowledgeBase()
    def test_refund(self): self.assertEqual(self.kb.search("Can I request a refund?")["id"],"BILL-01")
    def test_password(self): self.assertEqual(self.kb.search("I forgot my password")["id"],"ACC-01")
    def test_invoice(self): self.assertEqual(self.kb.search("Download invoice receipt")["id"],"BILL-02")
    def test_export(self): self.assertEqual(self.kb.search("Export reports as CSV")["id"],"PROD-01")
    def test_unknown(self): self.assertIsNone(self.kb.search("How tall is Mount Everest?"))
    def test_empty(self): self.assertIsNone(self.kb.search("How can I?"))

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=ChatStore(Path(self.tmp.name)/"test.db")
        self.server=ThreadingHTTPServer(("127.0.0.1",0),make_handler(self.store))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"
        self.sid="a"*32
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.tmp.cleanup()
    def request(self,path,data=None,sid=None):
        headers={"Content-Type":"application/json","X-Session-ID":self.sid if sid is None else sid}
        req=Request(self.base+path,headers=headers,data=json.dumps(data).encode() if data is not None else None)
        with urlopen(req,timeout=3) as r:return json.loads(r.read())
    def test_ui(self):
        with urlopen(self.base+"/",timeout=3) as r:self.assertIn(b"ExampleDesk",r.read())
    def test_health(self):self.assertEqual(self.request("/api/health"),{"status":"ok"})
    def test_chat_history_analytics_and_isolation(self):
        result=self.request("/api/chat",{"message":"Forgot my password"})
        self.assertEqual(result["source"],"ACC-01")
        unknown=self.request("/api/chat",{"message":"mount everest height"})
        self.assertIsNone(unknown["source"])
        self.assertEqual(len(self.request("/api/history")),4)
        totals=self.request("/api/analytics")
        self.assertEqual((totals["total"],totals["matched"],totals["match_rate"]),(2,1,50.0))
        self.assertEqual(self.request("/api/history",sid="b"*32),[])
        self.assertEqual(self.request("/api/analytics",sid="b"*32)["total"],0)
    def test_invalid_message(self):
        with self.assertRaises(HTTPError) as error:self.request("/api/chat",{"message":""})
        self.assertEqual(error.exception.code,400)
    def test_invalid_session(self):
        with self.assertRaises(HTTPError) as error:self.request("/api/history",sid="bad")
        self.assertEqual(error.exception.code,400)
    def test_no_path_traversal(self):
        with self.assertRaises(HTTPError) as error:urlopen(self.base+"/data/knowledge.json",timeout=3)
        self.assertEqual(error.exception.code,404)

if __name__=="__main__":unittest.main()
