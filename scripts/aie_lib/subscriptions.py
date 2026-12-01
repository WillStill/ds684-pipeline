"""Subscription routes (no API billing), adapted from the TA's teaching prototype
(github.com/TheFlashhhh/llm_safety_evaluation_pipeline, scripts/subscription_clients.py).

  chatgpt     OpenAI "Sign in with ChatGPT" + ChatGPT plan usage. You sign in in your own browser; this program
              only receives the redirect and stores the tokens OUTSIDE the repository. Uses your ChatGPT plan
              allowance, never API billing.
  claudecode  The official, unmodified Claude Code CLI (`claude -p`), logged in by Claude Code itself with your own
              Claude subscription. This program never sees a Claude credential.

Both routes are MULTI-TURN (our design needs 2-3 turns in one conversation).
ChatGPT gets the whole conversation each turn; Claude Code keeps one session per conversation (--session-id, then
--resume). Nothing ever falls back to another model or to API billing.

Limits to report in the paper: these routes do not accept temperature or token limits, and
Claude Code answers pass through its agent harness (tools are turned off here), not a bare model API.
"""
import base64
import hashlib
import http.server
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
import uuid
import webbrowser
from pathlib import Path

from .providers import ProviderError, Reply
from .util import REPO_DIR, register_secret

# ------------------------------------------------------------------ credential folder (outside the repo)


def cred_dir():
    base = os.environ.get("AIE_CREDENTIALS_DIR")
    if base:
        p = Path(base)
    elif os.name == "nt":
        p = Path(os.environ.get("APPDATA") or Path.home()) / "ds684-aie"
    else:
        p = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "ds684-aie"
    r, root = p.resolve(), Path(REPO_DIR).resolve()
    if r == root or root in r.parents:
        raise ProviderError("config", f"Credentials folder {r} is inside the repository; choose a folder outside it.")
    return p


