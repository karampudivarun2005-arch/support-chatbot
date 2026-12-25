"""ExampleDesk local-only HTTP application. Run python app.py."""
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from chatbot import ChatStore

ROOT=Path(__file__).resolve().parent
SESSION=re.compile(r"^[a-f0-9]{32}$")

def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, code, body, content_type):
            self.send_response(code)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def json_response(self, code, obj):
            self.send_bytes(code,json.dumps(obj).encode(),"application/json; charset=utf-8")
        def session(self):
            value=self.headers.get("X-Session-ID","")
            if not SESSION.fullmatch(value):
                self.json_response(400,{"error":"Missing or invalid session ID."})
                return None
            return value
        def do_GET(self):
            path=urlsplit(self.path).path
            static={"/":("index.html","text/html"),"/style.css":("style.css","text/css"),"/app.js":("app.js","application/javascript")}
            if path in static:
                filename,kind=static[path]
                return self.send_bytes(200,(ROOT/"static"/filename).read_bytes(),kind+"; charset=utf-8")
            if path=="/api/health":
                return self.json_response(200,{"status":"ok"})
            if path in ("/api/history","/api/analytics"):
                session=self.session()
                if session:
                    self.json_response(200,store.history(session) if path=="/api/history" else store.analytics(session))
                return
            self.json_response(404,{"error":"Not found."})
        def do_POST(self):
            path=urlsplit(self.path).path
            if path!="/api/chat":
                return self.json_response(404,{"error":"Not found."})
            session=self.session()
            if not session:return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if size<=0 or size>8192: raise ValueError("Invalid request length.")
                body=json.loads(self.rfile.read(size))
                if not isinstance(body,dict):raise ValueError("Expected a JSON object.")
                result=store.chat(session,body.get("message"))
            except (ValueError,UnicodeError) as error:
                return self.json_response(400,{"error":str(error)})
            self.json_response(200,result)
    return Handler

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--db",default=str(ROOT/"chat.db"))
    args=parser.parse_args()
    server=ThreadingHTTPServer(("127.0.0.1",args.port),make_handler(ChatStore(args.db)))
    print(f"ExampleDesk: http://127.0.0.1:{server.server_port}",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
