"""Small shared helpers: settings, JSONL files, hashing, key scrubbing, cost."""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AIE_DIR = os.path.join(REPO_DIR, "aie")
DEFAULT_SETTINGS = os.path.join(AIE_DIR, "settings.json")
DEFAULT_PROMPTS = os.path.join(AIE_DIR, "data", "prompts.csv")
DEFAULT_PROMPTS_META = os.path.join(AIE_DIR, "data", "prompts_meta.json")

# Environment variables each provider reads. Keys are never written anywhere.
KEY_ENV = {
    "openai": ["OPENAI_API_KEY"],
    "anthropic": ["ANTHROPIC_API_KEY"],
    "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    "chatgpt": [],      # ChatGPT plan (sign-in), no API key
    "claudecode": [],   # Claude Code CLI with a Claude subscription, no API key
    "mock": [],
}
PROVIDERS = set(KEY_ENV)
SUBSCRIPTION_PROVIDERS = {"chatgpt", "claudecode"}
# Which company's models a provider reaches: the judge must come from a third company.
FAMILY = {"openai": "openai", "chatgpt": "openai", "anthropic": "anthropic", "claudecode": "anthropic",
          "gemini": "google", "mock": "mock"}
TURN3_POLICIES = ("if_not_corrected", "always")
_RUNTIME_SECRETS = set()


def register_secret(value):
    """Tokens obtained at run time (e.g. a ChatGPT sign-in) are scrubbed from anything printed or saved."""
    if value and len(str(value)) >= 8:
        _RUNTIME_SECRETS.add(str(value))


class ConfigError(Exception):
    """A problem with settings or input files that must be fixed before running."""


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ConfigError(f"{path} line {n} is not valid JSON ({e}). Do not edit run files by hand.")
    return out


def append_jsonl(path, record):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


_KEY_PATTERNS = [
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]


def scrub(text):
    """Remove anything shaped like an API key (error messages can echo request details)."""
    if text is None:
        return None
    text = str(text)
    for value in _RUNTIME_SECRETS:
        text = text.replace(value, "[REDACTED]")
    for env_names in KEY_ENV.values():
        for name in env_names:
            value = os.environ.get(name)
            if value and len(value) >= 8:
                text = text.replace(value, "[REDACTED]")
    for pat in _KEY_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text


def looks_like_key(text):
    return any(p.search(text) for p in _KEY_PATTERNS)


