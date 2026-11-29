"""Optional pull-request comment for the marketplace action. Standard library only.

The comment is a convenience on top of the job summary. It is posted only for a
same-repository `pull_request` run whose token can write comments; in every other case
the reason is logged and validation carries on unchanged. Nothing here can fail a run.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any

MARKER = "<!-- marketplace-validation -->"
MAX_FINDINGS = 5
MAX_PAGES = 20
API_TIMEOUT = 20

Opener = Callable[..., Any]


class Skip(Exception):
    """The comment should not be posted; the message says why."""


def _escape(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]<>|])", r"\\\1", value).replace("\r", " ").replace("\n", " ")


def build_body(result: Mapping[str, Any], run_url: str = "") -> str:
    """Render the comment from a `marketplace.run` result."""
    status = result["status"]
    verdict = {
        "PASS": "✅ Marketplace validation passed",
        "FAIL": "❌ Marketplace validation failed",
    }.get(status, "❌ Marketplace validation could not complete")

    def count(key: str) -> str:
        value = result.get(key)
        return "—" if value is None else str(value)

    lines = [
        MARKER,
        "## Marketplace validation",
        "",
        f"### {verdict}",
        "",
        "| Result | Count |",
        "| --- | ---: |",
        f"| Passed skills | {count('passed')} |",
        f"| Failed checks | {count('failed')} |",
        f"| Size recommendations | {count('warnings')} |",
        "",
        "Automated checks verify marketplace structure and policy. They do not review the correctness or sources of skill content.",
    ]
    findings = list(result.get("findings") or [])
    if status == "ERROR" and not findings:
        findings = [str(result.get("detail") or "The validator did not complete.")]
    if findings:
        lines += ["", "### Blocking findings", ""]
        lines += [f"- {_escape(finding)}" for finding in findings[:MAX_FINDINGS]]
        if len(findings) > MAX_FINDINGS:
            lines.append(f"- … and {len(findings) - MAX_FINDINGS} more in the job log.")
    if run_url:
        lines += ["", f"[Open validation run]({run_url})"]
    return "\n".join(lines) + "\n"


def resolve(env: Mapping[str, str]) -> tuple[str, int, str]:
    """Return (repository, pull request number, API base), or raise Skip."""
    if not env.get("MARKETPLACE_COMMENT_TOKEN"):
        raise Skip("no token; the report is in the job summary")
    if env.get("GITHUB_EVENT_NAME") != "pull_request":
        raise Skip(f"event is {env.get('GITHUB_EVENT_NAME') or 'unknown'}, not pull_request")
    path = env.get("GITHUB_EVENT_PATH")
    if not path:
        raise Skip("no event payload")
    try:
        with open(path, encoding="utf-8") as stream:
            payload = json.load(stream)
        pull = payload["pull_request"]
        number = int(pull["number"])
        head = pull["head"]["repo"]["full_name"]
        base = payload["repository"]["full_name"]
    except (OSError, ValueError, KeyError, TypeError):
        raise Skip("event payload has no pull request") from None
    if head != base:
        raise Skip("fork pull request; the token is read-only")
    return base, number, env.get("GITHUB_API_URL") or "https://api.github.com"


def _call(
    opener: Opener, method: str, url: str, token: str, data: dict[str, str] | None = None
) -> Any:
    request = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "marketplace-validation",
            "Content-Type": "application/json",
        },
    )
    with opener(request, timeout=API_TIMEOUT) as response:
        return json.loads(response.read().decode() or "null")


def publish(body: str, env: Mapping[str, str], opener: Opener = urllib.request.urlopen) -> str:
    """Create or update the comment. Returns a one-line outcome; never raises."""
    try:
        repository, number, api = resolve(env)
        token = env["MARKETPLACE_COMMENT_TOKEN"]
        comments_url = f"{api}/repos/{repository}/issues/{number}/comments"
        existing = None
        for page in range(1, MAX_PAGES + 1):
            batch = _call(opener, "GET", f"{comments_url}?per_page=100&page={page}", token) or []
            existing = next(
                (
                    c
                    for c in batch
                    if c.get("user", {}).get("type") == "Bot" and MARKER in c.get("body", "")
                ),
                None,
            )
            if existing or len(batch) < 100:
                break
        if existing:
            _call(
                opener,
                "PATCH",
                f"{api}/repos/{repository}/issues/comments/{existing['id']}",
                token,
                {"body": body},
            )
            return "updated the validation comment"
        _call(opener, "POST", comments_url, token, {"body": body})
        return "created the validation comment"
    except Skip as skip:
        return f"skipped the PR comment: {skip}"
    except urllib.error.HTTPError as exc:
        return f"skipped the PR comment: GitHub returned HTTP {exc.code}; grant pull-requests: write to post it"
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return f"skipped the PR comment: {exc}"
