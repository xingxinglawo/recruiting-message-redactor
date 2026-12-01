"""Call the optional local model through a chat completions endpoint."""
import json
import os
from urllib.request import Request,urlopen

def generate(instruction, evidence):
    address=os.getenv("MODEL_URL")
    if not address:
        return None
    request=Request(address,json.dumps({
        "model":os.getenv("MODEL_NAME","local"),
        "max_tokens":100,
        "temperature":0,
        "messages":[{"role":"system","content":instruction},
                    {"role":"user","content":json.dumps(evidence,ensure_ascii=False)}],
    }).encode("utf-8"),{"Content-Type":"application/json"})
    try:
        with urlopen(request,timeout=15) as reply:
            text=json.load(reply)["choices"][0]["message"]["content"]
            return text.strip() if isinstance(text,str) and text.strip() else None
    except (OSError,ValueError,KeyError,IndexError,TypeError):
        return None
