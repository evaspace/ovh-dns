#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import requests

ENDPOINTS = {"eu": "https://eu.api.ovh.com/1.0", "ca": "https://ca.api.ovh.com/1.0"}
DEFAULT_ENV = ".env"
NAMES = ("OVH_ZONE", "OVH_ENDPOINT")
KEYS = ("OVH_APPLICATION_KEY", "OVH_APPLICATION_SECRET", "OVH_CONSUMER_KEY")


def load_env(path):
    if not Path(path).is_file():
        return {}
    values = {}
    for line in Path(path).read_text().splitlines():
        name, sep, value = line.strip().partition("=")
        if sep and not name.startswith("#"):
            values[name.strip()] = value.strip().strip("'\"")
    return values


def signature(secret, consumer, method, url, body, stamp):
    raw = "+".join([secret, consumer, method, url, body, str(stamp)])
    return "$1$" + hashlib.sha1(raw.encode()).hexdigest()


class Client:
    def __init__(self, env):
        missing = [k for k in KEYS if not env.get(k)]
        if missing:
            sys.exit("Missing in the environment or the env file: " + ", ".join(missing))
        endpoint = env.get("OVH_ENDPOINT") or "eu"
        if endpoint not in ENDPOINTS:
            sys.exit("OVH_ENDPOINT must be one of: " + ", ".join(ENDPOINTS))
        self.api = ENDPOINTS[endpoint]
        self.app, self.secret, self.consumer = (env[k] for k in KEYS)
        self.offset = int(requests.get(self.api + "/auth/time", timeout=15).text) - int(time.time())

    def call(self, method, path, data=None):
        url = self.api + path
        body = json.dumps(data) if data is not None else ""
        stamp = int(time.time()) + self.offset
        headers = {
            "X-Ovh-Application": self.app,
            "X-Ovh-Consumer": self.consumer,
            "X-Ovh-Timestamp": str(stamp),
            "X-Ovh-Signature": signature(self.secret, self.consumer, method, url, body, stamp),
            "Content-Type": "application/json",
        }
        response = requests.request(method, url, data=body or None, headers=headers, timeout=30)
        if not response.ok:
            sys.exit(f"OVH {response.status_code}: {response.text}")
        return response.json() if response.text else None


def records(client, zone, sub, kind):
    query = "&".join(f"{k}={v}" for k, v in (("fieldType", kind), ("subDomain", sub)) if v is not None)
    ids = client.call("GET", f"/domain/zone/{zone}/record" + ("?" + query if query else ""))
    return [client.call("GET", f"/domain/zone/{zone}/record/{i}") for i in ids]


def main():
    parser = argparse.ArgumentParser(description="Add, list and delete DNS records of an OVH domain")
    parser.add_argument("--env", default=os.environ.get("OVH_ENV", DEFAULT_ENV))
    parser.add_argument("--zone", help="domain, default OVH_ZONE from the environment or the env file")
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("list")
    show.add_argument("sub", nargs="?")
    add = commands.add_parser("add")
    add.add_argument("sub")
    add.add_argument("target", nargs="?")
    add.add_argument("--type", default="A")
    add.add_argument("--ttl", type=int, default=0)
    remove = commands.add_parser("delete")
    remove.add_argument("sub")
    remove.add_argument("--type", default="A")
    args = parser.parse_args()

    if args.env != DEFAULT_ENV and not Path(args.env).is_file():
        parser.error(f"no such file: {args.env}")
    env = load_env(args.env) | {k: os.environ[k] for k in KEYS + NAMES if os.environ.get(k)}
    zone = args.zone or env.get("OVH_ZONE")
    if not zone:
        parser.error("give --zone or set OVH_ZONE")
    client = Client(env)
    if args.command == "list":
        for r in records(client, zone, args.sub, None):
            print(r["id"], r["fieldType"], r["subDomain"] or "@", r["target"], r["ttl"])
        return
    if args.command == "add":
        target = args.target
        if target is None:
            apex = records(client, zone, "", args.type)
            if len(apex) != 1:
                sys.exit(f"Give a target: the apex has {len(apex)} {args.type} records")
            target = apex[0]["target"]
        existing = records(client, zone, args.sub, args.type)
        if any(r["target"] == target for r in existing):
            print(f"{args.sub}.{zone} {args.type} {target} already exists")
            return
        if existing:
            sys.exit(f"{args.sub}.{zone} already has {args.type} {[r['target'] for r in existing]}: delete it first")
        client.call("POST", f"/domain/zone/{zone}/record", {"fieldType": args.type, "subDomain": args.sub, "target": target, "ttl": args.ttl})
    else:
        existing = records(client, zone, args.sub, args.type)
        if not existing:
            sys.exit(f"No {args.type} record for {args.sub}.{zone}")
        for r in existing:
            client.call("DELETE", f"/domain/zone/{zone}/record/{r['id']}")
    client.call("POST", f"/domain/zone/{zone}/refresh")
    print(f"{args.command} {args.sub}.{zone} {args.type} done, zone refreshed")


if __name__ == "__main__":
    main()
