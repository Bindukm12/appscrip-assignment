"""Device simulator: generates events, survives disconnects, buffers offline, replays on reconnect."""
import argparse
import json
import os
import random
import sys
import time
import uuid
from datetime import datetime, timezone

import requests


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


class Buffer:
    """Events live in a JSON file, so they survive a simulator restart."""

    def __init__(self, path):
        self.path = path
        self.events = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path) as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                return []
        return []

    def _save(self):
        # OneDrive/antivirus can briefly lock the file on Windows, so retry a few times
        for _ in range(15):
            try:
                tmp = self.path + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(self.events, f)
                os.replace(tmp, self.path)
                return
            except PermissionError:
                time.sleep(0.2)
        log("WARNING: could not save buffer file (file locked), events are kept in memory")

    def add(self, event):
        self.events.append(event)
        self._save()

    def pop_first(self):
        self.events.pop(0)
        self._save()


def make_event(args):
    if random.random() < args.door_chance:
        event_type, payload = "door_open", {"door": "main"}
    else:
        temp = round(random.uniform(60, 78), 1)
        if random.random() < args.spike_chance:
            temp = round(random.uniform(85, 100), 1)
        event_type, payload = "temperature_reading", {"temperature": temp}
    return {
        "device_id": args.device_id,
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),  # original time is kept when replayed
        "payload": payload,
    }


def send_one(args, event):
    """Returns sent / retry / drop / fatal."""
    try:
        r = requests.post(args.api, json=event, headers={"X-Device-Key": args.key}, timeout=5)
    except requests.RequestException:
        return "retry"
    if r.status_code in (200, 202):   # 200 = server already had it (duplicate), also fine
        return "sent"
    if r.status_code == 401:
        return "fatal"
    if r.status_code in (400, 404, 422):
        log(f"server rejected event permanently ({r.status_code}): {r.text[:120]}, dropping it")
        return "drop"
    return "retry"                    # 5xx, 429 etc.


def flush(buffer, args):
    """Send buffered events oldest first. Stops at the first failure."""
    sent = 0
    while buffer.events:
        result = send_one(args, buffer.events[0])
        if result == "fatal":
            log("API key rejected (401). Check --key.")
            sys.exit(1)
        if result == "retry":
            return sent, False
        if result == "sent":
            sent += 1
        buffer.pop_first()
    return sent, True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--api", default="http://localhost:8000/api/ingest/")
    p.add_argument("--device-id", default="DEVICE-001")
    p.add_argument("--key", default=os.getenv("DEVICE_API_KEY"))
    p.add_argument("--interval", type=float, default=2.0, help="seconds between events (0 = burst)")
    p.add_argument("--count", type=int, default=0, help="stop after N events (0 = run forever)")
    p.add_argument("--disconnect-after", type=float, default=20, help="seconds until simulated outage (0 = never)")
    p.add_argument("--disconnect-for", type=float, default=30, help="outage length in seconds")
    p.add_argument("--spike-chance", type=float, default=0.2)
    p.add_argument("--door-chance", type=float, default=0.05)
    args = p.parse_args()
    if not args.key:
        sys.exit("Provide the device key with --key (or set DEVICE_API_KEY)")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"buffer_{args.device_id}.json")
    buffer = Buffer(path)
    if buffer.events:
        log(f"Found {len(buffer.events)} unsent events from a previous run, they will be replayed")

    start = time.time()
    offline_until = 0
    outage_done = args.disconnect_after <= 0
    online = True
    generated = 0

    try:
        while args.count == 0 or generated < args.count:
            now = time.time()
            if not outage_done and now - start >= args.disconnect_after:
                offline_until = now + args.disconnect_for
                outage_done = True
                log(f"*** SIMULATED DISCONNECT for {args.disconnect_for:.0f}s ***")

            event = make_event(args)
            buffer.add(event)          # write to disk first, then try to send
            generated += 1
            log(f"generated {event['event_type']} {event['event_id'][:8]} (buffered: {len(buffer.events)})")

            if now < offline_until:
                online = False
                log("offline: event kept in buffer")
            else:
                if not online:
                    log(f"*** RECONNECTED: replaying {len(buffer.events)} buffered events ***")
                    online = True
                sent, ok = flush(buffer, args)
                if sent:
                    log(f"sent {sent} event(s), buffer now {len(buffer.events)}")
                if not ok:
                    online = False
                    log("server unreachable, events stay buffered and will be retried")
            time.sleep(args.interval)

        # finished generating: give buffered events a few last chances
        for _ in range(10):
            if not buffer.events:
                break
            if time.time() >= offline_until:
                flush(buffer, args)
            time.sleep(2)
        if buffer.events:
            log(f"{len(buffer.events)} events remain in {os.path.basename(path)}, run again to replay them")
        else:
            log("all events delivered")
    except KeyboardInterrupt:
        log(f"stopped, {len(buffer.events)} unsent events saved in the buffer file")


if __name__ == "__main__":
    main()