"""Mask contact patterns before drafting a recruiting message."""
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3

from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from model_http import generate

app=FastAPI()
SENSITIVE=re.compile(
    r"(?P<EMAIL>[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})"
    r"|(?P<ID>(?<!\d)\d{17}[0-9Xx](?!\d))"
    r"|(?P<PHONE>(?<!\d)(?:\+86[ -]?)?1[3-9]\d[- ]?\d{4}[- ]?\d{4}(?!\d))"
)
LABELS={"EMAIL":"邮箱","ID":"证件号","PHONE":"手机号"}

class Message(BaseModel):
    text:str=Field(min_length=1,max_length=1000)

def redact(text):
    found=Counter()
    def replace(match):
        label=LABELS[match.lastgroup]
        found[label]+=1
        return f"[{label}]"
    return SENSITIVE.sub(replace,text),dict(found)

@app.get("/",response_class=HTMLResponse)
def index():
    return Path(__file__).with_name("index.html").read_text(encoding="utf-8")

@app.post("/api/draft")
def draft(payload:Message,response:Response):
    response.headers["Cache-Control"]="no-store"
    safe, input_counts=redact(payload.text)
    completion=generate("Rewrite the masked recruiting message politely in Chinese. Keep placeholders; add no contact details.",safe)
    output, output_counts=redact(completion or safe)
    with closing(sqlite3.connect(os.environ.get("REDACTION_DB","redaction.sqlite"))) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, counts TEXT NOT NULL)")
        counts={"input":input_counts,"output":output_counts}
        row=db.execute("INSERT INTO audit(counts) VALUES (?)",(json.dumps(counts,ensure_ascii=False),))
        return {"masked_input":safe,"draft":output,"counts":counts,"audit_id":row.lastrowid,
                "model_used":bool(completion)}
