#!/usr/bin/env python3
"""Reject out-of-scope files and mixed artwork/editorial changes."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ARTWORK_REVIEW = "assets/profile-artwork-review.json"
QUALITY_EVALUATORS = {"scripts/verify_profile_visuals.py", "scripts/profile_release.py",
                      "scripts/verify_profile_scope.py", ".github/workflows/profile-banner.yml"}

PROFILE_ART = {
    "assets/hero.svg", "assets/hero.png", "assets/profile-artwork.md", "assets/profile-artwork-review.json",
    "assets/stitch-descent.gif", "assets/stitch-descent.png",
    "assets/stitch-resume.gif", "assets/stitch-resume.png",
    "assets/stitch-pulse.gif", "assets/stitch-pulse.png",
    "scripts/render_profile_motion.py", "scripts/verify_profile_banner.py",
    "scripts/verify_profile_visuals.py", "scripts/test_profile_visuals.py",
    "assets/social/linkedin-banner.svg",
}
BANNER_ART = {"assets/hero.svg", "assets/hero.png"}
RELEASE_TOOLS = {
    ".gitattributes", ".githooks/pre-commit", ".github/workflows/profile-banner.yml",
    "scripts/verify_profile_scope.py", "scripts/test_profile_scope.py",
}
PROFILE_ART.add("assets/profile-releases.json")
RELEASE_TOOLS.update({"scripts/profile_release.py", "scripts/test_profile_releases.py"})
# Brand copy/specification and agent preflight are governance, not a visual
# release. Their changes may be reviewed together with AGENTS guidance, but
# never confer authority to rewrite already-published artwork.
BRAND_GOVERNANCE = {
    "assets/brand-direction.v1.json", "assets/brand-production-plan.md",
    "scripts/brand_copy.py", "scripts/test_brand_copy.py",
}
RELEASE_TOOLS.update(BRAND_GOVERNANCE)
# Theme-catalog provenance is independent of public artwork releases.
THEME_PROVENANCE = {
    "assets/github-theme-baseline.v1.json",
    "docs/github-theme-provenance.md",
    "scripts/github_theme_provenance.py",
    "scripts/test_github_theme_provenance.py",
}
RELEASE_TOOLS.update(THEME_PROVENANCE)
QUALITY_EVALUATORS.add("scripts/github_theme_provenance.py")
# Profile artifact handoff and provenance are owned by this repository.
# Keep these separate from public README/media release transactions.
OWNER_NATIVE_HANDOFF = {
    "assets/profile-artifact-sources.v1.json",
    "docs/profile-artifact-consumption.md",
    "scripts/profile_artifacts.py",
    "scripts/test_profile_artifacts.py",
}
RELEASE_TOOLS.update(OWNER_NATIVE_HANDOFF)
QUALITY_EVALUATORS.add("scripts/profile_artifacts.py")
# Authenticated browser routing and host-only certification are governance,
# not an artwork release, profile secret, or a change to GitHub account security.
GITHUB_BROWSER_ACCESS = {
    "docs/github-browser-access.md",
    "scripts/github_browser_access.py",
    "scripts/test_github_browser_access.py",
}
RELEASE_TOOLS.update(GITHUB_BROWSER_ACCESS)
QUALITY_EVALUATORS.add("scripts/github_browser_access.py")
# Floor-to-finish provenance is governance, not a visual release.
FLOOR_TO_FINISH = {
    "scripts/profile_execution_receipt.py",
    "scripts/test_profile_execution_receipt.py",
    "docs/profile-execution-receipts.md",
}
RELEASE_TOOLS.update(FLOOR_TO_FINISH)
QUALITY_EVALUATORS.add("scripts/profile_execution_receipt.py")
# Executable provider-grounded mainline terminal gate, ported from MoonWake.
PROVIDER_MAINLINE = {
    "scripts/provider_grounded_mainline.py",
    "scripts/test_provider_grounded_mainline.py",
}
RELEASE_TOOLS.update(PROVIDER_MAINLINE)
QUALITY_EVALUATORS.add("scripts/provider_grounded_mainline.py")
# The accepted v15 floor and finish are pinned in one governance contract.
# Keep it separate from visual artwork so a contract edit cannot alter the release.
FLOOR_TO_FINISH_CONTRACT = {
    "docs/profile-v15-floor-to-finish.md",
}
RELEASE_TOOLS.update(FLOOR_TO_FINISH_CONTRACT)
# Specification for the next visual release. Documentation only; it grants no
# rendering or release authority and stays separate from artwork changes.
V16_CLOUD_SPEC = {
    "docs/profile-v16-cloud-traversal-spec.md",
}
RELEASE_TOOLS.update(V16_CLOUD_SPEC)
# Specification for the V17 natural-geometry release. Documentation only; it
# grants no rendering or release authority and stays separate from artwork.
V17_NATURAL_GEOMETRY_SPEC = {
    "docs/profile-v17-natural-geometry-spec.md",
}
RELEASE_TOOLS.update(V17_NATURAL_GEOMETRY_SPEC)
# V17 natural-geometry owner and verifier. Tooling and evaluators, never
# artwork or release bytes, and separate from the V17 renderer.
V17_CLOUD_OWNER = {
    "scripts/profile_cloud_motion_v17.py",
    "scripts/test_profile_cloud_motion_v17.py",
    "scripts/verify_v17_visuals.py",
    "scripts/test_verify_v17_visuals.py",
}
RELEASE_TOOLS.update(V17_CLOUD_OWNER)
QUALITY_EVALUATORS.update(V17_CLOUD_OWNER)
# Separate V17 renderer entry point. Release tooling, never a quality
# evaluator and never mixed with owner/verifier or README edits.
V17_RENDERER = {
    "scripts/render_v17_strips.py",
}
PROFILE_ART.update(V17_RENDERER)
# Deterministic V16 cloud-layer and orb-path owner plus its verifier tests.
# These are evaluator/source paths, never artwork or release bytes.
V16_CLOUD_OWNER = {
    "scripts/profile_cloud_motion.py",
    "scripts/test_profile_cloud_motion.py",
}
RELEASE_TOOLS.update(V16_CLOUD_OWNER)
QUALITY_EVALUATORS.update(V16_CLOUD_OWNER)

# Separate V16 renderer entry point. It is artwork/release tooling, not a
# quality evaluator, and must never be mixed with verifier or README edits.
V16_RENDERER = {
    "scripts/render_v16_strips.py",
}
PROFILE_ART.update(V16_RENDERER)
# Accepted V16 floor-to-finish contract and its reusable floor-to-finish
# specification. Governance only; separate from visual artwork changes.
V16_FLOOR_TO_FINISH = {
    "docs/profile-v16-floor-to-finish.md",
    "docs/profile-v16-floor-to-finish-spec.md",
}
RELEASE_TOOLS.update(V16_FLOOR_TO_FINISH)
# Cross-harness no-AI-pull-request governance. Instruction entry points, native
# hook configs, and guard tooling belong to governance only; never mix them
# with visual artwork, prototypes, README, or release records.
NO_PR_GOVERNANCE = {
    "harness/contracts/no-ai-pull-requests.v1.json",
    "docs/no-ai-pull-requests.md",
    "scripts/no_pr_governance.py",
    "scripts/test_no_pr_governance.py",
    "CLAUDE.md", "GEMINI.md",
    ".github/copilot-instructions.md",
    ".github/instructions/no-ai-pull-requests.instructions.md",
    ".cursor/rules/no-ai-pull-requests.mdc", ".cursor/hooks.json",
    ".claude/rules/no-ai-pull-requests.md", ".claude/settings.json",
    ".codex/hooks.json", ".gemini/settings.json",
    ".opencode/plugins/no-pr-governance.js",
    ".windsurf/rules/no-ai-pull-requests.md",
    ".clinerules/no-ai-pull-requests.md",
}
RELEASE_TOOLS.update(NO_PR_GOVERNANCE)
QUALITY_EVALUATORS.add("scripts/no_pr_governance.py")
# Reusable accepted-artwork generator and the never-regress V16 floor tests.
# Tooling and evaluators, never artwork or release bytes.
ARTWORK_GENERATOR = {
    "scripts/profile_art_generator.py",
    "scripts/test_profile_art_generator.py",
    "scripts/test_profile_v16_floor.py",
}
RELEASE_TOOLS.update(ARTWORK_GENERATOR)
QUALITY_EVALUATORS.update(ARTWORK_GENERATOR)
PROFILE_FILES = PROFILE_ART | RELEASE_TOOLS | {"README.md", "AGENTS.md"}
MEDIA_FILENAME = r"(?:hero\.(?:svg|png)|first-stitch\.gif|stitch-(?:opening|continuation|descent|resume|pulse)\.(?:gif|png))"
RELEASE_ID = r"v[0-9]{2,}"
ARCHIVE_PATH = re.compile(rf"assets/profile-releases/{RELEASE_ID}/(?:README\.md|assets/{MEDIA_FILENAME})")
# Review-only studies under a single prototype root. These are never production
# media paths and do not authorize README promotion or archive mutation.
PROTOTYPE_STUDY = r"[a-z0-9][a-z0-9-]{0,63}"
PROTOTYPE_SEGMENT = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
PROTOTYPE_FILE = rf"(?:{PROTOTYPE_SEGMENT}/)*{PROTOTYPE_SEGMENT}\.(?:gif|png|json|html|py|md)"
PROTOTYPE_PATH = re.compile(rf"assets/profile-prototypes/{PROTOTYPE_STUDY}/{PROTOTYPE_FILE}")
MEDIA_PREFIX = rf"assets/(?:profile-releases/{RELEASE_ID}/assets/)?"
REPOSITORIES_URL = "https://github.com/EndeavorEverlasting?tab=repositories"
NEXUS_ALT = ("Explore the projects. Build with me. Browse the public repositories, "
             "or open an issue or pull request in a project to collaborate.")
NEXUS_BLOCK = (
    rf'^<a href="{re.escape(REPOSITORIES_URL)}">\n<picture>\n'
    rf'  <source media="\(prefers-reduced-motion: reduce\)" srcset="{MEDIA_PREFIX}stitch-pulse\.png" />\n'
    rf'  <img src="{MEDIA_PREFIX}stitch-pulse\.gif" width="100%" alt="{re.escape(NEXUS_ALT)}" />\n'
    r'</picture>\n</a>[ \t]*$'
)
NEXUS_MEDIA = re.compile(NEXUS_BLOCK, re.MULTILINE)
PROFILE_MEDIA = re.compile(
    rf'(?m){NEXUS_BLOCK}|^<picture>[ \t]*\n[ \t]*<source\b[^>\n]*>\n[ \t]*'
    rf'<img\s+src="{MEDIA_PREFIX}{MEDIA_FILENAME}"[^>\n]*>\n</picture>[ \t]*$'
    rf'|^<p align="center">[ \t]*\n[ \t]*'
    rf'<img\s+src="{MEDIA_PREFIX}hero\.(?:svg|png)"[^>\n]*>\n</p>[ \t]*$'
    rf'|^<img\s+src="{MEDIA_PREFIX}first-stitch\.gif"[^>\n]*>[ \t]*$'
)


FOOTER_INVITATION = re.compile(
    rf'(?m)^<p><strong>[^<\n]+</strong>[^<\n]+'
    rf'<a href="{re.escape(REPOSITORIES_URL)}">[^<\n]+</a></p>[ \t]*\s*\Z'
)
LEGACY_NEXUS = ('<p><strong>Explore the project nexus.</strong> Your next tool may be among '
                'the pinned projects below. '
                f'<a href="{REPOSITORIES_URL}">Browse all repositories →</a></p>')


# Brand direction is owned once, in the consumer repository's JSON contract.
# The historic phrase remains an archival locator only; never issue it to a
# generator. The candidate has NOT received operator visual certification.
def brand_contract():
    path = Path("assets/brand-direction.v1.json")
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise ValueError("Canonical brand contract is missing or unreadable.") from error
    if (record.get("owner") != "EndeavorEverlasting/EndeavorEverlasting"
            or record.get("schema_version") != 1):
        raise ValueError("Unknown brand-contract authority.")
    return record


_BRAND_RECORD = brand_contract()
BRAND_SEMANTICS = {key: " / ".join(_BRAND_RECORD["value_flow"][key])
                   for key in ("input", "mechanism", "outcome")}
BRAND_SEMANTICS["output"] = BRAND_SEMANTICS.pop("outcome")
LEGACY_BRAND_HEADLINE = "Threading complexity into stability"  # immutable historical release
PREFERRED_BRAND_HEADLINE = _BRAND_RECORD["editorial"]["lead_candidate"]
PROFILE_BODY_HEADING = _BRAND_RECORD["editorial"]["profile_body_heading"]
BRAND_SUPPORTING_COPY = _BRAND_RECORD["editorial"]["existing_supporting_copy"]
# The historical GitHub subtitle must be migrated along with the H1. Before
# the next contract revision this field is absent, and the old selected lead
# equals the existing subtitle; after revision the exact old text is pinned
# in the same canonical JSON rather than inferred from the new lead.
BRAND_PREVIOUS_SUPPORTING_COPY = _BRAND_RECORD["editorial"].get(
    "previous_supporting_copy", PREFERRED_BRAND_HEADLINE
)


class ProfileScopeError(ValueError):
    pass


def readme_copy(markup):
    return [line for line in PROFILE_MEDIA.sub("", markup).splitlines() if line.strip()]


def is_exact_brand_migration(prior_readme, candidate_readme):
    """Allow only the registered two-line migration with reviewed new art.

    The existing support phrase is promoted into the headline, so the new
    companion line must also be moved in this exact same guarded transaction.
    No other editorial changes are permitted with artwork.
    """
    old = readme_copy(prior_readme)
    new = readme_copy(candidate_readme)
    before = "# " + LEGACY_BRAND_HEADLINE
    after = "# " + PREFERRED_BRAND_HEADLINE
    old_support = BRAND_PREVIOUS_SUPPORTING_COPY
    new_support = BRAND_SUPPORTING_COPY
    if (old.count(before) != 1 or old.count(old_support) != 1
            or new.count(after) != 1 or new.count(new_support) != 1):
        return False
    return [after if line == before else
            new_support if line == old_support else line for line in old] == new


def verify_changes(paths, prior_readme=None, candidate_readme=None):
    paths = set(paths)
    archive_files = {path for path in paths if ARCHIVE_PATH.fullmatch(path)}
    prototype_files = {path for path in paths if PROTOTYPE_PATH.fullmatch(path)}
    artwork = (paths & PROFILE_ART) | archive_files
    if unknown := sorted(paths - PROFILE_FILES - archive_files - prototype_files):
        raise ProfileScopeError("Unrelated paths in this profile change: " + ", ".join(unknown))
    release_paths = {path for path in paths if path.startswith("assets/")
                     and re.fullmatch(MEDIA_PREFIX + MEDIA_FILENAME, path)}
    if paths & QUALITY_EVALUATORS and (archive_files or release_paths or prototype_files
                                      or paths & {"README.md", "assets/profile-releases.json",
                                                  "scripts/render_profile_motion.py"}):
        raise ProfileScopeError("Land quality evaluator changes separately from artwork and README changes.")
    if prototype_files and (archive_files or release_paths or paths & {"README.md", "assets/profile-releases.json"}):
        raise ProfileScopeError("Keep review-only prototype assets separate from README, release, and archive changes.")
    if artwork and "AGENTS.md" in paths:
        raise ProfileScopeError("Put agent governance and artwork in separate changes.")
    if artwork and paths & BRAND_GOVERNANCE:
        raise ProfileScopeError("Land canonical brand decision/generator changes separately from visual artwork.")
    if artwork and paths & THEME_PROVENANCE:
        raise ProfileScopeError("Land theme provenance and its evaluator separately from visual artwork.")
    if artwork and paths & FLOOR_TO_FINISH:
        raise ProfileScopeError("Land floor-to-finish governance separately from visual artwork.")
    if artwork and paths & PROVIDER_MAINLINE:
        raise ProfileScopeError("Land the provider-grounded mainline gate separately from visual artwork.")
    if artwork and paths & GITHUB_BROWSER_ACCESS:
        raise ProfileScopeError("Land authenticated browser governance separately from visual artwork.")
    if (artwork or prototype_files) and paths & NO_PR_GOVERNANCE:
        raise ProfileScopeError("Land no-AI-pull-request governance separately from visual artwork and prototypes.")
    if (artwork or prototype_files) and paths & FLOOR_TO_FINISH_CONTRACT:
        raise ProfileScopeError("Land the floor-to-finish contract separately from visual artwork.")
    if (artwork or prototype_files) and paths & V16_CLOUD_SPEC:
        raise ProfileScopeError("Land the V16 cloud-traversal specification separately from visual artwork.")
    if (artwork or prototype_files) and paths & V17_NATURAL_GEOMETRY_SPEC:
        raise ProfileScopeError("Land the V17 natural-geometry specification separately from visual artwork.")
    if paths & V17_CLOUD_OWNER and paths & V17_RENDERER:
        raise ProfileScopeError("Land the V17 owner and verifier separately from the V17 renderer.")
    if (artwork or prototype_files) and paths & V16_FLOOR_TO_FINISH:
        raise ProfileScopeError("Land the V16 floor-to-finish contract and specification separately from visual artwork.")
    if "README.md" in paths and prior_readme is None:
        raise ProfileScopeError("The base README is required for scope comparison.")
    if "README.md" in paths and not candidate_readme:
        raise ProfileScopeError("The public README must remain present.")
    if artwork and "README.md" in paths:
        footer = NEXUS_MEDIA.search(candidate_readme)
        if (footer and not candidate_readme[footer.end():].strip()
                and not NEXUS_MEDIA.search(prior_readme)
                and prior_readme.rstrip().endswith(LEGACY_NEXUS)):
            prior_readme = prior_readme.rstrip().removesuffix(LEGACY_NEXUS)
        if readme_copy(prior_readme) != readme_copy(candidate_readme):
            permitted = bool(paths & BANNER_ART) and is_exact_brand_migration(prior_readme, candidate_readme)
            if not permitted:
                raise ProfileScopeError("An artwork change may only edit the README's approved media markup "
                                        "or the exact registered brand-headline migration.")


RECEIPT_POLICY_MARKER = "<!-- execution-receipt-contract:v1 -->"


def verify_agent_receipt_contract(markdown):
    """Protect the default evidence-backed agent report and authority boundary."""
    if markdown.count(RECEIPT_POLICY_MARKER) != 1:
        raise ProfileScopeError("The automatic execution receipt contract must appear once in AGENTS.md.")
    section = re.search(r"(?ms)^## Automatic execution receipt[^\n]*\n(.*?)(?=^## |\Z)", markdown)
    if not section:
        raise ProfileScopeError("Missing automatic execution receipt section in AGENTS.md.")
    body = section.group(1)
    labels = re.findall(r"(?m)^### (CHANGED|PROVED|NEXT)\s*$", body)
    if labels != ["CHANGED", "PROVED", "NEXT"]:
        raise ProfileScopeError("Automatic execution receipt requires CHANGED, PROVED, NEXT in order.")
    if not all(phrase in body for phrase in (
        "without another operator reminder", "local/uncommitted", "live-observed",
        "verification", "operator decisions", "attribution",
    )):
        raise ProfileScopeError("Automatic execution receipt lost a core evidence or authority rule.")


AUTHORSHIP_POLICY_MARKER = "<!-- floor-to-finish-authorship:v1 -->"


def verify_floor_to_finish_contract(markdown):
    """Reject silent loss of automatic, source-bound authorship/evaluation."""
    section = re.search(r"(?ms)^## Automatic execution receipt[^\n]*\n(.*?)(?=^## |\Z)", markdown)
    if markdown.count(AUTHORSHIP_POLICY_MARKER) != 1 or not section:
        raise ProfileScopeError("Floor-to-finish authorship marker missing or duplicated.")
    body = section.group(1)
    required = (
        AUTHORSHIP_POLICY_MARKER, "Every repository-related query and every sprint",
        "read-only, failed, interrupted, blocked", "actual model ID and native effort",
        "separate evidence sources", "UNKNOWN, not zero or guessed",
        "Deduplicate streamed fragments and retry events", "acceptance criteria passed/total",
        "self-assessment versus independent evaluation", "material operator interventions",
        "Missing attribution holds ranking, not safe independent engineering",
        "No self-issued trust or release approval", "outside public Git",
        "not a recursive trigger", "NOT_INSTALLED",
    )
    if not all(phrase in body for phrase in required):
        raise ProfileScopeError("Floor-to-finish authorship/evaluation contract was weakened.")


BROWSER_POLICY_MARKER = "<!-- authenticated-github-browser:v1 -->"


def verify_github_browser_contract(markdown):
    """Guard the durable browser-first access route from future silent regressions."""
    if markdown.count(BROWSER_POLICY_MARKER) != 1:
        raise ProfileScopeError("Authenticated GitHub browser policy marker missing or duplicated.")
    section = re.search(r"(?ms)^## Authenticated GitHub browser[^\n]*\n(.*?)(?=^## |\Z)", markdown)
    if not section:
        raise ProfileScopeError("Authenticated GitHub browser governance section missing.")
    body = section.group(1)
    required = (
        "open GitHub", "existing authenticated browser", "observed account",
        "no separate repository-specific login gate", "GitHub's own",
        "browser-only", "connected GitHub provider", "Do not disable",
        "docs/github-browser-access.md", "github_browser_access.py",
    )
    if not all(phrase in body for phrase in required):
        raise ProfileScopeError("Authenticated GitHub browser access contract was weakened.")


NO_PR_POLICY_MARKER = "<!-- no-ai-pull-requests:v1 -->"


def verify_no_pr_contract(markdown):
    """Reject silent loss of the highest-priority no-AI-pull-request rule."""
    if markdown.count(NO_PR_POLICY_MARKER) != 1:
        raise ProfileScopeError("No-AI-pull-request governance marker missing or duplicated in AGENTS.md.")
    section = re.search(r"(?ms)^## No AI-created pull requests[^\n]*\n(.*?)(?=^## |\Z)", markdown)
    if not section:
        raise ProfileScopeError("Missing no-AI-pull-request governance section in AGENTS.md.")
    body = section.group(1)
    required = (
        "AI harnesses and agents must not create", "pull requests",
        "existing issue", "Create a new issue only when", "Dispatch a code review",
        "direct mainline push only", "scripts/no_pr_governance.py",
        "harness/contracts/no-ai-pull-requests.v1.json",
    )
    if not all(phrase in body for phrase in required):
        raise ProfileScopeError("No-AI-pull-request governance contract was weakened.")


def verify_quality_floor(prior, candidate):
    floor = json.loads(prior).get("quality_floor")
    if floor is not None and (not candidate or json.loads(candidate).get("quality_floor") != floor):
        raise ProfileScopeError("The approved V11 quality floor is immutable.")


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="Review the index against HEAD.")
    mode.add_argument("--range", nargs=2, metavar=("BASE", "HEAD"), help="Review two exact commits.")
    args = parser.parse_args()
    try:
        base, target = ("HEAD", "") if args.staged else args.range
        if not args.staged:
            for ref in (base, target):
                if not re.fullmatch(r"[a-f0-9]{40}", ref):
                    raise ProfileScopeError("The scope check requires full commit SHAs.")
        diff = ["--cached", base] if args.staged else [base, target]
        paths = git("diff", "--name-only", "--no-renames", "-z", *diff, "--").split("\0")[:-1]
        prior = candidate = None
        if "README.md" in paths:
            prior = git("show", f"{base}:README.md")
            candidate = git("show", f"{target}:README.md")
        verify_changes(paths, prior, candidate)
        receipt_source = f"{target}:AGENTS.md" if target else ":AGENTS.md"
        verify_agent_receipt_contract(git("show", receipt_source))
        verify_no_pr_contract(git("show", receipt_source))
        verify_floor_to_finish_contract(git("show", receipt_source))
        verify_github_browser_contract(git("show", receipt_source))
        if ARTWORK_REVIEW in paths:
            prior_review = git("show", f"{base}:{ARTWORK_REVIEW}")
            exists = subprocess.run(
                ["git", "cat-file", "-e", f"{target}:{ARTWORK_REVIEW}"], capture_output=True
            ).returncode == 0
            candidate_review = git("show", f"{target}:{ARTWORK_REVIEW}") if exists else None
            verify_quality_floor(prior_review, candidate_review)
        print(f"PASS: profile scope ({len(paths)} changed paths)")
    except (ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"FAIL: {error}\n")


if __name__ == "__main__":
    main()
