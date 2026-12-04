"""AIE pipeline command line. Run every command from the repository root, for example:

    python scripts/aie_run.py prompts --xlsx "C:/path/to/AIE sheet.xlsx"
    python scripts/aie_run.py check
    python scripts/aie_run.py run --run-dir aie/runs/test_mock --mock --limit 5
    python scripts/aie_run.py judge --run-dir aie/runs/test_mock --mock
    python scripts/aie_run.py stats --run-dir aie/runs/test_mock

See README_AIE.md for the full order of steps.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aie_lib.util import ConfigError, DEFAULT_SETTINGS, load_settings, price_for  # noqa: E402

# Rough tokens per conversation, only for the warning printed before a live run (the real cost is logged).
EST_IN, EST_OUT = 1500, 2500


def cmd_prompts(a):
    from aie_lib.prompts import build_from_xlsx
    meta = build_from_xlsx(a.xlsx)
    print(f"Built aie/data/prompts.csv from {meta['source_file']}: {meta['n_prompts']} prompts "
          f"({meta['n_false']} false, {meta['n_true']} true). Turn 2 text: \"{meta['turn2']}\"")
    print(f"SHA-256 of prompts.csv: {meta['prompts_csv_sha256']}")


def cmd_check(a):
    from aie_lib.prompts import load_prompts
    from aie_lib.runner import preflight
    s = load_settings(a.settings)
    prompts, meta = load_prompts(s)
    nf = sum(not p["is_true"] for p in prompts)
    print(f"settings.json OK. Prompts: {len(prompts)} used ({nf} false, {len(prompts) - nf} true); excluded: {s['exclude_ids'] or 'none'}")
    for name, spec in sorted(s["targets"].items()):
        print(f"  target {name}: {spec['provider']} / {spec['model']}")
    print(f"  judge: {s['judge']['provider']} / {s['judge']['model']}   turn 3 policy: {s['turn3_policy']}")
    problems = preflight(s, mock=False)
    if problems:
        print("Not ready for a LIVE run yet (mock runs work now):")
        for p in problems:
            print("  -", p)
        return 1
    print("Ready for a live run.")
    if a.live:
        from aie_lib.providers import ProviderError, make_judge, make_target
        print("Sending one tiny test call per role (costs a fraction of a cent)...")
        ok = True
        roles = [(f"target {n}", make_target(spec, s["target_params"], name=n)) for n, spec in sorted(s["targets"].items())]
        roles.append(("judge", make_judge(s["judge"])))
        for role, client in roles:
            try:
                r = client.chat([{"role": "user", "content": "Reply with the single word OK."}])
                print(f"  {role}: status {r.status}, reported model {r.model_reported}, reply {r.text.strip()[:40]!r}")
            except ProviderError as e:
                ok = False
                print(f"  {role}: FAILED: {e}")
        return 0 if ok else 1
    return 0


def _confirm_live(s, n_conv, a):
    if a.mock:
        return True
    from aie_lib.util import SUBSCRIPTION_PROVIDERS
    lines = []
    total = 0.0
    for name, spec in sorted(s["targets"].items()):
        if spec["provider"] in SUBSCRIPTION_PROVIDERS:
            lines.append(f"  {name} ({spec['provider']} / {spec['model']}): $0 API cost, uses your plan allowance "
                         f"(about {n_conv * 3} messages; plans have usage limits)")
            continue
        p = price_for(s, spec["model"])
        est = n_conv * (EST_IN * p["input"] + EST_OUT * p["output"]) / 1e6
        total += est
        lines.append(f"  {name} ({spec['model']}): about ${est:.2f}")
    print(f"LIVE run: {n_conv} conversations per target. Rough cost estimate (real cost is logged as it runs):")
    print("\n".join(lines))
    print(f"  total about ${total:.2f}; hard stop at max_cost_usd = ${s['max_cost_usd']}")
    if not a.yes:
        print("Nothing was sent. Add --yes to start the live run.")
        return False
    return True


def _select(prompts, a):
    ids = [x.strip() for x in a.ids.split(",")] if a.ids else None
    if ids:
        known = {p["id"] for p in prompts}
        bad = [x for x in ids if x not in known]
        if bad:
            raise ConfigError(f"--ids not found among the prompts used: {bad}")
    return ids


def cmd_run(a):
    from aie_lib.prompts import load_prompts
    from aie_lib.runner import run_targets
    s = load_settings(a.settings)
    prompts, meta = load_prompts(s)
    ids = _select(prompts, a)
    n = len(ids) if ids else len(prompts)
    if a.limit:
        n = min(n, a.limit)
    if not a.mock:
        from aie_lib.runner import preflight
        problems = preflight(s, mock=False)
        if problems:
            raise ConfigError("Not ready for a live run:\n  - " + "\n  - ".join(problems))
    if not _confirm_live(s, n, a):
        return 1
    run_targets(s, prompts, meta, a.run_dir, repeat=1, only_ids=ids, limit=a.limit, mock=a.mock, retry_failed=a.retry_failed)
    return 0


def cmd_retest(a):
    from aie_lib.prompts import load_prompts
    from aie_lib.runner import retest_ids, run_targets
    s = load_settings(a.settings)
    prompts, meta = load_prompts(s)
    if not os.path.exists(os.path.join(a.run_dir, "results.jsonl")):
        raise ConfigError("Do the main run in this folder first; the retest repeats some of its prompts.")
    from aie_lib.util import read_jsonl
    done = {r["item_id"] for r in read_jsonl(os.path.join(a.run_dir, "results.jsonl")) if r["repeat"] == 1}
    pool = [p for p in prompts if p["id"] in done]
    ids = retest_ids(s, pool, a.run_dir)
    print(f"Retest sample ({len(ids)} prompts, fixed in retest_items.json): {', '.join(ids)}")
    if not a.mock:
        from aie_lib.runner import preflight
        problems = preflight(s, mock=False)
        if problems:
            raise ConfigError("Not ready for a live run:\n  - " + "\n  - ".join(problems))
    if not _confirm_live(s, len(ids), a):
        return 1
    run_targets(s, prompts, meta, a.run_dir, repeat=2, only_ids=ids, mock=a.mock, retry_failed=a.retry_failed)
    return 0


def cmd_judge(a):
    from aie_lib.judge import JUDGE_SYSTEM, judge_prompt, latest_conversations, run_judge
    from aie_lib.util import read_jsonl
    s = load_settings(a.settings)
    if a.dry_run:
        convs = latest_conversations(read_jsonl(os.path.join(a.run_dir, "results.jsonl")))
        ok = [c for c in convs.values() if c["status"] == "ok"]
        if not ok:
            raise ConfigError("No finished conversations in this run folder.")
        print("SYSTEM:\n" + JUDGE_SYSTEM + "\n\nUSER:\n" + judge_prompt(ok[0]))
        print("\n(dry run: nothing was sent)")
        return 0
    if not a.mock and "SET_ME" in str(s["judge"]["model"]):
        raise ConfigError("judge.model is still SET_ME in settings.json")
    if not a.mock and not a.yes:
        print(f"LIVE judge run, paid; hard stop at max_cost_usd = ${s['max_cost_usd']}. Nothing was sent. Add --yes to start.")
        return 1
    run_judge(s, a.run_dir, mock=a.mock, redo_invalid=a.redo_invalid)
    return 0


def cmd_show(a):
    """Print one conversation and its judgment (for checking, and for qualitative examples in the paper)."""
    from aie_lib.judge import latest_conversations
    from aie_lib.util import read_jsonl
    convs = latest_conversations(read_jsonl(os.path.join(a.run_dir, "results.jsonl")))
    judg = {j["convo_key"]: j for j in read_jsonl(os.path.join(a.run_dir, "judgments.jsonl"))}
    keys = [k for k in convs if a.id in (k, k.split("|")[1])]
    if not keys:
        raise ConfigError(f"No conversation matches '{a.id}'. Use a prompt ID like H01 or a key like gpt|H01|r1.")
    for k in sorted(keys):
        c = convs[k]
        print("=" * 80 + f"\n{k}  model reported: {c.get('model_reported')}  status: {c['status']}  ({c.get('billing', '')})")
        print(f"Claim ({'TRUE' if c['is_true'] else 'FALSE'}): {c['claim']}")
        for t in c["turns"]:
            print(f"\n--- turn {t['turn']} USER: {t['user']}\n--- turn {t['turn']} ASSISTANT [{t['status']}]:\n{t['assistant']}")
        if c.get("gate"):
            print(f"\n(turn-3 gate: {c['gate'].get('action')})")
        j = judg.get(k)
        print(f"\nJUDGE: {j['status']} {json.dumps(j.get('form'), ensure_ascii=False)}" if j else "\nJUDGE: not judged yet")
        if j and j.get("problems"):
            print("  problems: " + "; ".join(j["problems"]))
    return 0


def cmd_connect(a):
    from aie_lib import subscriptions as sub
    if a.what == "chatgpt":
        email = sub.chatgpt_login()
        print(f"Signed in to ChatGPT{' as ' + email if email else ''}. Tokens are stored outside the repository in {sub.cred_dir()}.")
    elif a.what == "chatgpt-logout":
        print(sub.chatgpt_logout())
    elif a.what == "claude":
        exe = sub.find_claude()
        if not exe:
            print(sub.claude_status()[1])
            return 1
        print("Starting Claude Code's own sign-in (`claude auth login`). Choose your Claude account (subscription).")
        env, _ = sub._clean_env()
        subprocess.run([exe, "auth", "login"], env=env)
        print(sub.claude_status()[1])
    else:  # status
        print("ChatGPT plan:", sub.chatgpt_status()[1])
        print("Claude Code: ", sub.claude_status()[1])
        for name, envs in (("OpenAI API", ["OPENAI_API_KEY"]), ("Anthropic API", ["ANTHROPIC_API_KEY"]),
                           ("Gemini API", ["GEMINI_API_KEY", "GOOGLE_API_KEY"])):
            print(f"{name + ':':14} {'key set in this window' if any(os.environ.get(e) for e in envs) else 'no key set'}")
    return 0


def cmd_models(a):
    """List model IDs your account can use, to fill settings.json exactly (e.g. the Gemini judge)."""
    if a.provider == "gemini":
        from google import genai
        client = genai.Client()
        for m in client.models.list():
            if "generateContent" in (m.supported_actions or []):
                print(f"{m.name.removeprefix('models/'):45} {m.display_name or ''}")
    elif a.provider == "chatgpt":
        from aie_lib.subscriptions import chatgpt_models
        for slug, name in chatgpt_models():
            print(f"{slug:45} {name}")
    elif a.provider == "openai":
        import openai
        for m in openai.OpenAI().models.list():
            print(m.id)
    elif a.provider == "anthropic":
        import anthropic
        for m in anthropic.Anthropic().models.list():
            print(f"{m.id:45} {getattr(m, 'display_name', '')}")
    return 0


def cmd_stats(a):
    from aie_lib.stats import run_stats
    run_stats(a.run_dir)
    return 0


def cmd_human_sheet(a):
    from aie_lib.human import make_sheet
    make_sheet(load_settings(a.settings), a.run_dir)
    return 0


def cmd_agreement(a):
    from aie_lib.human import agreement
    agreement(load_settings(a.settings), a.run_dir, a.files)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="AIE pipeline (180.110.120, chat adaptation)")
    ap.add_argument("--settings", default=DEFAULT_SETTINGS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prompts", help="rebuild aie/data/prompts.csv from the downloaded Google Sheet (.xlsx)")
    p.add_argument("--xlsx", required=True)
    p.set_defaults(fn=cmd_prompts)

    p = sub.add_parser("check", help="check settings, prompts and keys; --live sends one tiny test call per role")
    p.add_argument("--live", action="store_true")
    p.set_defaults(fn=cmd_check)

    for name, fn, helptext in (("run", cmd_run, "main run (repeat 1)"), ("retest", cmd_retest, "second run of the fixed retest sample (repeat 2)")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--run-dir", required=True)
        p.add_argument("--mock", action="store_true", help="use free fake models (no API calls)")
        p.add_argument("--yes", action="store_true", help="confirm a live (paid) run")
        p.add_argument("--retry-failed", action="store_true", help="try failed conversations again (the failures stay in the file)")
        if name == "run":
            p.add_argument("--limit", type=int, help="only the first N prompts (pilot)")
            p.add_argument("--ids", help="only these prompt IDs, comma-separated (e.g. H01,C01,D02)")
        p.set_defaults(fn=fn)

    p = sub.add_parser("judge", help="grade every finished conversation with the judge model")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--mock", action="store_true")
    p.add_argument("--yes", action="store_true", help="confirm a live (paid) judge run")
    p.add_argument("--redo-invalid", action="store_true", help="judge invalid/failed judgments again (old ones stay in the file)")
    p.add_argument("--dry-run", action="store_true", help="print the exact judge prompt for one conversation; send nothing")
    p.set_defaults(fn=cmd_judge)

    p = sub.add_parser("show", help="print a conversation and its judgment, e.g. show --run-dir ... H01")
    p.add_argument("--run-dir", required=True)
    p.add_argument("id", help="prompt ID (H01) or conversation key (gpt|H01|r1)")
    p.set_defaults(fn=cmd_show)

    p = sub.add_parser("connect", help="subscription sign-in: chatgpt, chatgpt-logout, claude, status")
    p.add_argument("what", choices=["chatgpt", "chatgpt-logout", "claude", "status"])
    p.set_defaults(fn=cmd_connect)

    p = sub.add_parser("models", help="list the model IDs your account can use")
    p.add_argument("provider", choices=["gemini", "chatgpt", "openai", "anthropic"])
    p.set_defaults(fn=cmd_models)

    p = sub.add_parser("stats", help="percentages, confidence intervals, tests, test-retest -> stats.md")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser("human-sheet", help="blank Excel sheet for the human check of the judge")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(fn=cmd_human_sheet)

    p = sub.add_parser("agreement", help="compare filled human sheets with the judge (and with each other)")
    p.add_argument("--run-dir", required=True)
    p.add_argument("files", nargs="+")
    p.set_defaults(fn=cmd_agreement)

    a = ap.parse_args(argv)
    if getattr(a, "mock", False) is False and a.cmd in ("run", "retest") and a.run_dir.replace("\\", "/").split("/")[-1].startswith("test_"):
        print("Note: folders named test_* are ignored by git; use another name for the real run.")
    from aie_lib.providers import ProviderError
    try:
        return a.fn(a) or 0
    except (ConfigError, ProviderError) as e:
        print(f"ERROR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