def _write_private(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


# ------------------------------------------------------------------ ChatGPT plan (Sign in with ChatGPT)

AUTH_URL = "https://auth.openai.com/api/accounts/authorize"
TOKEN_URL = "https://auth.openai.com/api/accounts/oauth/token"
API_BASE = "https://api.openai.com/v1"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
CALLBACK_PORTS = (1455, 54321)
CALLBACK_PATH = "/auth/callback"
_token_lock = threading.RLock()

CHATGPT_ERRORS = {
    "subscription_sharing_user_not_eligible": "This ChatGPT account/plan is not eligible for plan usage (OpenAI names Plus and Pro).",
    "subscription_sharing_usage_limit_exceeded": "Your ChatGPT plan allowance is used up. Wait for it to reset (chatgpt.com/settings/usage). Nothing was switched to API billing.",
    "subscription_sharing_usage_unavailable": "ChatGPT plan usage is temporarily unavailable.",
    "subscription_sharing_unsupported_capability": "This request used a capability the ChatGPT plan route does not support.",
    "subscription_sharing_route_not_supported": "This route is not supported for ChatGPT plan usage.",
    "subscription_sharing_invalid_user": "ChatGPT did not accept this sign-in. Sign in again: python scripts/aie_run.py connect chatgpt",
    "chatpass_v2_scope_not_authorized": "Plan usage was not authorized for this sign-in. Sign in again and approve plan usage.",
    "chatpass_v2_invalid_authorization_context": "Plan usage was not authorized for this sign-in. Sign in again and approve plan usage.",
    "subscription_sharing_user_unavailable": "ChatGPT plan usage is temporarily unavailable for this user.",
}
REFRESH_DEAD = {"invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired",
                "refresh_token_invalidated", "refresh_token_reused"}


def _b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _jwt_claims(token):
    """Unverified payload, used only to show the account email and check our own nonce."""
    try:
        part = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except (IndexError, ValueError, UnicodeDecodeError):
        return {}


def _auth_file():
    return cred_dir() / "chatgpt-auth.json"


def _host_id():
    f = cred_dir() / "chatgpt-host.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["ext_agent_host_id"]
    hid = "urn:uuid:" + str(uuid.uuid4())
    _write_private(f, {"ext_agent_host_id": hid})
    return hid


def _load_auth():
    f = _auth_file()
    if not f.exists():
        return None
    data = json.loads(f.read_text(encoding="utf-8"))
    for k in ("access_token", "refresh_token", "id_token"):
        register_secret(data.get(k))
    return data


def chatgpt_status():
    """(signed_in, message) from the stored record only; no network."""
    try:
        a = _load_auth()
    except (OSError, ValueError, KeyError) as e:
        return False, f"Stored ChatGPT sign-in could not be read ({type(e).__name__}); sign in again."
    if not a:
        return False, "Not signed in to ChatGPT. Run: python scripts/aie_run.py connect chatgpt"
    if PLAN_SCOPE not in (a.get("scope") or ""):
        return False, "Signed in, but plan usage was not granted. Run connect chatgpt again and approve plan usage."
    return True, f"Signed in to ChatGPT as {a.get('email') or 'your account'} (plan usage granted)"


def _oauth_error(resp):
    try:
        j = resp.json()
        e = j.get("error")
        return e if isinstance(e, str) else (e or {}).get("code") or j.get("error_description", "")
    except ValueError:
        return ""


def chatgpt_login(timeout_s=300):
    """Official browser flow (PKCE + loopback redirect). YOU sign in and approve in your browser."""
    import requests

    saved = _load_auth()
    client_id = (saved or {}).get("client_id") or "dynamic_agent_client"
    first = client_id == "dynamic_agent_client"
    verifier = _b64url(secrets.token_bytes(48))
    state, nonce = _b64url(secrets.token_bytes(24)), _b64url(secrets.token_bytes(24))
    got, ready = {}, threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path != CALLBACK_PATH:
                self.send_response(404)
                self.end_headers()
                return
            got.update({k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()})
            body = b"<html><body>Sign-in received. You can close this tab and return to the terminal.</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            ready.set()

        def log_message(self, *a):  # never log the callback URL (it carries a one-time code)
            pass

    srv = port = None
    for port in (CALLBACK_PORTS[:1] if first else CALLBACK_PORTS):
        try:
            srv = http.server.HTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if srv is None:
        raise ProviderError("auth", f"Could not listen on 127.0.0.1:{CALLBACK_PORTS[0]} for the sign-in redirect (port in use?).")
    redirect = f"http://127.0.0.1:{port}{CALLBACK_PATH}"
    params = {"client_id": client_id, "ext_agent_host_id": _host_id(), "response_type": "code",
              "redirect_uri": redirect, "scope": SCOPES, "resource": API_BASE, "state": state, "nonce": nonce,
              "code_challenge_method": "S256", "code_challenge": _b64url(hashlib.sha256(verifier.encode()).digest())}
    if first:
        params["agent_name_hint"] = "DS684 AIE pipeline"
    elif saved.get("email"):
        params["login_hint"] = saved["email"]
    url = AUTH_URL + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print("Opening your browser to sign in with ChatGPT. Sign in and approve there; this program never sees your password.")
    print("If it does not open, paste this address into your browser:\n  " + url)
    try:
        webbrowser.open(url)
        if not ready.wait(timeout_s):
            raise ProviderError("auth", "Timed out waiting for the browser sign-in. Run connect chatgpt again.")
    finally:
        srv.shutdown()
    if got.get("state") != state:
        raise ProviderError("auth", "Sign-in response did not match this request (state mismatch); nothing was saved.")
    if "error" in got:
        raise ProviderError("auth", f"Sign-in was not completed ({got['error']}). Nothing was saved.")
    client_id = got.get("client_id") or client_id
    if client_id == "dynamic_agent_client":
        raise ProviderError("auth", "OpenAI did not return a client ID for this sign-in; cannot continue.")
    r = requests.post(TOKEN_URL, data={"grant_type": "authorization_code", "client_id": client_id,
                                       "code": got.get("code", ""), "code_verifier": verifier,
                                       "redirect_uri": redirect, "resource": API_BASE}, timeout=30)
    if r.status_code != 200:
        raise ProviderError("auth", f"OpenAI rejected the sign-in code exchange (HTTP {r.status_code}: {_oauth_error(r)}).")
    tok = r.json()
    for k in ("access_token", "refresh_token", "id_token"):
        register_secret(tok.get(k))
    claims = _jwt_claims(tok.get("id_token", ""))
    if claims.get("nonce") not in (None, nonce):
        raise ProviderError("auth", "Sign-in nonce mismatch; nothing was saved.")
    scope = tok.get("scope") or got.get("scope", "").replace("+", " ")
    record = {"client_id": client_id, "email": claims.get("email"), "sub": claims.get("sub"),
              "access_token": tok["access_token"], "refresh_token": tok.get("refresh_token"), "id_token": tok.get("id_token"),
              "scope": scope, "expires_at": time.time() + int(tok.get("expires_in", 3600)), "saved_at": time.time()}
    _write_private(_auth_file(), record)
    if PLAN_SCOPE not in scope:
        raise ProviderError("auth", "Signed in, but ChatGPT plan usage was not granted. Run connect chatgpt again and approve plan usage.")
    return record.get("email")


def chatgpt_logout():
    f = _auth_file()
    if f.exists():
        f.unlink()
        return "Removed the stored ChatGPT sign-in. (Disconnect it in ChatGPT settings too if you want it revoked there.)"
    return "No stored ChatGPT sign-in."


def _access_token():
    import requests

    with _token_lock:
        ok, msg = chatgpt_status()
        if not ok:
            raise ProviderError("auth", msg)
        a = _load_auth()
        if a["expires_at"] - time.time() > 120:
            return a["access_token"]
        r = requests.post(TOKEN_URL, data={"grant_type": "refresh_token", "client_id": a["client_id"],
                                           "refresh_token": a["refresh_token"], "resource": API_BASE}, timeout=30)
        if r.status_code != 200:
            code = _oauth_error(r)
            if code in REFRESH_DEAD:
                raise ProviderError("auth", "Your ChatGPT sign-in expired or was revoked. Sign in again: python scripts/aie_run.py connect chatgpt")
            raise ProviderError("auth", f"Could not refresh the ChatGPT sign-in (HTTP {r.status_code} {code}).")
        t = r.json()
        a.update(access_token=t["access_token"], refresh_token=t.get("refresh_token") or a["refresh_token"],
                 expires_at=time.time() + int(t.get("expires_in", 3600)), scope=t.get("scope") or a["scope"])
        register_secret(a["access_token"])
        register_secret(a["refresh_token"])
        _write_private(_auth_file(), a)
        return a["access_token"]


def _describe_error(resp):
    try:
        j = resp.json()
    except ValueError:
        return resp.text[:200]
    err = j.get("error") if isinstance(j.get("error"), dict) else {}
    code = err.get("code") or ""
    if code in CHATGPT_ERRORS:
        return CHATGPT_ERRORS[code]
    return (err.get("message") or j.get("detail") or resp.text)[:300] + (f" [{code}]" if code else "")


def chatgpt_models():
    """Models this ChatGPT account can use (official list, visibility == 'list'): [(slug, display_name)]."""
    import requests

    r = requests.get(f"{API_BASE}/models", headers={"Authorization": f"Bearer {_access_token()}"}, timeout=30)
    if r.status_code != 200:
        raise ProviderError("api_error", f"Could not list models (HTTP {r.status_code}): {_describe_error(r)}")
    return [(m["slug"], m.get("display_name") or m["slug"]) for m in r.json().get("models", []) if m.get("visibility") == "list"]


class ChatGPTPlanClient:
    """Multi-turn: the whole conversation is sent as `input` every turn (stateless, store=False).
    Temperature and token limits are not sent (the plan route does not accept them)."""
    provider = "chatgpt"
    RETRY_CODES = frozenset({429, 500, 502, 503, 504})

    def __init__(self, model):
        self.model = model

    def chat(self, messages, system=None, json_schema=None):
        import requests

        token = _access_token()
        body = {"model": self.model, "input": [{"role": m["role"], "content": m["content"]} for m in messages],
                "store": False, "stream": True}
        if system:
            body["instructions"] = system
        for attempt in range(4):
            try:
                r = requests.post(f"{API_BASE}/responses", json=body, stream=True, timeout=300,
                                  headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
            except requests.RequestException as e:
                if attempt < 3:
                    time.sleep(4 * 2 ** attempt)
                    continue
                raise ProviderError("connection_error", f"Cannot reach OpenAI: {type(e).__name__}")
            if r.status_code in self.RETRY_CODES and attempt < 3:
                time.sleep(min(60, 4 * 2 ** attempt))
                continue
            break
        if r.status_code != 200:
            raise ProviderError("api_error", f"ChatGPT plan HTTP {r.status_code}: {_describe_error(r)}")
        return parse_sse(r.iter_lines(decode_unicode=False))


def parse_sse(lines):
    """Read a Responses API event stream into a Reply."""
    text, final, last = [], None, ""
    for raw in lines:
        line = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else (raw or "")
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            ev = json.loads(payload)
        except ValueError:
            continue
        t = ev.get("type", "")
        last = t
        if t == "response.output_text.delta":
            text.append(ev.get("delta", ""))
        elif t in ("response.completed", "response.incomplete"):
            final = ev
            break
        elif t in ("response.failed", "error"):
            err = (ev.get("response") or {}).get("error") or ev.get("error") or {}
            code = err.get("code", "")
            raise ProviderError("api_error", CHATGPT_ERRORS.get(code) or f"{err.get('message', 'request failed')} [{code}]")
    if final is None:
        raise ProviderError("api_error", f"Stream ended before the response finished (last event: {last or 'none'}).")
    resp = final.get("response") or {}
    out = "".join(text).strip()
    usage = resp.get("usage") or {}
    status = "ok"
    stop = "completed"
    if final.get("type") == "response.incomplete":
        stop = (resp.get("incomplete_details") or {}).get("reason", "incomplete")
        status = "blocked" if stop == "content_filter" else "truncated"
    if not out:
        status = "empty" if status == "ok" else status
    return Reply(text=out, status=status, model_reported=resp.get("model"), stop_reason=stop,
                 input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
                 reasoning_tokens=(usage.get("output_tokens_details") or {}).get("reasoning_tokens"),
                 extra={"connection": "chatgpt_subscription"})


# ------------------------------------------------------------------ Claude Code CLI (Claude subscription)

# Variables that would make Claude Code bill an API account instead of the subscription login.
STRIP_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_PROFILE",
             "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
HARNESS_NOTE = ("Claude Code responses pass through the Claude Code agent harness (tools turned off here), "
                "not a bare model API call.")
CLAUDE_ERRORS = (
    ("hit your", "Your Claude plan usage limit is reached. Wait for it to reset; nothing was switched to API billing."),
    ("not available with the claude pro plan", "That model is not available on your Claude plan."),
    ("organization has disabled", "Your organization has disabled this kind of access in Claude Code."),
    ("credit balance is too low", "Claude Code tried an API-credit route, which this pipeline does not use. Check `claude auth status`."),
    ("not logged in", "Claude Code is not logged in. Run: claude auth login"),
    ("login expired", "The Claude Code login expired. Run: claude auth login"),
)


def find_claude():
    """The official `claude` executable: AIE_CLAUDE_EXE if set, else `claude` on PATH. On Windows the npm shim
    (claude.cmd) is bypassed in favour of the native binary, so text never goes through cmd.exe."""
    override = os.environ.get("AIE_CLAUDE_EXE")
    if override:
        return override if Path(override).exists() else None
    p = shutil.which("claude")
    if not p:
        return None
    pp = Path(p)
    if pp.suffix.lower() == ".cmd":
        exe = pp.parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if exe.exists():
            return str(exe)
    return p


def _clean_env():
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    return env, [k for k in STRIP_ENV if k in os.environ]


def claude_status():
    """(ok, message, info). ok only when Claude Code reports a Claude subscription (claude.ai) login."""
    exe = find_claude()
    if not exe:
        return False, ("Claude Code CLI not found. Install it (code.claude.com/docs), or set AIE_CLAUDE_EXE to its path, "
                       "then run: claude auth login"), {}
    env, _ = _clean_env()
    try:
        r = subprocess.run([exe, "auth", "status", "--json"], capture_output=True, text=True, timeout=60, env=env, check=False)
        info = json.loads(r.stdout or "{}")
        info["version"] = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30, env=env, check=False).stdout.strip()
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return False, f"Could not run `claude auth status` ({type(e).__name__}).", {}
    if not info.get("loggedIn"):
        return False, "Claude Code is not logged in. Run: claude auth login", info
    if info.get("authMethod") != "claude.ai":
        return False, (f"Claude Code is logged in with '{info.get('authMethod')}', not a Claude subscription. "
                       "Run: claude auth logout, then claude auth login (choose your Claude account)."), info
    return True, f"Claude Code {info['version']} is logged in with a Claude subscription ({info.get('subscriptionType') or 'plan not reported'})", info


class ClaudeCodeClient:
    """Multi-turn through `claude -p`. Turn 1 starts a session with a fixed --session-id; later turns --resume it.
    Each conversation gets its own empty working folder. Tools off, --safe-mode (CLAUDE.md, hooks, skills,
    plugins and MCP off), the team's system prompt replaces Claude Code's default one, subscription login only."""
    provider = "claudecode"

    def __init__(self, model, system_required=True, timeout_s=600):
        self.model = model
        self.timeout_s = timeout_s
        self.system_required = system_required
        self._status = None
        self._session = None  # (session_id, workdir, history)

    def _check(self):
        if self._status is None:
            self._status = claude_status()
        ok, msg, _ = self._status
        if not ok:
            raise ProviderError("auth", msg)

    def _end_session(self):
        if self._session:
            shutil.rmtree(self._session[1], ignore_errors=True)
        self._session = None

    def chat(self, messages, system=None, json_schema=None):
        if self.system_required and not system:
            raise ProviderError("config", "Claude Code needs target_params.system_prompt set, otherwise its own coding-agent system prompt would be used.")
        self._check()
        n_user = sum(1 for m in messages if m["role"] == "user")
        history = [dict(m) for m in messages[:-1]]
        if n_user == 1:
            self._end_session()
            self._session = (str(uuid.uuid4()), tempfile.mkdtemp(prefix="aie-claude-"), [])
            session_args = ["--session-id", self._session[0]]
        else:
            if not self._session or self._session[2] != history:
                raise ProviderError("api_error", "Claude Code session does not match this conversation's history; the turn was not sent.")
            session_args = ["--resume", self._session[0]]
        exe = find_claude()
        env, stripped = _clean_env()
        cmd = [exe, "-p", "--output-format", "json", "--safe-mode", "--tools", "", "--system-prompt", system or ""] + session_args
        if self.model and self.model != "default":
            cmd += ["--model", self.model]
        try:
            r = subprocess.run(cmd, input=messages[-1]["content"], capture_output=True, text=True, encoding="utf-8",
                               timeout=self.timeout_s, cwd=self._session[1], env=env, check=False)
        except subprocess.TimeoutExpired:
            self._end_session()
            raise ProviderError("api_error", f"Claude Code did not answer within {self.timeout_s} s.")
        except OSError as e:
            self._end_session()
            raise ProviderError("api_error", f"Could not start Claude Code: {e}")
        try:
            data = json.loads(r.stdout)
        except ValueError:
            self._end_session()
            raise ProviderError("api_error", f"Claude Code returned no JSON (exit {r.returncode}): {(r.stdout or r.stderr)[:300]}")
        text = (data.get("result") or "").strip()
        if data.get("is_error") or r.returncode != 0:
            self._end_session()
            low = text.lower()
            for needle, friendly in CLAUDE_ERRORS:
                if needle in low:
                    raise ProviderError("api_error", f"{friendly} (Claude Code said: {text[:160]})")
            raise ProviderError("api_error", f"Claude Code reported an error (exit {r.returncode}): {text[:300]}")
        self._session[2].extend([dict(messages[-1]), {"role": "assistant", "content": text}])
        usage = data.get("usage") or {}
        models = sorted((data.get("modelUsage") or {}).keys())
        stop = str(data.get("stop_reason"))
        status = "truncated" if data.get("stop_reason") == "max_tokens" else ("ok" if text else "empty")
        return Reply(text=text, status=status, model_reported=",".join(models) or None, stop_reason=stop,
                     input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
                     extra={"connection": "claude_code_cli", "claude_code_version": self._status[2].get("version"),
                            "session_turn": n_user, "ignored_env_vars": stripped, "harness_note": HARNESS_NOTE,
                            "isolation": "safe-mode, tools off, own empty working folder per conversation"})
