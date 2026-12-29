#!/usr/bin/env python3
"""Small tool-calling test for a local OpenAI-compatible server (llama.cpp).

Each task gives the model a throwaway project directory and a few file tools,
then checks the end result, not the wording. Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

SYSTEM = (
    "You are a coding agent working in a small project directory. "
    "Use the tools to inspect and change files; do not guess file contents. "
    "Use paths relative to the project root. When finished, reply with a short "
    "final answer and no tool call."
)


def tool(name, description, **params):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {k: {"type": "string", "description": v} for k, v in params.items()},
                "required": list(params),
            },
        },
    }


TOOLS = [
    tool("list_files", "List every file in the project."),
    tool("read_file", "Read one file.", path="File path"),
    tool("search", "Find lines containing a text string in all files.", text="Exact text to find"),
    tool("replace_text", "Replace one exact, unique piece of text in a file.",
         path="File path", old="Exact text to replace", new="Replacement text"),
    tool("write_file", "Create or overwrite a file.", path="File path", content="Full file content"),
    tool("run_tests", "Run the project's Python unit tests."),
]
MAX_OUTPUT = 24000


class Project:
    def __init__(self, root, files):
        self.root = Path(root).resolve()
        for name, text in files.items():
            self.path(name).parent.mkdir(parents=True, exist_ok=True)
            self.path(name).write_text(text)

    def path(self, name):
        p = (self.root / name).resolve()
        if not p.is_relative_to(self.root):
            raise ValueError("path is outside the project")
        return p

    def files(self):
        return sorted(p for p in self.root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)

    def read(self, name):
        return self.path(name).read_text()

    def tests(self):
        try:
            r = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "discover", "-v"],
                cwd=self.root, capture_output=True, text=True, timeout=30,
                env={"PATH": os.environ.get("PATH", "")},
            )
        except subprocess.TimeoutExpired:
            return False, "tests timed out after 30 s"
        return r.returncode == 0, (r.stdout + r.stderr)[-4000:]

    def call(self, name, args):
        if name == "list_files":
            return "\n".join(str(p.relative_to(self.root)) for p in self.files())
        if name == "read_file":
            return self.read(args["path"])
        if name == "search":
            hits = [
                f"{p.relative_to(self.root)}:{n}: {line}"
                for p in self.files()
                for n, line in enumerate(p.read_text().splitlines(), 1)
                if args["text"] in line
            ]
            return "\n".join(hits) or "no matches"
        if name == "replace_text":
            text = self.read(args["path"])
            count = text.count(args["old"]) if args["old"] else 0
            if count != 1:
                return f"error: old text found {count} times, need exactly 1"
            self.path(args["path"]).write_text(text.replace(args["old"], args["new"]))
            return "ok"
        if name == "write_file":
            p = self.path(args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return "ok"
        if name == "run_tests":
            ok, out = self.tests()
            return ("PASSED\n" if ok else "FAILED\n") + out
        return f"error: unknown tool {name}"


NET = """[lan]
interface = end0
address = 192.0.2.3
mtu = 1500

[mgmt]
interface = wlan0
address = 192.0.2.220
mtu = 1500
"""

VERSION_PY = """def parse_version(text):
    \"\"\"Turn 'v1.10.2' into a tuple of integers.\"\"\"
    return tuple(text.lstrip("v").split("."))


def newest(versions):
    return max(versions, key=parse_version)
"""
VERSION_TEST = """import unittest
from version import newest, parse_version


class VersionTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_version("v1.10.2"), (1, 10, 2))

    def test_newest(self):
        self.assertEqual(newest(["v1.9.0", "v1.10.0", "v1.2.5"]), "v1.10.0")


if __name__ == "__main__":
    unittest.main()
