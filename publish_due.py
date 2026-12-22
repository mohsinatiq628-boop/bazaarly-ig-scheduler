#!/usr/bin/env python3
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

GRAPH_BASE = "https://graph.facebook.com/v22.0"
QUEUE_PATH = os.environ.get("QUEUE_PATH", "queue.json")
MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", "1"))
UA = "Mozilla/5.0 (compatible; BazaarlyPK-Scheduler/1.0)"

def api_request(url, method="GET", form_data=None, timeout=60):
    data = urllib.parse.urlencode(form_data).encode("utf-8") if form_data is not None else None
    headers = {"User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw_error": raw[:400]}

def parse_iso(ts):
    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))

def publish_reel(ig_user_id, token, item):
    payload = {
        "media_type": "REELS",
        "video_url": item["video_url"],
        "caption": item["caption"],
        "share_to_feed": "true",
        "access_token": token,
    }
    if item.get("cover_url"):
        payload["cover_url"] = item["cover_url"]
    elif item.get("thumb_offset") is not None:
        payload["thumb_offset"] = str(item["thumb_offset"])
    st, res = api_request(f"{GRAPH_BASE}/{ig_user_id}/media", method="POST", form_data=payload)
    if st != 200 or "id" not in res:
        raise RuntimeError(f"Container create failed ({st}): {json.dumps(res)[:300]}")
    creation_id = res["id"]
    for _ in range(48):
        time.sleep(5)
        _, pres = api_request(f"{GRAPH_BASE}/{creation_id}?fields=status_code,status&access_token={urllib.parse.quote(token)}")
        code = pres.get("status_code", "UNKNOWN")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container failed: {json.dumps(pres)[:300]}")
    else:
        raise RuntimeError("Container timed out")
    pub_st, pub_res = api_request(f"{GRAPH_BASE}/{ig_user_id}/media_publish", method="POST", form_data={"creation_id": creation_id, "access_token": token})
    if pub_st != 200 or "id" not in pub_res:
        raise RuntimeError(f"Publish failed ({pub_st}): {json.dumps(pub_res)[:300]}")
    media_id = pub_res["id"]
    lst, lres = api_request(f"{GRAPH_BASE}/{media_id}?fields=permalink&access_token={urllib.parse.quote(token)}")
    return media_id, (lres.get("permalink") if lst == 200 else None)

def main():
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        sys.exit("Missing IG_ACCESS_TOKEN or IG_USER_ID")
    with open(QUEUE_PATH, "r", encoding="utf-8") as f:
        queue = json.load(f)
    now = datetime.datetime.now(datetime.timezone.utc)
    due = sorted([it for it in queue.get("items", []) if it.get("status") == "scheduled" and parse_iso(it["scheduled_at"]) <= now], key=lambda x: parse_iso(x["scheduled_at"]))
    if not due:
        print("No due Reels.")
        return
    for item in due[:MAX_PER_RUN]:
        try:
            mid, link = publish_reel(ig_user_id, token, item)
            item["status"] = "published"
            item["ig_media_id"] = mid
            item["permalink"] = link
            item["published_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            item.pop("error", None)
        except Exception as exc:
            item["status"] = "failed"
            item["error"] = str(exc)[:300]
    queue["updated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)
        f.write("\n")

if __name__ == "__main__":
    main()