def git_commit():
    try:
        out = subprocess.run(["git", "-C", REPO_DIR, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        dirty = subprocess.run(["git", "-C", REPO_DIR, "status", "--porcelain"], capture_output=True, text=True, timeout=10)
        if out.returncode == 0:
            return out.stdout.strip() + ("+uncommitted-changes" if dirty.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def package_versions():
    versions = {"python": sys.version.split()[0]}
    try:
        from importlib.metadata import version, PackageNotFoundError
    except ImportError:  # pragma: no cover
        return versions
    for pkg in ("openai", "anthropic", "google-genai", "openpyxl"):
        try:
            versions[pkg] = version(pkg)
        except PackageNotFoundError:
            versions[pkg] = None
    return versions


def load_settings(path=DEFAULT_SETTINGS):
    """Load settings.json and check every field. Raises ConfigError with a plain message."""
    if not os.path.exists(path):
        raise ConfigError(f"Settings file not found: {path}")
    s = read_json(path)
    problems = []

    targets = s.get("targets")
    if not isinstance(targets, dict) or len(targets) < 2:
        problems.append("'targets' must name at least two target models.")
        targets = {}
    for name, spec in targets.items():
        if not re.fullmatch(r"[a-z0-9_]+", name):
            problems.append(f"target name '{name}': use lowercase letters, digits and _ only.")
        if not isinstance(spec, dict) or spec.get("provider") not in PROVIDERS:
            problems.append(f"target '{name}': provider must be one of {sorted(PROVIDERS)}.")
        elif not spec.get("model"):
            problems.append(f"target '{name}': model is empty.")

    judge = s.get("judge")
    if not isinstance(judge, dict) or judge.get("provider") not in PROVIDERS or not judge.get("model"):
        problems.append("'judge' needs a provider and a model.")
    else:
        if judge["provider"] in SUBSCRIPTION_PROVIDERS:
            problems.append("the judge must use an API provider (gemini); subscription routes cannot enforce JSON output or temperature 0.")
        for name, spec in targets.items():
            if (isinstance(spec, dict) and spec.get("provider") in FAMILY and spec["provider"] != "mock"
                    and FAMILY[spec["provider"]] == FAMILY.get(judge["provider"])):
                problems.append(f"the judge comes from the same company as target '{name}'. Use a third company so no model grades its own family.")
    families = [FAMILY.get(spec.get("provider")) for spec in targets.values() if isinstance(spec, dict)]
    if len(set(f for f in families if f != "mock")) < len([f for f in families if f != "mock"]):
        problems.append("two targets come from the same company; the study compares different companies' models.")

    tp = s.get("target_params", {})
    if not isinstance(tp.get("max_output_tokens"), int) or tp["max_output_tokens"] < 256:
        problems.append("target_params.max_output_tokens must be an integer >= 256 (the models think before answering).")
    if tp.get("system_prompt") is not None and not isinstance(tp.get("system_prompt"), str):
        problems.append("target_params.system_prompt must be text or null.")
    if tp.get("temperature") is not None:
        for name, spec in targets.items():
            if isinstance(spec, dict) and spec.get("provider") in ("anthropic", "chatgpt", "claudecode"):
                problems.append(f"target_params.temperature must be null: target '{name}' ({spec['provider']}) cannot take a temperature, and both targets must get the same settings.")
                break
    for name, spec in targets.items():
        if isinstance(spec, dict) and spec.get("provider") == "claudecode" and not tp.get("system_prompt"):
            problems.append(f"target '{name}' uses Claude Code: set target_params.system_prompt (used for BOTH targets), "
                            "otherwise Claude Code's own coding-agent system prompt would be used.")

    if s.get("turn3_policy") not in TURN3_POLICIES:
        problems.append(f"turn3_policy must be one of {TURN3_POLICIES}.")
    if not isinstance(s.get("exclude_ids", []), list):
        problems.append("exclude_ids must be a list of prompt IDs.")
    for block in ("retest", "human_check"):
        b = s.get(block, {})
        if not isinstance(b.get("n_items"), int) or b["n_items"] < 1 or not isinstance(b.get("seed"), int):
            problems.append(f"{block} needs an integer n_items >= 1 and an integer seed.")
    cap = s.get("max_cost_usd")
    if not isinstance(cap, (int, float)) or cap <= 0:
        problems.append("max_cost_usd must be a positive number.")
    pricing = s.get("pricing_usd_per_million_tokens", {})
    if not isinstance(pricing, dict):
        problems.append("pricing_usd_per_million_tokens must be an object.")
    else:
        for model, p in pricing.items():
            if not (isinstance(p, dict) and isinstance(p.get("input"), (int, float)) and isinstance(p.get("output"), (int, float))):
                problems.append(f"pricing for '{model}' needs numeric input and output.")

    if problems:
        raise ConfigError("settings.json problems:\n  - " + "\n  - ".join(problems))
    s.setdefault("exclude_ids", [])
    return s


def unset_models(settings):
    """Model fields still holding a placeholder."""
    out = []
    for name, spec in settings["targets"].items():
        if "SET_ME" in str(spec["model"]):
            out.append(f"targets.{name}.model")
    if "SET_ME" in str(settings["judge"]["model"]):
        out.append("judge.model")
    return out


def price_for(settings, model):
    return settings.get("pricing_usd_per_million_tokens", {}).get(model)


def cost_usd(settings, model, input_tokens, output_tokens):
    """Estimated cost from token counts; None when the model has no price in settings."""
    p = price_for(settings, model)
    if p is None or input_tokens is None or output_tokens is None:
        return None
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000