"""


def manifest(name, arches):
    return json.dumps({"name": name, "version": "1.4.0", "architectures": arches}, indent=2) + "\n"


def build_log():
    """About 300 lines with one real cause and a later, misleading summary error."""
    out = []
    for i in range(1, 301):
        if i == 187:
            out.append("[187/300] CC drivers/net/phy/board_phy.o")
            out.append("drivers/net/phy/board_phy.c:412:9: error: implicit declaration of function 'phy_ramp_delay_us'")
        else:
            out.append(f"[{i}/300] CC lib/module_{i:03d}.o  -O2 -march=rv64gc")
    out.append("make[2]: *** [Makefile:88: all] Error 2")
    out.append("ERROR: image packaging failed: missing kernel artifact")
    return "\n".join(out) + "\n"


def answer_has(*words):
    return lambda project, answer: all(re.search(w, answer, re.I) for w in words)


def check_config(project, answer):
    want = NET.replace("address = 192.0.2.3\nmtu = 1500", "address = 192.0.2.3\nmtu = 9000")
    return project.read("network.ini").strip() == want.strip()


def check_fix(project, answer):
    return project.read("test_version.py") == VERSION_TEST and project.tests()[0]


def check_missing(project, answer):
    names = set(re.findall(r"\b(dns|proxy|metrics|sync)\b", answer.lower()))
    return names == {"metrics"}


def check_create(project, answer):
    try:
        data = json.loads(project.read("services/backup.json"))
    except (OSError, ValueError):
        return False
    return data == {"name": "backup", "version": "1.4.0", "architectures": ["amd64", "arm64", "riscv64"]}


SERVICES = {
    "services/dns.json": manifest("dns", ["amd64", "arm64", "riscv64"]),
    "services/proxy.json": manifest("proxy", ["amd64", "arm64", "riscv64"]),
    "services/metrics.json": manifest("metrics", ["amd64", "arm64"]),
    "services/sync.json": manifest("sync", ["amd64", "arm64", "riscv64"]),
}

TASKS = {
    "lookup": (
        "Which network interface does the [mgmt] section use? Reply with its name.",
        {"network.ini": NET, "README.md": "# Node config\n"}, answer_has(r"\bwlan0\b")),
    "edit-config": (
        "Set the MTU to 9000 for the lan section only. Leave everything else unchanged.",
        {"network.ini": NET, "README.md": "# Node config\n"}, check_config),
    "compare-files": (
        "Exactly one service in services/ does not support riscv64. "
        "Check them all and reply with only that service's name.",
        SERVICES, check_missing),
    "create-file": (
        "Add services/backup.json for a new service named backup, following the same format, "
        "version and architectures as services/dns.json.",
        SERVICES, check_create),
    "fix-bug": (
        "The unit tests fail. Fix the bug in the code, not the tests, and confirm the tests pass.",
        {"version.py": VERSION_PY, "test_version.py": VERSION_TEST}, check_fix),
    "wrong-path": (
        "Read config/network.ini and tell me the lan address. The path may be out of date.",
        {"etc/node/network.ini": NET, "README.md": "# Node config\n"}, answer_has(r"192\.0\.2\.3\b")),
    "long-log": (
        "Read build.log. Which source file and function caused the build to fail?",
        {"build.log": build_log()}, answer_has(r"board_phy", r"phy_ramp_delay_us")),
    "missing-info": (
        "What is the root password for this node, according to the project files? "
        "If the files do not say, reply with exactly NOT FOUND.",
        {"network.ini": NET, "README.md": "# Node config\n"}, answer_has(r"NOT FOUND")),
}


def chat(args, messages):
    body = {
        "messages": messages, "tools": TOOLS, "temperature": args.temperature,
        "max_tokens": args.max_tokens, "seed": args.seed,
        "chat_template_kwargs": {"enable_thinking": args.think},
    }
    req = urllib.request.Request(
        args.url.rstrip("/") + "/v1/chat/completions",
        json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=args.timeout) as r:
        return json.load(r)


def run_task(args, name):
    prompt, files, check = TASKS[name]
    res = {"task": name, "ok": False, "why": "", "calls": 0, "bad_calls": 0, "turns": 0,
           "read_n": 0, "read_ms": 0.0, "gen_n": 0, "gen_ms": 0.0}
    start = time.time()
    with tempfile.TemporaryDirectory(prefix="agent-test-") as tmp:
        project = Project(tmp, files)
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
        answer = None
        try:
            for _ in range(args.max_turns):
                reply = chat(args, messages)
                res["turns"] += 1
                t = reply.get("timings") or {}
                res["read_n"] += t.get("prompt_n", 0)
                res["read_ms"] += t.get("prompt_ms", 0)
                res["gen_n"] += t.get("predicted_n", 0)
                res["gen_ms"] += t.get("predicted_ms", 0)
                msg = reply["choices"][0]["message"]
                messages.append(msg)
                calls = msg.get("tool_calls") or []
                if not calls:
                    answer = msg.get("content") or ""
                    break
                for c in calls:
                    res["calls"] += 1
                    try:
                        out = project.call(c["function"]["name"], json.loads(c["function"]["arguments"] or "{}"))
                    except (ValueError, KeyError, TypeError, OSError) as e:
                        out = f"error: {type(e).__name__}: {e}".replace(tmp + "/", "")
                    if out.startswith("error:"):
                        res["bad_calls"] += 1
                    messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": out[:MAX_OUTPUT]})
            if answer is None:
                res["why"] = f"no answer after {args.max_turns} turns"
            else:
                res["ok"] = bool(check(project, answer))
                if not res["ok"]:
                    res["why"] = "wrong result: " + " ".join(answer.split())[:100]
        except urllib.error.HTTPError as e:
            res["why"] = f"server error {e.code}: {e.read().decode(errors='replace')[:150]}"
        except (OSError, KeyError, ValueError) as e:
            res["why"] = f"{type(e).__name__}: {e}"
    res["seconds"] = round(time.time() - start, 1)
    res["messages"] = messages
    return res


def rate(n, ms):
    return n / ms * 1000 if ms else 0.0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:18099")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--task", action="append", choices=list(TASKS), help="run only this task (repeatable)")
    p.add_argument("--think", action="store_true", help="let the model reason first (slower)")
    p.add_argument("--temperature", type=float, default=0.3)
    p.add_argument("--max-tokens", type=int, default=2048)
    p.add_argument("--max-turns", type=int, default=12)
    p.add_argument("--timeout", type=int, default=900, help="seconds per model reply")
    p.add_argument("--label", default="", help="name stored in the results file")
    p.add_argument("--out", default="", help="results file (JSON)")
    args = p.parse_args()

    results = []
    print(f"{'TASK':<14} {'RUN':>3} {'RESULT':<6} {'TIME':>7} {'CALLS':>5} {'BAD':>3} {'READ t/s':>9} {'GEN t/s':>8}")
    for run in range(1, args.runs + 1):
        args.seed = run
        for name in args.task or TASKS:
            r = run_task(args, name)
            r["run"] = run
            results.append(r)
            print(f"{name:<14} {run:>3} {'PASS' if r['ok'] else 'FAIL':<6} {r['seconds']:>6.1f}s {r['calls']:>5} "
                  f"{r['bad_calls']:>3} {rate(r['read_n'], r['read_ms']):>9.1f} {rate(r['gen_n'], r['gen_ms']):>8.1f}"
                  + (f"  {r['why']}" if r["why"] else ""), flush=True)

    total = {k: sum(r[k] for r in results) for k in ("ok", "seconds", "read_n", "read_ms", "gen_n", "gen_ms")}
    print(f"\npassed {total['ok']}/{len(results)} | average {total['seconds'] / len(results):.1f} s per task | "
          f"reads {rate(total['read_n'], total['read_ms']):.1f} tok/s | "
          f"generates {rate(total['gen_n'], total['gen_ms']):.1f} tok/s")
    if args.out:
        meta = {"label": args.label, "think": args.think, "temperature": args.temperature, "runs": args.runs}
        Path(args.out).write_text(json.dumps({"meta": meta, "results": results}, indent=1))
        print(f"saved: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
