"""Charge de développement réservée au laboratoire Compose local."""
import argparse
import base64
import collections
import concurrent.futures as futures
import hashlib
import http.client
import json
import random
import secrets
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "Phase 1 HK_2026/KIT/generator-dev"))
import hk2026_generator as gen

local = threading.local()
clock = time.monotonic


def build(invalid):
    key = gen.derive_dev_private_key()
    bid = str(uuid.uuid4())
    rng = random.Random(bid)
    now = datetime.now(timezone.utc)
    stamp = gen.iso_utc(now)
    logs = []
    for i in range(500):
        x = rng.getrandbits(32)
        kind = gen.choose_event_type(rng, "mixed")
        event = gen.make_event(rng, i, now, kind) if kind != "normal" else dict(
            action=rng.choice(("read_profile", "update_record", "list_items")),
            actor=f"user-{x%40}", dst_ip=f"10.1.0.{1+x%250}", event_type=kind,
            free_text=f"Opération locale {x}", log_id=str(uuid.UUID(int=rng.getrandbits(128), version=4)),
            source_node=f"node-{x%12}", source_type=rng.choice(("http", "db", "ssh")),
            src_ip=f"10.{x>>24}.{(x>>16)&255}.{(x>>8)&255}", status=200+x%2,
            subject_id=f"person-{x%200}", timestamp=stamp)
        logs.append(event)
    raw = gen.canonical_json(logs)
    digest = hashlib.sha256(raw).hexdigest()
    nonce = gen.find_invalid_pow_nonce(bid, digest, 6) if invalid else gen.find_pow(bid, digest, 8)[0]
    header = dict(batch_id=bid, created_at=stamp, source_module="neural-dev",
                  public_key=gen.public_key_fields(key)[0], payload_hash=digest,
                  signature=base64.b64encode(key.sign(raw, ec.ECDSA(hashes.SHA256()))).decode(),
                  pow_challenge=bid, pow_nonce=nonce, pow_difficulty=8)
    return now.timestamp(), gen.canonical_json(header)[:-1] + b',"logs":' + raw + b'}'


def connect(barrier):
    local.conn = http.client.HTTPConnection("127.0.0.1", 29443, timeout=45)
    local.conn.connect()
    barrier.wait(timeout=10)


def send(packet, due):
    stamp, body = packet
    if not hasattr(local, "conn"):
        local.conn = http.client.HTTPConnection("127.0.0.1", 29443, timeout=45)
    conn = local.conn
    time.sleep(max(0, due-clock()))
    start = clock()
    sent = server = None
    if abs(time.time()-stamp) >= 115 or start-due > .25:
        return "miss", sent, server, 0, clock()
    try:
        conn.request("POST", "/ingest/batch", body, {"Content-Type": "application/json"})
        sent = clock()
        response = conn.getresponse()
        response.read()
        code = response.status
        if response.getheader("Server-Timing"):
            server = float(response.getheader("Server-Timing").split("=")[-1])
    except Exception as exc:
        conn.close()
        code = type(exc).__name__
    return code, sent, server, (clock()-start)*1000, clock()


def probe(stop, samples):
    conn = http.client.HTTPConnection("127.0.0.1", 29443, timeout=3)
    while not stop.is_set():
        t = clock()
        try:
            conn.request("GET", "/health")
            health = json.loads(conn.getresponse().read())["status"]
            ms = round((clock()-t)*1000, 1)
            conn.request("GET", "/metrics")
            lines = conn.getresponse().read().decode().splitlines()
            metrics = dict(line.split() for line in lines if line.startswith(("hk_pow_difficulty ", "hk_pow_window_events ")))
            samples.append([health, ms, float(metrics["hk_pow_window_events"]), float(metrics["hk_pow_difficulty"])])
        except Exception as exc:
            samples.append([type(exc).__name__])
            conn.close()
        stop.wait(.15)
    conn.close()


def run(mode, rate, seconds):
    count = rate*seconds
    start = clock()
    jobs, samples = [], []
    stop = threading.Event()
    with futures.ProcessPoolExecutor(2) as producers, futures.ThreadPoolExecutor(105) as clients:
        def prepare(i):
            return producers.submit(build, mode == "Invalid" or (mode == "B" and i%10 != 0))
        queue = collections.deque(prepare(i) for i in range(min(count, 100)))
        futures.wait(queue)
        ready = clock()
        monitor = clients.submit(probe, stop, samples)
        workers = min(count, 100)
        barrier = threading.Barrier(workers)
        warm = [clients.submit(connect, barrier) for _ in range(workers)]
        for task in warm:
            task.result()
        origin = clock()+.3
        for i in range(count):
            due = origin+i/rate
            time.sleep(max(0, due-clock()-.15))
            packet = queue.popleft().result()
            if i+100 < count:
                queue.append(prepare(i+100))
            while len(jobs)>=120 and not jobs[-120].done():
                time.sleep(.005)
            jobs.append(clients.submit(send, packet, due))
        generated = clock()
        rows = [j.result() for j in jobs]
        time.sleep(1.4)
        stop.set()
        monitor.result()
    end = origin+seconds
    def percentiles(index):
        values = sorted(r[index] for r in rows if r[0]==202 and r[index] is not None)
        return [round(values[(len(values)*p-1)//100], 2) for p in (50,95,99)] if values else []
    print(json.dumps(dict(mode=mode, rate=rate, seconds=seconds, generated=count,
        prefill_seconds=round(ready-start,3), generation_including_pacing=round(generated-start,3),
        sent_in_window=sum(bool(r[1] and r[1]<=end) for r in rows),
        sent=sum(r[1] is not None for r in rows), confirmed_in_window=sum(r[0]==202 and r[4]<=end for r in rows),
        elapsed=round(max(r[4] for r in rows)-origin,3), codes=collections.Counter(r[0] for r in rows),
        accepted_server_ms=percentiles(2), accepted_client_ms=percentiles(3), probes=samples)), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["A","B","Valid","Invalid"])
    parser.add_argument("--rate", type=int, choices=[1,2,6,10,20,30,50,100])
    parser.add_argument("--seconds", type=int, choices=range(1,61))
    args = parser.parse_args()
    port = subprocess.check_output(["docker","compose","-p","hk2026-neural-final","port","api","8080"], cwd=ROOT, text=True)
    if ":29443" not in port:
        sys.exit("Laboratoire absent")
    rate = args.rate or {"A":30,"B":100}.get(args.mode,1)
    run(args.mode, rate, args.seconds or (60 if args.mode=="A" else 1))
