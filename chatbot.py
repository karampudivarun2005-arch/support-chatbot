"""Knowledge base retrieval and SQLite-backed chat. No external model or service."""
import collections
import json
import math
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOP = set("a an the is are was were to of in on for can i how do my me what it you your please and with from this that want".split())
ALIASES = {"forgotten":"forgot", "invoices":"invoice", "receipts":"receipt", "refunds":"refund", "reports":"report", "passwords":"password", "teammates":"teammate", "members":"member", "logging":"login", "log":"login", "signing":"sign", "authentication":"authenticator", "reimbursements":"reimburse"}

def tokenize(text):
    return [ALIASES.get(w,w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

class KnowledgeBase:
    """Rank articles using BM25; return evidence only when relevant."""
    def __init__(self, path=ROOT/"data"/"knowledge.json"):
        self.articles = json.loads(Path(path).read_text())
        self.tokens = [tokenize((a["title"]+" ")*2+a["keywords"]+" "+a["answer"]) for a in self.articles]
        self.avgdl = sum(map(len,self.tokens))/len(self.tokens)
        self.df = collections.Counter(word for doc in self.tokens for word in set(doc))

    def search(self, message):
        terms = set(tokenize(message))
        ranked=[]
        for article, doc in zip(self.articles,self.tokens):
            freq=collections.Counter(doc)
            score=0.0
            for t in terms:
                if not freq[t]:
                    continue
                idf=math.log(1+(len(self.tokens)-self.df[t]+0.5)/(self.df[t]+0.5))
                score += idf*(freq[t]*2.2)/(freq[t]+1.2*(0.25+0.75*len(doc)/self.avgdl))
            if score:
                ranked.append((score,article))
        ranked.sort(key=lambda x:x[0],reverse=True)
        if not ranked or ranked[0][0]<1.25:
            return None
        best_score,best=ranked[0]
        # Short, highly ambiguous questions should not be confidently answered.
        if len(ranked)>1 and len(terms)<=2 and ranked[1][0] >= 0.94*best_score:
            return None
        return best

class ChatStore:
    def __init__(self, db, kb=None):
        self.db=str(db)
        self.kb=kb or KnowledgeBase()
        with self.connect() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY, session TEXT NOT NULL, role TEXT NOT NULL,
                text TEXT NOT NULL, source TEXT, category TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS ix_session ON messages(session,id);
            """)

    def connect(self):
        conn=sqlite3.connect(self.db)
        conn.row_factory=sqlite3.Row
        return conn

    def chat(self, session, message):
        if not isinstance(message,str) or not message.strip() or len(message)>800:
            raise ValueError("Enter a question between 1 and 800 characters.")
        message=message.strip()
        result=self.kb.search(message)
        answer=(result["answer"] if result else
                "I couldn't find a confident match in the sample knowledge base. Try rephrasing with a specific topic, or open Help > Contact support for a human agent.")
        source=result["id"] if result else None
        category=result["category"] if result else None
        with self.connect() as conn:
            conn.execute("INSERT INTO messages(session,role,text) VALUES (?, 'user',?)",(session,message))
            conn.execute("INSERT INTO messages(session,role,text,source,category) VALUES (?, 'assistant',?,?,?)",(session,answer,source,category))
        return {"role":"assistant","text":answer,"source":source,"title":result["title"] if result else None,"category":category}

    def history(self, session):
        with self.connect() as conn:
            rows=conn.execute("SELECT role,text,source,category,created_at FROM messages WHERE session=? ORDER BY id DESC LIMIT 100",(session,)).fetchall()
        titles={a["id"]:a["title"] for a in self.kb.articles}
        return [{**dict(r),"title":titles.get(r["source"])} for r in reversed(rows)]

    def analytics(self,session):
        with self.connect() as conn:
            totals=conn.execute("SELECT COUNT(*) AS total, COUNT(source) AS matched FROM messages WHERE role='assistant' AND session=?",(session,)).fetchone()
            categories=conn.execute("SELECT COALESCE(category,'Unmatched') AS category, COUNT(*) AS count FROM messages WHERE role='assistant' AND session=? GROUP BY category ORDER BY count DESC, category",(session,)).fetchall()
        total,matched=totals["total"],totals["matched"]
        return {"total":total,"matched":matched,"unmatched":total-matched,
                "match_rate":round(100*matched/total,1) if total else 0,
                "categories":[dict(r) for r in categories]}
