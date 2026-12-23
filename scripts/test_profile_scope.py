"""Regression cases for the pre-commit and CI profile scope gate."""
import json
from pathlib import Path
import unittest

from verify_profile_scope import LEGACY_NEXUS, NEXUS_ALT, REPOSITORIES_URL
from verify_profile_scope import (LEGACY_BRAND_HEADLINE, PREFERRED_BRAND_HEADLINE,
                                  BRAND_PREVIOUS_SUPPORTING_COPY, BRAND_SUPPORTING_COPY,
                                  BRAND_SEMANTICS, PROTOTYPE_PATH, ProfileScopeError,
                                  verify_changes, verify_quality_floor,
                                  verify_agent_receipt_contract,
                                  verify_github_browser_contract,
                                  verify_no_pr_contract)


class ProfileScopeTests(unittest.TestCase):
    def test_floor_to_finish_policy_survives_future_edits(self):
        from verify_profile_scope import verify_floor_to_finish_contract
        agents = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        verify_floor_to_finish_contract(agents)
        for phrase in ("Every repository-related query and every sprint",
                       "actual model ID and native effort", "separate evidence sources",
                       "UNKNOWN, not zero or guessed", "self-assessment versus independent evaluation",
                       "material operator interventions", "not a recursive trigger",
                       "No self-issued trust or release approval", "outside public Git", "NOT_INSTALLED"):
            with self.subTest(phrase=phrase), self.assertRaisesRegex(ProfileScopeError, "Floor-to-finish"):
                verify_floor_to_finish_contract(agents.replace(phrase, "REMOVED"))
        with self.assertRaisesRegex(ProfileScopeError, "Floor-to-finish"):
            verify_floor_to_finish_contract(agents + "\n<!-- floor-to-finish-authorship:v1 -->")

    def test_floor_to_finish_adapter_is_not_artwork_release(self):
        from verify_profile_scope import FLOOR_TO_FINISH
        verify_changes(FLOOR_TO_FINISH | {"AGENTS.md"})
        for path in ("README.md", "assets/profile-releases/v13/assets/hero.png", "assets/social/linkedin-banner.svg"):
            with self.subTest(path=path), self.assertRaisesRegex(ProfileScopeError, "separate"):
                verify_changes(FLOOR_TO_FINISH | {path}, "# Original", "# Changed")
        with self.assertRaisesRegex(ProfileScopeError, "Unrelated paths"):
            verify_changes(FLOOR_TO_FINISH | {"private-session.jsonl"})

    def test_provider_grounded_mainline_gate_is_admitted_and_separate(self):
        from verify_profile_scope import PROVIDER_MAINLINE
        self.assertEqual(PROVIDER_MAINLINE, {
            "scripts/provider_grounded_mainline.py",
            "scripts/test_provider_grounded_mainline.py",
        })
        verify_changes(PROVIDER_MAINLINE | {"AGENTS.md"})
        for path in ("assets/hero.png", "README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(ProfileScopeError, "separate"):
                verify_changes(PROVIDER_MAINLINE | {path}, "# Original", "# Changed")

    def test_admits_owner_native_private_artifact_lifecycle_without_artwork_release(self):
        allowed = {
            "assets/profile-artifact-sources.v1.json",
            "docs/profile-artifact-consumption.md",
            "scripts/profile_artifacts.py",
            "scripts/test_profile_artifacts.py",
            "AGENTS.md",
            ".github/workflows/profile-banner.yml",
            "scripts/verify_profile_scope.py",
        }
        verify_changes(allowed)
        with self.assertRaisesRegex(ProfileScopeError, "Land quality evaluator changes separately"):
            verify_changes(allowed | {"README.md"}, "# original", "# proposed")
        with self.assertRaisesRegex(ProfileScopeError, "Unrelated paths"):
            verify_changes(allowed | {"assets/private-browser-screenshot.png"})

    def test_no_ai_pull_request_contract_is_default_and_immutable(self):
        agents = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        verify_no_pr_contract(agents)
        for phrase in ("AI harnesses and agents must not create", "existing issue",
                       "Create a new issue only when", "Dispatch a code review",
                       "direct mainline push only", "scripts/no_pr_governance.py"):
            with self.subTest(phrase=phrase), self.assertRaisesRegex(ProfileScopeError, "No-AI-pull-request"):
                verify_no_pr_contract(agents.replace(phrase, "REMOVED"))
        with self.assertRaisesRegex(ProfileScopeError, "marker"):
            verify_no_pr_contract(agents + "\n<!-- no-ai-pull-requests:v1 -->")

    def test_no_pr_governance_entry_points_admitted_but_separate_from_artwork(self):
        from verify_profile_scope import NO_PR_GOVERNANCE
        for path in ("scripts/no_pr_governance.py", "harness/contracts/no-ai-pull-requests.v1.json",
                     ".claude/settings.json", ".cursor/hooks.json", ".codex/hooks.json",
                     ".gemini/settings.json", ".opencode/plugins/no-pr-governance.js",
                     "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md"):
            self.assertIn(path, NO_PR_GOVERNANCE)
        verify_changes(NO_PR_GOVERNANCE | {"AGENTS.md", "scripts/verify_profile_scope.py",
                                            "scripts/test_profile_scope.py"})
        for path in ("assets/hero.png", "assets/profile-releases/v16/assets/stitch-pulse.gif",
                     "assets/profile-prototypes/art-evolution-comparison-20261213/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(ProfileScopeError, "separately"):
                verify_changes(NO_PR_GOVERNANCE | {path})
        with self.assertRaisesRegex(ProfileScopeError, "Land quality evaluator changes separately"):
            verify_changes(NO_PR_GOVERNANCE | {"README.md"}, "# Original", "# Changed")

    def test_authenticated_browser_contract_is_default_and_immutable(self):
        agents = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        verify_github_browser_contract(agents)
        variants = (
            agents.replace("<!-- authenticated-github-browser:v1 -->", ""),
            agents.replace("open GitHub", "open GitLab"),
            agents.replace("existing authenticated browser", "new anonymous browser"),
            agents.replace("observed account", "assumed account"),
            agents.replace("no separate repository-specific login gate", "new password request"),
            agents.replace("Do not disable", "Disable"),
            agents.replace("connected GitHub provider", "ask operator to install auth"),
            agents.replace("browser-only", "claim browser-certified"),
        )
        for altered in variants:
            with self.subTest(altered=altered[-250:]), self.assertRaisesRegex(
                    ProfileScopeError, "Authenticated GitHub browser"):
                verify_github_browser_contract(altered)

    def test_authenticated_browser_tools_admitted_without_releasing_artwork(self):
        from verify_profile_scope import GITHUB_BROWSER_ACCESS
        self.assertEqual(GITHUB_BROWSER_ACCESS, {
            "docs/github-browser-access.md",
            "scripts/github_browser_access.py",
            "scripts/test_github_browser_access.py",
        })
        verify_changes(GITHUB_BROWSER_ACCESS | {"AGENTS.md"})
        for path in ("assets/hero.png", "assets/profile-releases/v13/assets/hero.png"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "separate"):
                verify_changes(GITHUB_BROWSER_ACCESS | {path})
        with self.assertRaisesRegex(ProfileScopeError, "Land quality evaluator changes separately"):
            verify_changes(GITHUB_BROWSER_ACCESS | {"README.md"}, "# Original", "# Changed")

    def test_automatic_execution_receipt_contract(self):
        agents = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        verify_agent_receipt_contract(agents)
        for altered in (
            agents.replace("<!-- execution-receipt-contract:v1 -->", ""),
            agents.replace("### PROVED", "### THOUGHT"),
            agents.replace("### CHANGED", "### TEMP").replace("### NEXT", "### CHANGED").replace("### TEMP", "### NEXT"),
            agents.replace("without another operator reminder", "when asked"),
            agents.replace("live-observed", "live"),
            agents.replace("operator decisions", "routine decisions"),
        ):
            with self.subTest(altered=altered[:120]), self.assertRaisesRegex(
                ProfileScopeError, "automatic execution receipt|Automatic execution receipt"
            ):
                verify_agent_receipt_contract(altered)

    def test_allows_artwork_and_its_readme_slots(self):
        base = "# About\n\nProfile paragraph.\n"
        changed = ('''<p align="center">
  <img src="assets/hero.svg" width="100%" alt="Banner" />
</p>

''' + base + '''
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/stitch-pulse.png" />
  <img src="assets/stitch-pulse.gif" width="100%" alt="Pulse" />
</picture>
''')
        verify_changes({"README.md", "assets/stitch-pulse.gif"}, base, changed)
        verify_changes({"README.md"}, base, base.replace("paragraph", "introduction"))

    def test_semantic_roles_and_exact_brand_headline_migration(self):
        self.assertEqual(set(BRAND_SEMANTICS), {"input", "mechanism", "output"})
        self.assertIn("complexity", BRAND_SEMANTICS["input"])
        self.assertIn("stitch", BRAND_SEMANTICS["mechanism"])
        self.assertIn("robust systems", BRAND_SEMANTICS["output"])
        old = (f"# {LEGACY_BRAND_HEADLINE}\n\n{BRAND_PREVIOUS_SUPPORTING_COPY}\n\n"
               "Stable work is the outcome.\n")
        new = old.replace("# " + LEGACY_BRAND_HEADLINE,
                          "# " + PREFERRED_BRAND_HEADLINE).replace(
                              "\n" + BRAND_PREVIOUS_SUPPORTING_COPY + "\n",
                              "\n" + BRAND_SUPPORTING_COPY + "\n")
        for banner in ("assets/hero.svg", "assets/hero.png"):
            paths = {"README.md", banner, "scripts/verify_profile_banner.py"}
            with self.subTest(banner=banner):
                verify_changes(paths, old, new)
                failures = [
                    (paths - {banner}, new),
                    (paths, new.replace("Stable work", "Complex work")),
                    (paths, new.replace(BRAND_SUPPORTING_COPY, "Unapproved replacement")),
                    (paths, new.replace(PREFERRED_BRAND_HEADLINE, BRAND_PREVIOUS_SUPPORTING_COPY)),
                    # Changing the headline alone or the supporting copy alone must fail.
                    (paths, old.replace("# " + LEGACY_BRAND_HEADLINE, "# " + PREFERRED_BRAND_HEADLINE)),
                    (paths, old.replace("\n" + BRAND_PREVIOUS_SUPPORTING_COPY + "\n",
                                        "\n" + BRAND_SUPPORTING_COPY + "\n")),
                    (paths, old.replace("Threading complexity", "Threading MORE complexity")),
                    (paths, new + f"\n# {PREFERRED_BRAND_HEADLINE}\n"),
                    (paths, new.replace(PREFERRED_BRAND_HEADLINE, "Making stability complex")),
                    (paths, new.replace(PREFERRED_BRAND_HEADLINE, "Threading stability through complexity")),
                ]
                for changed_paths, candidate in failures:
                    with self.subTest(candidate=candidate, paths=changed_paths), self.assertRaisesRegex(
                        ProfileScopeError, "approved media|brand-headline migration"
                    ):
                        verify_changes(changed_paths, old, candidate)

    def test_allows_brand_governance_without_granting_visual_authority(self):
        from verify_profile_scope import BRAND_GOVERNANCE
        self.assertEqual(BRAND_GOVERNANCE, {
            "assets/brand-direction.v1.json", "assets/brand-production-plan.md",
            "scripts/brand_copy.py", "scripts/test_brand_copy.py",
        })
        verify_changes(BRAND_GOVERNANCE | {"AGENTS.md"})
        with self.assertRaisesRegex(ProfileScopeError, "separate changes"):
            verify_changes(BRAND_GOVERNANCE | {"AGENTS.md", "assets/hero.svg"})
        for visual in ("assets/hero.svg", "assets/hero.png", "assets/social/linkedin-banner.svg"):
            with self.subTest(visual=visual), self.assertRaisesRegex(
                ProfileScopeError, "separately from visual artwork"
            ):
                verify_changes(BRAND_GOVERNANCE | {visual})
        # New LinkedIn art is a supported but independently controlled output.
        verify_changes({"assets/social/linkedin-banner.svg"})
        verify_changes({"assets/hero.png"})

    def test_floor_to_finish_contract_is_admitted_but_separate_from_artwork(self):
        from verify_profile_scope import FLOOR_TO_FINISH_CONTRACT
        self.assertEqual(FLOOR_TO_FINISH_CONTRACT, {"docs/profile-v15-floor-to-finish.md"})
        verify_changes(FLOOR_TO_FINISH_CONTRACT | {
            "AGENTS.md", "scripts/verify_profile_scope.py", "scripts/test_profile_scope.py"})
        for path in ("assets/hero.png", "assets/profile-releases/v15/assets/hero.png",
                     "assets/profile-prototypes/approved-gif-orchestration-20261203/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "floor-to-finish contract"):
                verify_changes(FLOOR_TO_FINISH_CONTRACT | {path})

    def test_v16_floor_to_finish_docs_and_generator_are_admitted_and_separate(self):
        from verify_profile_scope import ARTWORK_GENERATOR, V16_FLOOR_TO_FINISH
        self.assertEqual(V16_FLOOR_TO_FINISH, {
            "docs/profile-v16-floor-to-finish.md",
            "docs/profile-v16-floor-to-finish-spec.md",
        })
        verify_changes(V16_FLOOR_TO_FINISH | {
            "AGENTS.md", "scripts/verify_profile_scope.py", "scripts/test_profile_scope.py",
            "scripts/profile_art_generator.py"})
        for path in ("assets/hero.png", "assets/profile-releases/v16/assets/hero.png",
                     "assets/profile-prototypes/approved-gif-orchestration-20261203/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "V16 floor-to-finish"):
                verify_changes(V16_FLOOR_TO_FINISH | {path})
        self.assertEqual(ARTWORK_GENERATOR, {
            "scripts/profile_art_generator.py",
            "scripts/test_profile_art_generator.py",
            "scripts/test_profile_v16_floor.py",
        })
        verify_changes(ARTWORK_GENERATOR | {"scripts/verify_profile_visuals.py"})
        verify_changes(ARTWORK_GENERATOR | {"docs/profile-v16-floor-to-finish.md"})
        for path in ("assets/hero.png", "assets/profile-releases/v16/assets/hero.png",
                     "README.md", "assets/profile-releases.json",
                     "scripts/render_profile_motion.py"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "separately from artwork and README"):
                verify_changes(ARTWORK_GENERATOR | {path}, "# Original", "# Changed")

    def test_v16_cloud_traversal_spec_is_admitted_but_separate_from_artwork(self):
        from verify_profile_scope import V16_CLOUD_SPEC
        self.assertEqual(V16_CLOUD_SPEC, {"docs/profile-v16-cloud-traversal-spec.md"})
        verify_changes(V16_CLOUD_SPEC | {
            "docs/profile-v15-floor-to-finish.md",
            "scripts/verify_profile_scope.py", "scripts/test_profile_scope.py"})
        for path in ("assets/hero.png", "assets/profile-releases/v15/assets/hero.png",
                     "assets/profile-prototypes/approved-gif-orchestration-20261203/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "V16 cloud-traversal specification"):
                verify_changes(V16_CLOUD_SPEC | {path})

    def test_v17_natural_geometry_spec_is_admitted_but_separate_from_artwork(self):
        from verify_profile_scope import V17_NATURAL_GEOMETRY_SPEC
        self.assertEqual(V17_NATURAL_GEOMETRY_SPEC, {"docs/profile-v17-natural-geometry-spec.md"})
        verify_changes(V17_NATURAL_GEOMETRY_SPEC | {
            "scripts/verify_profile_scope.py", "scripts/test_profile_scope.py"})
        for path in ("assets/hero.png", "assets/profile-releases/v16/assets/hero.png",
                     "assets/profile-prototypes/approved-gif-orchestration-20261203/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "V17 natural-geometry specification"):
                verify_changes(V17_NATURAL_GEOMETRY_SPEC | {path})

    def test_v17_owner_verifier_and_renderer_are_admitted_but_separate(self):
        from verify_profile_scope import V17_CLOUD_OWNER, V17_RENDERER
        self.assertEqual(V17_CLOUD_OWNER, {
            "scripts/profile_cloud_motion_v17.py",
            "scripts/test_profile_cloud_motion_v17.py",
            "scripts/verify_v17_visuals.py",
            "scripts/test_verify_v17_visuals.py",
        })
        self.assertEqual(V17_RENDERER, {"scripts/render_v17_strips.py"})
        verify_changes(V17_CLOUD_OWNER | {"docs/profile-v17-natural-geometry-spec.md"})
        verify_changes(V17_CLOUD_OWNER | {"scripts/verify_profile_visuals.py"})
        verify_changes(V17_RENDERER | {"scripts/verify_profile_scope.py",
                                       "scripts/test_profile_scope.py"})
        with self.assertRaisesRegex(ProfileScopeError, "separately from the V17 renderer"):
            verify_changes(V17_CLOUD_OWNER | V17_RENDERER)
        with self.assertRaisesRegex(ProfileScopeError, "separate changes"):
            verify_changes(V17_RENDERER | {"AGENTS.md"})
        for path in ("assets/hero.png", "README.md", "assets/profile-releases.json"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "separately from artwork and README"):
                verify_changes(V17_CLOUD_OWNER | {path}, "# Original", "# Changed")

    def test_v16_cloud_owner_is_admitted_and_evaluator_only(self):
        from verify_profile_scope import V16_CLOUD_OWNER
        self.assertEqual(V16_CLOUD_OWNER, {
            "scripts/profile_cloud_motion.py",
            "scripts/test_profile_cloud_motion.py",
        })
        verify_changes(V16_CLOUD_OWNER | {"scripts/verify_profile_visuals.py"})
        verify_changes(V16_CLOUD_OWNER | {"docs/profile-v16-cloud-traversal-spec.md"})
        for path in ("assets/hero.png", "assets/profile-releases/v15/assets/hero.png",
                     "README.md", "assets/profile-releases.json",
                     "scripts/render_profile_motion.py"):
            with self.subTest(path=path), self.assertRaisesRegex(
                    ProfileScopeError, "separately from artwork and README"):
                verify_changes(V16_CLOUD_OWNER | {path}, "# Original", "# Changed")

    def test_theme_provenance_is_admitted_but_separate_from_artwork(self):
        from verify_profile_scope import THEME_PROVENANCE
        self.assertEqual(len(THEME_PROVENANCE), 4)
        verify_changes(THEME_PROVENANCE | {"AGENTS.md"})
        for path in ("assets/hero.png", "assets/profile-releases/v13/assets/hero.png"):
            with self.subTest(path=path), self.assertRaisesRegex(
                ProfileScopeError, "separately"
            ):
                verify_changes(THEME_PROVENANCE | {path})
        with self.assertRaisesRegex(ProfileScopeError, "separate"):
            verify_changes({"scripts/github_theme_provenance.py", "assets/hero.png"})

    def test_rejects_unrelated_edits(self):
        for paths in ({"src/company_data.json"}, {"assets/stitch-pulse.gif", "assets/random.gif"}):
            with self.subTest(paths=paths), self.assertRaisesRegex(ProfileScopeError, "Unrelated paths"):
                verify_changes(paths)
        with self.assertRaisesRegex(ProfileScopeError, "separate changes"):
            verify_changes({"assets/stitch-pulse.gif", "AGENTS.md"})
        with self.assertRaisesRegex(ProfileScopeError, "approved media"):
            verify_changes({"README.md", "assets/stitch-pulse.gif"}, "# About", "# Changed heading")

    def test_admits_narrow_prototype_paths_without_release_authority(self):
        admitted = {
            "assets/profile-prototypes/approved-gif-orchestration-20261203/manifest.json",
            "assets/profile-prototypes/approved-gif-orchestration-20261203/approved_source/convergence-spine.gif",
            "assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/original_role_order/orbit-nexus.png",
        }
        for path in admitted:
            self.assertTrue(PROTOTYPE_PATH.fullmatch(path), path)
        verify_changes(admitted)
        rejected = {
            "assets/profile-prototypes/../hero.png",
            "assets/profile-prototypes/Approved_Bad/file.gif",
            "assets/profile-prototypes/approved-gif-orchestration-20261203/secret.bin",
            "assets/profile-prototypes/approved-gif-orchestration-20261203/nested/../../escape.gif",
        }
        for path in rejected:
            with self.subTest(path=path):
                self.assertIsNone(PROTOTYPE_PATH.fullmatch(path))
                with self.assertRaisesRegex(ProfileScopeError, "Unrelated paths"):
                    verify_changes({path})
        with self.assertRaisesRegex(ProfileScopeError, "review-only prototype"):
            verify_changes(admitted | {"README.md"}, "# About", "# About")
        with self.assertRaisesRegex(ProfileScopeError, "review-only prototype"):
            verify_changes(admitted | {"assets/profile-releases/v12/assets/stitch-descent.gif"})
        with self.assertRaisesRegex(ProfileScopeError, "separately from artwork"):
            verify_changes(admitted | {"scripts/verify_profile_scope.py"})

    def test_quality_floor_is_immutable_and_evaluator_changes_are_separate(self):
        baseline = {"quality_floor": {"criterion": {"minimum": 10}}}
        verify_quality_floor(json.dumps(baseline), json.dumps({**baseline, "candidate_evaluation": {}}))
        for changed in (None, "{}", '{"quality_floor":{"criterion":{"minimum":9}}}'):
            with self.subTest(changed=changed), self.assertRaisesRegex(ProfileScopeError, "immutable"):
                verify_quality_floor(json.dumps(baseline), changed)
        with self.assertRaisesRegex(ProfileScopeError, "separately"):
            verify_changes({"scripts/verify_profile_visuals.py", "assets/profile-releases.json"})

    def test_protects_the_readme(self):
        with self.assertRaisesRegex(ProfileScopeError, "remain present"):
            verify_changes({"README.md"}, "# About", "")

    def test_only_the_exact_legacy_invitation_can_move_into_reviewed_art(self):
        before = f"# About\n\nUnrelated copy.\n\n{LEGACY_NEXUS}\n"
        block = f'''<a href="{REPOSITORIES_URL}">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/stitch-pulse.png" />
  <img src="assets/stitch-pulse.gif" width="100%" alt="{NEXUS_ALT}" />
</picture>
</a>
'''
        after = "# About\n\nUnrelated copy.\n\n" + block
        paths = {"README.md", "assets/stitch-pulse.gif"}
        verify_changes(paths, before, after)
        for wrong in (after.replace(REPOSITORIES_URL, "https://example.com"),
                      after.replace(NEXUS_ALT, "Explore."),
                      after.replace("Unrelated copy.", "Edited copy."),
                      after.replace("Unrelated copy.\n\n" + block, block + "\nUnrelated copy.\n")):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ProfileScopeError, "approved media"):
                verify_changes(paths, before, wrong)
