from contextlib import closing
from pathlib import Path
import os
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app

client=TestClient(app)
email="demo@example.com"
phone="13800001234"
doc="00000000000000000X"
fake=f"你好，请安排周四下午面试。测试数据 {email} / {phone} / {doc}"
with TemporaryDirectory() as directory:
    database=Path(directory)/"demo.sqlite"
    os.environ["REDACTION_DB"]=str(database)
    with patch("app.generate",return_value="回复测试 reply@example.com") as model:
        response=client.post("/api/draft",json={"text":fake})
        assert response.status_code==200 and response.headers["cache-control"]=="no-store"
        body=response.json()
        assert body["counts"]=={"input":{"邮箱":1,"手机号":1,"证件号":1},"output":{"邮箱":1}}
        assert body["draft"]=="回复测试 [邮箱]"
        sanitized=model.call_args.args[1]
        assert all(secret not in sanitized for secret in (email,phone,doc))
    with closing(sqlite3.connect(database)) as db:
        assert tuple(row[1] for row in db.execute("PRAGMA table_info(audit)"))==("id","created","counts")
        records=str(db.execute("SELECT * FROM audit").fetchall())
        assert all(secret not in records for secret in (email,phone,doc,"安排周四"))
    if os.getenv("VERIFY_LIVE_MODEL"):
        live=client.post("/api/draft",json={"text":fake}).json()
        assert live["model_used"] and all(secret not in live["draft"] for secret in (email,phone,doc))
        print("PASS: actual local model composed a recruiting draft from masked text")
    assert client.get("/").status_code==200
print("PASS: three input formats masked, outgoing reply masked again, audit stores counts only")
