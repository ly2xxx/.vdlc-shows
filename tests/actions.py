"""A small GitHub Actions for the tests: it runs a workflow's jobs in their order, with real scripts, real git and folders for the artifacts.

It knows only what the engine's workflow uses, and stops at anything else, so nothing passes unseen.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

TOKEN = re.compile(r"\s*(?:(?P<text>'(?:[^']|'')*')|(?P<number>\d+)|(?P<name>[A-Za-z_][\w-]*(?:\.(?:[A-Za-z_][\w-]*|\*))*)|(?P<sign>&&|\|\||==|!=|[!(),]))")


def load(path: Path) -> dict:
    """A workflow or an action. YAML reads the key `on` as true."""
    out = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {("on" if key is True else key): value for key, value in out.items()}


def text(value: object) -> str:
    return "" if value is None else str(value).lower() if isinstance(value, bool) else json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)


class Expression:
    """GitHub's expressions, as far as the workflow goes."""

    def __init__(self, source: str, contexts: dict):
        self.tokens, self.contexts, at = [], contexts, 0
        while source[at:].strip():
            found = TOKEN.match(source, at)
            assert found, f"can't read {source[at:]!r}"
            self.tokens.append((found.lastgroup, found[found.lastgroup]))
            at = found.end()

    def value(self) -> object:
        out = self._or()
        assert not self.tokens, self.tokens
        return out

    def _next(self, *signs: str) -> str | None:
        return self.tokens.pop(0)[1] if self.tokens and self.tokens[0][0] == "sign" and self.tokens[0][1] in signs else None

    def _or(self) -> object:
        left = self._and()
        while self._next("||"):
            right = self._and()
            left = left or right
        return left

    def _and(self) -> object:
        left = self._equal()
        while self._next("&&"):
            right = self._equal()
            left = left and right
        return left

    def _equal(self) -> object:
        left = self._one()
        while sign := self._next("==", "!="):
            same = text(left) == text(self._one())
            left = same if sign == "==" else not same
        return left

    def _one(self) -> object:
        if self._next("!"):
            return not self._one()
        if self._next("("):
            out = self._or()
            assert self._next(")")
            return out
        kind, word = self.tokens.pop(0)
        if kind == "text":
            return word[1:-1].replace("''", "'")
        if kind == "number":
            return int(word)
        assert kind == "name", word
        if self._next("("):
            values = []
            while not self._next(")"):
                values.append(self._or())
                self._next(",")
            return self._call(word, values)
        return self._context(word.split("."))

    def _context(self, path: list[str]) -> object:
        assert path[0] in self.contexts, f"no {path[0]} here"
        here = self.contexts[path[0]]
        for n, part in enumerate(path[1:], 1):
            if part == "*":
                return [Expression(".".join(["x", *path[n + 1:]]), {"x": each}).value() for each in (here or {}).values()]
            here = here.get(part) if isinstance(here, dict) else None
        return here

    def _call(self, name: str, values: list) -> object:
        if name == "always":
            return True
        if name in ("cancelled", "failure", "success"):
            return self.contexts["status"] == name
        if name == "contains":
            return values[1] in (values[0] or [])
        if name == "startsWith":
            return text(values[0]).startswith(values[1])
        return {"fromJSON": json.loads, "toJSON": lambda value: json.dumps(value, ensure_ascii=False)}[name](values[0])


def fill(source: object, contexts: dict) -> object:
    """A value of the workflow with its ${{ }} filled in."""
    if not isinstance(source, str):
        return source
    whole = re.fullmatch(r"\$\{\{((?:(?!\}\}).)*)\}\}\s*", source, re.S)
    return Expression(whole[1], contexts).value() if whole else re.sub(r"\$\{\{(.*?)\}\}", lambda found: text(Expression(found[1], contexts).value()), source, flags=re.S)


OUT_OF_TIME = 143   # a script that ends with this stands for a job that was stopped at its time limit


