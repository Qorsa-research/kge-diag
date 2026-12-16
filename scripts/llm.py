"""Minimal chat-completions client for the KGE-DIAG scripts. Temperature 0, fixed seed.
Set KG_LLM_ENDPOINT (full chat-completions URL) and KG_LLM_API_KEY in the environment; the key is never printed."""
import json, os, sys, time, urllib.error, urllib.request

MODEL, SEED = "DeepSeek-V4-Flash", 20261126


def creds():
    url, key = os.environ.get("KG_LLM_ENDPOINT"), os.environ.get("KG_LLM_API_KEY")
    if not (url and key):
        sys.exit("set KG_LLM_ENDPOINT and KG_LLM_API_KEY")
    return url, key


def call(system, user, max_tokens=16000):
    """Returns (reply text, meta). On failure the reply is "" and meta has an "error" entry."""
    url, key = creds()
    body = {"model": MODEL, "temperature": 0, "seed": SEED, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    # ponytail: both header styles are sent so one client serves either kind of endpoint
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "api-key": key, "Authorization": "Bearer " + key})
    t = time.time()
    for attempt in range(20):  # transport retries only
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                d = json.loads(r.read())
            u = d.get("usage") or {}
            return d["choices"][0]["message"]["content"], {"secs": round(time.time() - t, 1), "prompt_tokens": u.get("prompt_tokens"),
                                                           "out_tokens": u.get("completion_tokens"), "retries": attempt}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(int(e.headers.get("retry-after") or 0) or 30)
                continue
            return "", {"error": "HTTP %d" % e.code, "body": e.read()[:300].decode("utf-8", "replace")}
        except (TimeoutError, OSError):
            time.sleep(30)
    return "", {"error": "transport retries exhausted"}
