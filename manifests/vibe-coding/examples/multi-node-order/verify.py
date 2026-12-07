#!/usr/bin/env python3
"""Build, run and tear down the multi-node demonstration; write a JSON transcript."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
STOCK = "http://stock:8080"
ORDER = "http://orders:8080"


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


class Demo:
    def __init__(self, runtime, node_image, stock_image):
        self.runtime = runtime
        self.images = {"node": node_image, "stock": stock_image}
        self.prefix = "vibe-order-" + uuid4().hex[:10]
        self.network = None
        self.nodes = {}
        self.commands = []
        self.checks = {}

    def call(self, args, expected=(0,), env=None):
        if isinstance(expected, int):
            expected = (expected,)
        result = subprocess.run(
            args, cwd=HERE, env={**os.environ, **(env or {})},
            capture_output=True, text=True, encoding="utf-8", timeout=120,
        )
        self.commands.append({"argv": args, "env_overrides": env or {}, "exit": result.returncode,
                              "stdout": result.stdout, "stderr": result.stderr})
        if result.returncode not in expected:
            raise RuntimeError(f"{args[:3]} returned {result.returncode}: {result.stderr.strip()}")
        return result

    def docker(self, *args, expected=(0,)):
        return self.call(["docker", *args], expected=expected)

    def prepare(self):
        for name, image in self.images.items():
            metadata = self.docker("image", "inspect", "--format", "{{.Os}}/{{.Architecture}} {{.Id}}",
                                   image).stdout.strip()
            platform, image_id = metadata.split()
            self.checks[f"{name}_image"] = {"name": image, "platform": platform, "id": image_id}
        platforms = {self.checks[name + "_image"]["platform"] for name in self.images}
        require(len(platforms) == 1, f"Images have different platforms: {platforms}")
        os_name, arch = platforms.pop().split("/")
        require(os_name == "linux", "Linux container images are required.")
        for version in ("v1", "v2"):
            self.call(["go", "build", "-trimpath", "-ldflags", f"-X main.version={version}",
                       "-o", str(self.runtime / ("inventory-" + version)), "stock.go"],
                      env={"GO111MODULE": "off", "GOTOOLCHAIN": "local", "GOPROXY": "off",
                           "CGO_ENABLED": "0", "GOOS": os_name, "GOARCH": arch})
        self.checks["inventory_build_sha256"] = {
            v: hashlib.sha256((self.runtime / f"inventory-{v}").read_bytes()).hexdigest()
            for v in ("v1", "v2")
        }
        for service in ("stock", "orders", "notify"):
            (self.runtime / service).mkdir()
        self.network = self.docker("network", "create", "--internal", self.prefix).stdout.strip()
        require(self.docker("network", "inspect", "--format", "{{.Internal}}",
                            self.network).stdout.strip() == "true", "Expected internal bridge")

    def start(self, service, version=None):
        name = f"{self.prefix}-{service}"
        args = ["run", "-d", "--pull=never", "--name", name, "--network", self.network,
                "--network-alias", service, "--read-only", "--cap-drop=ALL",
                "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
                "-v", f"{HERE}:/app:ro", "-v", f"{self.runtime / service}:/state"]
        if service == "stock":
            args += ["-v", f"{self.runtime / ('inventory-' + version)}:/inventory:ro",
                     self.images["stock"], "/inventory"]
        elif service == "orders":
            args += [self.images["node"], "node", "/app/order.mjs"]
        else:
            # Keep the node available for worker invocations and HTTP probes.
            args += [self.images["node"], "node", "-e", "setInterval(() => {}, 1000)"]
        self.nodes[service] = self.docker(*args).stdout.strip()

    def remove(self, service):
        self.docker("rm", "-f", self.nodes[service])
        del self.nodes[service]

    def probe(self, jobs, readiness=False):
        result = self.docker("exec", self.nodes["notify"], "node", "/app/probe.mjs",
                             json.dumps(jobs), expected=(0, 1) if readiness else (0,))
        return json.loads(result.stdout) if result.returncode == 0 else None

    def get(self, url):
        [result] = self.probe([["GET", url]])
        require(result["status"] == 200, result)
        return result["body"]

    def post(self, url):
        [result] = self.probe([["POST", url]])
        return result["status"], result["body"]

    def ready(self, url, body):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            results = self.probe([["GET", url + "/health"]], readiness=True)
            if results and results[0]["status"] == 200 and results[0]["body"] == body:
                return
            time.sleep(0.15)
        raise RuntimeError(f"Readiness timed out at {url}: expected {body}")

    def worker(self, skip=False):
        result = self.docker("exec", self.nodes["notify"], "node", "/app/notify.mjs",
                             *(["--skip-ack"] if skip else []), expected=75 if skip else 0)
        return json.loads(result.stdout)

    def snapshot(self):
        return {name: hashlib.sha256((self.runtime / name).read_bytes()).hexdigest()
                for name in ("stock/inventory.json", "orders/orders.json", "notify/deliveries.json")}

    def run(self):
        self.prepare()
        self.start("notify")
        self.start("stock", "v1")
        self.start("orders")
        self.ready(STOCK, {"version": "v1"})
        self.ready(ORDER, {"service": "orders"})
        addresses = {service: self.docker("inspect", "--format",
                     "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", container).stdout.strip()
                     for service, container in self.nodes.items()}
        require(all(addresses.values()) and len(set(addresses.values())) == 3, addresses)
        self.checks["network"] = {"kind": "internal bridge, one host", "node_ipv4": addresses}
        require(self.get(STOCK + "/state") == {"remaining": 3, "reserved": []}, "unexpected initial stock")
        require(self.post(ORDER + "/orders/base") == (201, {"order_id": "base"}), "baseline failed")
        require(self.post(STOCK + "/reserve/base") == (200, {"reservation_id": "base"}), "v1 contract failed")
        self.checks["baseline"] = {"release": "v1", "order_http": 201, "remaining": 2}

        self.remove("stock")
        status, body = self.post(ORDER + "/orders/retry")
        require(status == 503 and body.get("retry_with_same_id") is True, (status, body))
        require(self.get(ORDER + "/outbox") == ["base"], "unconfirmed order entered outbox")
        self.start("stock", "v2")
        self.ready(STOCK, {"version": "v2"})
        require(self.post(STOCK + "/reserve/base") ==
                (200, {"reservation_id": "base", "warehouse": "demo-warehouse"}), "v2 contract failed")
        retry = self.probe([["POST", ORDER + "/orders/retry"]] * 8)
        retry_counts = Counter(r["status"] for r in retry)
        require(retry_counts == {201: 1, 200: 7}, retry)
        require(self.get(STOCK + "/state")["remaining"] == 1, "repeat request decremented extra stock")
        self.checks["outage_and_retry"] = {"unavailable_http": status, "repeat_requests": 8,
                                          "status_counts": dict(retry_counts)}

        jobs = [["POST", ORDER + f"/orders/race-{i:02}"] for i in range(16)]
        race = self.probe(jobs)
        counts = Counter(r["status"] for r in race)
        require(counts == {201: 1, 409: 15}, race)
        winner = next(r["body"]["order_id"] for r in race if r["status"] == 201)
        stock = self.get(STOCK + "/state")
        require(stock == {"remaining": 0, "reserved": ["base", "retry", winner]}, stock)
        require(self.get(ORDER + "/outbox") == stock["reserved"], "outbox differs from confirmed orders")
        self.checks["last_unit_race"] = {"requests": len(jobs), "status_counts": dict(counts),
                                          "winner": winner, "remaining": 0}

        lost_ack = self.worker(skip=True)
        require(lost_ack == {"written": 1, "duplicates": 0, "acked": 0}, lost_ack)
        require(self.get(ORDER + "/outbox") == stock["reserved"], "pre-ack failure lost a pending event")
        self.remove("notify")
        self.start("notify")
        replay = self.worker()
        require(replay == {"written": 2, "duplicates": 1, "acked": 3}, replay)
        require(self.get(ORDER + "/outbox") == [], "ack did not drain the outbox")
        require(json.loads((self.runtime / "notify/deliveries.json").read_text()) == stock["reserved"],
                "replayed event produced a duplicate receipt")
        self.checks["notification_replay"] = {"pre_ack_exit": 75, **replay}

        before = self.snapshot()
        self.remove("stock")
        self.start("stock", "v1")
        self.ready(STOCK, {"version": "v1"})
        self.remove("orders")
        self.start("orders")
        self.ready(ORDER, {"service": "orders"})
        require(self.get(STOCK + "/state") == stock, "roll back changed inventory")
        require(self.post(STOCK + "/reserve/" + winner) == (200, {"reservation_id": winner}),
                "rolled-back wire contract or inventory replay changed")
        require(self.post(ORDER + "/orders/" + winner) == (200, {"order_id": winner}),
                "order replay after restart changed")
        require(self.post(ORDER + "/orders/new-after-rollback")[0] == 409, "rollback oversold the item")
        require(self.worker() == {"written": 0, "duplicates": 0, "acked": 0}, "rollback emitted extra events")
        require(before == self.snapshot(), "rollback or verification changed business state bytes")
        self.checks["rollback"] = {"release": "v1", "confirmed_orders": len(stock["reserved"]),
                                   "old_wire_contract": True, "store_hashes_unchanged": before}

    def cleanup(self):
        errors = []
        for service in list(self.nodes):
            try:
                self.remove(service)
            except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
                errors.append(str(exc))
        if self.network:
            try:
                self.docker("network", "rm", self.network)
            except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
                errors.append(str(exc))
        self.checks["cleanup"] = {"ok": not errors, "errors": errors}
        return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new JSON transcript path")
    parser.add_argument("--node-image", default="node:22-bookworm-slim", help="already available locally")
    parser.add_argument("--stock-image", default="alpine:latest", help="already available locally")
    args = parser.parse_args()
    # Reserve the report path before creating runtime resources, without overwriting
    # an earlier report or silently replacing the user's file.
    with args.output.open("x", encoding="utf-8") as report, tempfile.TemporaryDirectory() as runtime:
        demo = Demo(Path(runtime), args.node_image, args.stock_image)
        failure = None
        try:
            demo.run()
        except (Exception, KeyboardInterrupt) as exc:
            failure = f"{type(exc).__name__}: {exc}"
        finally:
            errors = demo.cleanup()
            if failure is None and errors:
                failure = "; ".join(errors)
            result = {"status": "FAIL" if failure else "PASS", "error": failure,
                      "namespace": demo.prefix, "cwd": str(HERE),
                      "checks": demo.checks, "commands": demo.commands}
            json.dump(result, report, ensure_ascii=False, indent=2)
            report.write("\n")
        if failure:
            print(f"FAIL: {failure}; see {args.output}")
            return 1
        print(json.dumps({"status": "PASS", **demo.checks}, ensure_ascii=False, indent=2))
        print(f"Transcript: {args.output}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