class Run:
    """One run. `machine` is added to each job's environment. `results` has each job's result, `pages` each job's summary, `artifacts` a folder for each artifact, `env` what each step got."""

    def __init__(self, workflow: Path, folder: Path, repository: Path, engine: Path, tools: Path, github: dict, inputs: dict, secrets: dict, variables: dict, machine: dict):
        self.flow, self.folder, self.repository, self.engine, self.tools, self.machine = load(workflow), folder, repository, engine, tools, machine
        declared = self.flow["on"]["workflow_call"]
        assert set(inputs) <= set(declared["inputs"]) and set(secrets) <= set(declared["secrets"])
        self.contexts = {"github": github, "vars": variables, "secrets": secrets,
                         "inputs": {name: inputs.get(name, one.get("default", "")) for name, one in declared["inputs"].items()}}
        self.artifacts, self.results, self.pages, self.logs, self.env, self.outputs = folder / "artifacts", {}, {}, {}, {}, {}
        self.artifacts.mkdir(parents=True)

    def start(self) -> "Run":
        for id, job in self.flow["jobs"].items():
            needs = [job["needs"]] if isinstance(job.get("needs"), str) else job.get("needs", [])
            assert set(needs) <= set(self.results), f"{id} comes before a job it needs"
            here = self.contexts | {"status": "success", "needs": {need: {"result": self.results[need], "outputs": self.outputs[need]} for need in needs}}
            condition = str(job["if"])   # every job has one: without it, a skipped job before it would skip it too
            wanted = fill(condition, here) if "${{" in condition else Expression(condition, here).value()
            self.results[id], self.outputs[id] = "skipped", {}
            if not wanted:
                continue
            books = fill(job["strategy"]["matrix"]["book"], here) if "strategy" in job else [None]
            assert books, f"{id} has an empty matrix"
            with ThreadPoolExecutor(2) as side_by_side:
                ended = list(side_by_side.map(lambda book: self._job(job, here | ({"matrix": {"book": book}} if book else {}), id), books))
            self.results[id] = next((bad for bad in ("failure", "cancelled") if bad in ended), "success")
        return self

    def _job(self, job: dict, here: dict, id: str) -> str:
        name = str(fill(job["name"], here))
        work = self.folder / re.sub(r"\W+", "-", name)
        (work / "home").mkdir(parents=True)
        (work / "temp").mkdir()
        files = {key: work / "temp" / key.lower() for key in ("GITHUB_ENV", "GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY")}
        for file in files.values():
            file.touch()
        base = {"PATH": f"{self.tools}{os.pathsep}{os.environ['PATH']}", "HOME": str(work / "home"), "RUNNER_TEMP": str(work / "temp"), "GITHUB_WORKSPACE": str(work / "studio"),
                "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"} | {key: str(path) for key, path in files.items()} | self.machine
        env = {key: text(fill(value, here)) for key, value in (self.flow.get("env") or {}).items()} | {key: text(fill(value, here)) for key, value in (job.get("env") or {}).items()}
        state = {"here": here | {"steps": {}, "status": "success", "job": {"workflow_repository": "owner/engine", "workflow_sha": "e" * 40}}, "base": base, "env": env, "files": files, "name": name,
                 "studio": work / "studio", "log": []}
        self._steps(job["steps"], state)
        self.pages[name], self.logs[name] = files["GITHUB_STEP_SUMMARY"].read_text(encoding="utf-8"), "".join(state["log"])
        assert id not in ("voice", "film", "book") or "outputs" not in job   # the languages would write over each other
        outputs = {key: text(fill(value, state["here"])) for key, value in (job.get("outputs") or {}).items()}
        self.outputs[id] = {key: value for key, value in outputs.items() if value}
        return state["here"]["status"]

    def _steps(self, steps: list[dict], state: dict) -> None:
        for step in steps:
            here, condition = state["here"] | {"env": state["env"]}, str(step.get("if", "success()"))
            wanted = Expression(condition, here).value()
            if here["status"] != "success" and not re.search(r"\w\(\)", condition) or not wanted:
                continue
            env = state["env"] | {key: text(fill(value, here)) for key, value in (step.get("env") or {}).items()}
            self.env[state["name"], step["name"]] = env
            outputs = {}
            try:
                outputs = self._script(step["run"], env, state) if "run" in step else self._action(step["uses"], {key: text(fill(value, here)) for key, value in (step.get("with") or {}).items()}, state)
                ended = "success"
            except subprocess.CalledProcessError as error:
                outputs, ended = error.output or {}, "cancelled" if error.returncode == OUT_OF_TIME else "failure"
            if "id" in step:
                here["steps"][step["id"]] = {"outputs": outputs}
            if ended != "success" and not step.get("continue-on-error"):
                state["here"]["status"] = ended

    def _script(self, script: str, env: dict, state: dict) -> dict:
        files = state["files"]
        files["GITHUB_OUTPUT"].write_text("", encoding="utf-8")
        state["studio"].mkdir(exist_ok=True)
        done = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=state["studio"], env=state["base"] | env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        state["log"].append(done.stdout + done.stderr)
        outputs = pairs(files["GITHUB_OUTPUT"].read_text(encoding="utf-8"))
        state["env"] |= pairs(files["GITHUB_ENV"].read_text(encoding="utf-8"))
        files["GITHUB_ENV"].write_text("", encoding="utf-8")
        if done.returncode:
            raise subprocess.CalledProcessError(done.returncode, "bash", outputs)
        return outputs

    def _action(self, name: str, given: dict, state: dict) -> dict:
        studio = state["studio"]
        if name.startswith("./"):
            action = load(studio / name / "action.yml")
            inputs = {key: given.get(key, one.get("default", "")) for key, one in action["inputs"].items()}
            assert set(given) <= set(inputs) and all(key in given or not one.get("required") for key, one in action["inputs"].items())
            inner = state | {"here": state["here"] | {"inputs": inputs, "steps": {}, "status": "success"}}
            self._steps(action["runs"]["steps"], inner)
            if inner["here"]["status"] == "failure":
                raise subprocess.CalledProcessError(1, name)
            return {}
        action = name.split("@")[0]
        if action == "actions/checkout":
            if given.get("path"):
                assert (given["repository"], given["ref"]) == ("owner/engine", "e" * 40)
                for part in (".github", "vdlc_shows"):   # not the whole folder: it can hold a .venv of some hundred MB
                    shutil.copytree(self.engine / part, studio / given["path"] / part, ignore=shutil.ignore_patterns("*cache*"))
            else:
                subprocess.run(["git", "clone", "-q", str(self.repository), str(studio)], check=True)
            return {}
        if action == "actions/upload-artifact":
            found = sorted(studio.glob(given["path"]))
            if not found:
                if given.get("if-no-files-found") == "ignore":
                    return {}
                assert given.get("if-no-files-found") == "error"
                raise subprocess.CalledProcessError(1, name)
            target = self.artifacts / given["name"]
            shutil.copytree(found[0], target) if found[0].is_dir() else [target.mkdir(), *(shutil.copy(file, target) for file in found)]
            return {"artifact-url": f"https://example.test/{given['name']}"}
        if action == "actions/download-artifact":
            either = re.fullmatch(r"(.*)@\((.*)\)", given.get("pattern", ""))
            wanted = [given["name"]] if "name" in given else [either[1] + part for part in either[2].split("|")] if either else [given["pattern"]]
            chosen = [one for one in sorted(self.artifacts.iterdir()) if any(fnmatch.fnmatchcase(one.name, each) for each in wanted)]
            if "name" in given and not chosen:
                raise subprocess.CalledProcessError(1, name)
            assert "name" in given or given["merge-multiple"] == "true"
            for one in chosen:
                shutil.copytree(one, studio / given.get("path", "."), dirs_exist_ok=True)
            return {}
        assert action in ("actions/setup-python", "actions/cache"), name
        return {}


def pairs(lines: str) -> dict:
    """What a step wrote for the next ones: name=value, or name<<END with several lines."""
    out, rest = {}, lines.splitlines()
    while rest:
        line = rest.pop(0)
        if found := re.fullmatch(r"([\w-]+)<<(.+)", line):
            end = rest.index(found[2])
            out[found[1]], rest = "\n".join(rest[:end]), rest[end + 1:]
        elif line:
            name, _, value = line.partition("=")
            assert re.fullmatch(r"[\w-]+", name), line
            out[name] = value
    return out
