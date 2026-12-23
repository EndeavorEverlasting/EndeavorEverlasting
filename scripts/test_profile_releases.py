"""Exercise the real snapshot and rollback commands in an isolated Git checkout."""
import json
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from profile_release import ARCHIVES, CATALOG, REPO, catalog, current_version, encode
from profile_release import git, read_archive, archive_layout, next_release_id, verify_live_checkout, ReleaseError
from verify_profile_scope import FOOTER_INVITATION, NEXUS_MEDIA, REPOSITORIES_URL, readme_copy
from verify_profile_visuals import ARTWORK_CRITERIA, ARTWORK_REVIEW, ASSETS, BANNER, PROFILE
from verify_profile_visuals import ProfileCheckError, verify_archived_public, headline_in
from verify_profile_visuals import working_assets, working_banner, check_motion_pixels_v13, quality_floor_for

ROOT = Path(__file__).resolve().parents[1]


class ProfileReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ("assets", "scripts"):
            shutil.copytree(ROOT / name, self.root / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "README.md", self.root / "README.md")
        attributes = ROOT / ".gitattributes"
        if attributes.is_file():
            shutil.copyfile(attributes, self.root / ".gitattributes")
        profile = self.root / "README.md"
        # Carry a genuinely later, committed editorial edit through the restore.
        # Anchor on stable body copy that survives banner/headline migrations.
        original = profile.read_text(encoding="utf-8")
        marker = "I connect people, processes, and technology."
        profile.write_text(original.replace(marker, marker + " New editorial sentence."),
                           encoding="utf-8", newline="\n")
        self.commit("Initialize rollback drill", init=True)

    def commit(self, message, init=False):
        if init:
            git(self.root, "-c", "core.autocrlf=false", "init", "--quiet")
        git(self.root, "-c", "core.autocrlf=false", "add", ".")
        git(self.root, "-c", "core.autocrlf=false",
            "-c", "user.name=Regression", "-c", "user.email=regression@example.invalid",
            "commit", "-qm", message)
        return git(self.root, "rev-parse", "HEAD").decode().strip()

    def command(self, *args):
        return subprocess.run([sys.executable, "scripts/profile_release.py", *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_repository_pins_lf_checkout_for_raw_byte_hashes(self):
        attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("* text=auto eol=lf", attributes)
        for pattern in ("*.gif", "*.png", "*.zip"):
            self.assertIn(f"{pattern} binary", attributes)
        self.assertEqual((ROOT / "README.md").read_bytes().count(b"\r\n"), 0)

    def test_full_verification_rejects_dirty_inputs_and_uses_the_base_guard(self):
        base = git(self.root, "rev-parse", "HEAD").decode().strip()
        extra = self.root / "unrelated.txt"
        extra.write_text("Outside the release.\n")
        result = self.command("verify", "--base", base)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("needs a clean checkout", result.stderr)

        guard = self.root / "scripts/verify_profile_scope.py"
        guard.write_text(guard.read_text().replace('    main()\n', '    pass\n'))
        self.commit("Propose a weaker scope guard and unrelated file")
        result = self.command("verify", "--base", base)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unrelated paths in this profile change: unrelated.txt", result.stderr)
        self.assertNotIn("PASS profile release checks", result.stdout)

    def test_every_version_restores_and_returns_to_original(self):
        data = catalog(self.root)
        original = data["active"]["id"]
        versions = [name for name in data["versions"] if name != original] + [original]
        readme = self.root / "README.md"
        prose = readme_copy(readme.read_text(encoding="utf-8"))
        for version in versions:
            with self.subTest(version=version):
                before = readme.read_bytes()
                preview = self.command("restore", version)
                self.assertEqual(preview.returncode, 0, preview.stderr)
                self.assertIn(f"/{version}/", preview.stdout)
                self.assertEqual(readme.read_bytes(), before)
                applied = self.command("restore", version, "--apply")
                self.assertEqual(applied.returncode, 0, applied.stderr)
                self.assertEqual(current_version(self.root)[0]["id"], version)
                self.assertEqual(readme_copy(readme.read_text(encoding="utf-8")), prose)
                self.assertEqual(set(git(self.root, "diff", "--name-only").decode().splitlines()),
                                 {"README.md", CATALOG})
                self.commit(f"Select {version}")

    def test_invitation_survives_rollbacks_with_and_without_a_footer(self):
        readme = self.root / "README.md"
        version = "v09"
        self.assertEqual(self.command("restore", version, "--apply").returncode, 0)
        invitation = (f'<p><strong>Explore projects.</strong> Start with the pins below. '
                      f'<a href="{REPOSITORIES_URL}">Browse all repositories</a></p>')
        original = FOOTER_INVITATION.sub("", readme.read_text()).rstrip()
        readme.write_text(original + "\n\n" + invitation + "\n")
        prose = readme_copy(readme.read_text())
        self.commit("Add the repository invitation")
        for target in ("v02", "v08", version):
            with self.subTest(version=target):
                result = self.command("restore", target, "--apply")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(current_version(self.root)[0]["id"], target)
                text = readme.read_text()
                self.assertEqual(readme_copy(text), prose)
                self.assertTrue(text.endswith(invitation + "\n"))
                if target != "v02":
                    self.assertTrue(text.split(invitation)[0].rstrip().endswith("</picture>"))
                self.commit(f"Select {target}")

    def test_linked_nexus_rolls_back_as_part_of_the_artwork(self):
        readme = self.root / "README.md"
        version = catalog(self.root)["active"]["id"]
        original = readme.read_text()
        if not NEXUS_MEDIA.search(original):
            self.skipTest("The active release has no animated invitation yet.")
        preview = self.command("status", "--compare", "v09")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("Repository invitation would change from artwork to none.", preview.stdout)
        preview = self.command("status", "--compare", "v09", "--json")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)["comparison"]["invitation_change"],
                         {"from": "artwork", "to": None})
        self.assertEqual(readme.read_text(), original)
        self.assertEqual(self.command("restore", "v09", "--apply").returncode, 0)
        self.assertIsNone(NEXUS_MEDIA.search(readme.read_text()))
        self.assertEqual(readme_copy(readme.read_text()), readme_copy(original))
        self.commit("Restore the old closing art")
        preview = self.command("status", "--compare", version, "--json")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)["comparison"]["invitation_change"],
                         {"from": None, "to": "artwork"})
        self.assertEqual(self.command("restore", version, "--apply").returncode, 0)
        self.assertEqual(readme.read_text(), original)

    def test_dirty_and_corrupt_inputs_fail_without_overwriting(self):
        readme = self.root / "README.md"
        edited = readme.read_bytes() + b"\nPending personal edit\n"
        readme.write_bytes(edited)
        failed = self.command("restore", "v02", "--apply")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("pending README", failed.stderr)
        self.assertEqual(readme.read_bytes(), edited)
        snapshot = self.root / ARCHIVES / "v02" / "assets/first-stitch.gif"
        snapshot.write_bytes(b"corrupt")
        self.assertIn("checksum mismatch", self.command("check").stderr)
        self.assertEqual(readme.read_bytes(), edited)

    def test_capture_creates_the_next_version_and_keeps_old_archives(self):
        data = catalog(self.root)
        current = max(data["versions"], key=lambda version: int(version[1:]))
        next_version = f"v{int(current[1:]) + 1:02d}"
        pixel_width = int.from_bytes((self.root / "assets/stitch-descent.gif").read_bytes()[6:8], "little")
        if pixel_width < 2048:
            # Keep legacy 480 px fixtures independent of the 2048 px V16 gates:
            # exercise capture on v13 -> v14 with v14's working-URL README.
            source_bytes = (self.root / ARCHIVES / "v14" / "README.md").read_bytes()
            for old in [version for version in data["versions"] if int(version[1:]) > 13]:
                del data["versions"][old]
                shutil.rmtree(self.root / ARCHIVES / old, ignore_errors=True)
            current = "v13"
            next_version = "v14"
            (self.root / "README.md").write_bytes(source_bytes)
            source = self.root / "README.md"
        else:
            # Modern 2048 px fixtures use the current archive's working-URL README.
            source = self.root / ARCHIVES / current / "README.md"
            shutil.copyfile(source, self.root / "README.md")
        data["active"] = {"id": current, "archive": False}
        (self.root / CATALOG).write_bytes(encode(data))
        # Catalog edits must be committed before capture; unreviewed working art is rejected.
        review_path = self.root / ARTWORK_REVIEW
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review.pop("candidate_evaluation", None)
        review_path.write_bytes(encode(review))
        self.commit("Select working URLs for capture drill")
        blocked = self.command("capture", next_version, "--title", "Repeat")
        self.assertNotEqual(blocked.returncode, 0, blocked.stdout + blocked.stderr)
        banner = self.root / working_banner(self.root)
        # Keep PNG/SVG decoders valid while changing the reviewed digest.
        marker = b"\n<!-- Candidate test fixture -->\n" if banner.suffix == ".svg" else b"\x00"
        banner.write_bytes(banner.read_bytes() + marker)
        review = json.loads(review_path.read_text(encoding="utf-8"))
        digests = {path: sha256((self.root / path).read_bytes()).hexdigest()
                   for path in working_assets(self.root)}
        review["sha256"] = {
            **digests,
            "scripts/render_profile_motion.py": sha256(
                (self.root / "scripts/render_profile_motion.py").read_bytes()
            ).hexdigest(),
        }
        evidence = {"baseline": "v11", "sha256": digests, "criteria": {
            name: {"score": 2 if name == "handoff_ontology" else 1, "evidence": "Capture test fixture"}
            for name in ARTWORK_CRITERIA
        }}
        review["candidate_evaluation"] = evidence
        measured = check_motion_pixels_v13({path: (self.root / path).read_bytes()
                                            for path in working_assets(self.root)},
                                           int(next_version[1:]))
        measurements = {
            key: {"v11": value, "unit": "fixture", "direction": "within", "tolerance": 10**6}
            for key, value in measured.items()
        }
        floor_key, floor_release = quality_floor_for(next_version)
        review[floor_key] = {
            "release": floor_release, "phone_width_px": 255,
            "review_scale": {"0": "regression", "1": "matches_v11", "2": "improves_v11"},
            "criteria": {name: {"matches": "fixture", "improves": "fixture",
                                "measurements": measurements if name == ARTWORK_CRITERIA[0] else {}}
                         for name in ARTWORK_CRITERIA},
        }
        if floor_key == "quality_floor_v17":
            import verify_v17_visuals as v17
            review[floor_key]["shape_gates"] = {
                "ambient": v17.AMBIENT_GATE, "bank": v17.BANK_GATE,
                "orb": v17.ORB_GATE, "mask": v17.MASK_GATE,
            }
            review[floor_key]["non_rigid_gates"] = {
                "min_derotated_residual": v17.MIN_DEROTATED_RESIDUAL,
                "max_net_spin_rad": v17.MAX_NET_SPIN_RAD,
                "max_phase_range_rad": v17.MAX_PHASE_RANGE_RAD,
                "min_independent_phase_rates": v17.MIN_INDEPENDENT_PHASE_RATES,
            }
        review_path.write_bytes(encode(review))
        base = self.commit("Select the reviewed working art for capture")
        result = self.command("capture", next_version, "--title", "Future profile expression")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(current_version(self.root, base)[0], {"id": next_version, "archive": False})
        self.assertEqual(catalog(self.root)["versions"][next_version]["quality_evaluation"], evidence)
        self.assertEqual((self.root / ARCHIVES / next_version / "README.md").read_bytes(),
                         source.read_bytes())
        self.assertIn("next version ID", self.command("capture", next_version, "--title", "Overwrite").stderr)

        served = json.loads(self.command("status", "--compare", next_version, "--json").stdout)["comparison"]
        self.assertEqual(served["changed_scenes"], {})
        self.assertEqual(served["media_url_scenes"], ["top", "after_intro", "bottom"])

        self.commit("Capture the reviewed working art")
        applied = self.command("restore", next_version, "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(current_version(self.root, base)[0], {"id": next_version, "archive": True})
        self.assertIn(f"{ARCHIVES}/{next_version}/assets/", (self.root / "README.md").read_text())
        (self.root / "assets/stitch-pulse.gif").write_bytes(b"unreviewed")
        self.assertIn("Capture the changed artwork", self.command("check", "--base", base).stderr)

    def test_status_tracks_copy_scene_changes_and_default_artwork_independently(self):
        registry = catalog(self.root)
        version = registry["active"]["id"]
        base = git(self.root, "rev-parse", "HEAD").decode().strip()
        git(self.root, "remote", "add", "origin", f"{REPO}.git")
        git(self.root, "update-ref", "refs/remotes/origin/main", base)
        git(self.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        readme = self.root / "README.md"
        readme.write_text(readme.read_text().replace("New editorial sentence.", "New editorial revision."), newline="\n")
        copy = self.commit("Edit only the invitation context")
        report = json.loads(self.command("status", "--compare", "v02", "--json").stdout)
        self.assertEqual(report["artwork"]["registered_commit"], base)
        self.assertEqual(report["next_artwork_version"], next_release_id(registry["versions"]))
        self.assertEqual(report["editorial"]["last_commit"], copy)
        self.assertEqual(report["last_fetched_default"]["commit"], base)
        self.assertEqual(report["last_fetched_default"]["artwork"]["id"], version)
        self.assertIn(f"/tree/{base}/", report["artwork"]["archive_url"])
        git(self.root, "remote", "set-url", "origin", "https://github.com/example/profile-fork.git")
        fork = json.loads(self.command("status", "--json").stdout)
        self.assertFalse(fork["last_fetched_default"]["canonical_origin"])
        self.assertIsNone(fork["artwork"]["archive_url"])
        self.assertEqual(report["comparison"]["changed_scenes"]["bottom"]["removed"],
                         ["assets/stitch-pulse.gif", "assets/stitch-pulse.png"])
        self.assertIn("restore v02", report["comparison"]["preview_command"])
        self.assertIsNone(report["comparison"]["restore_blocker"])
        self.assertEqual(git(self.root, "status", "--porcelain"), b"")

        self.assertEqual(self.command("restore", "v02", "--apply").returncode, 0)
        pending = json.loads(self.command("status", "--json").stdout)
        self.assertTrue(pending["checkout"]["profile_changes_pending"])
        self.assertEqual(pending["artwork"]["id"], "v02")
        self.assertEqual(pending["last_fetched_default"]["artwork"]["id"], version)
        self.commit("Restore artwork only")
        restored = json.loads(self.command("status", "--json").stdout)
        self.assertFalse(restored["history"][-1]["editorial_changed"])
        self.assertTrue(restored["history"][-1]["artwork_selection_changed"])
        self.assertEqual(restored["editorial"]["last_commit"], copy)

        text = readme.read_text()
        for anchor in ("When I collaborate with someone", "Every request I take on",
                       "I care about what happens"):
            text = text.replace(anchor, "How I think about collaboration")
        readme.write_text(text, newline="\n")
        blocked = json.loads(self.command("status", "--compare", version, "--json").stdout)
        self.assertIn("Restore needs exactly one section", blocked["comparison"]["restore_blocker"])

    def test_shallow_status_does_not_invent_registration_or_editorial_provenance(self):
        with TemporaryDirectory() as directory:
            shallow = Path(directory)
            git(self.root, "clone", "--depth", "1", self.root.as_uri(), str(shallow))
            result = subprocess.run([sys.executable, "scripts/profile_release.py", "status", "--json"],
                                    cwd=shallow, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertTrue(report["history_is_shallow"])
            self.assertIsNone(report["artwork"]["registered_commit"])
            self.assertIsNone(report["editorial"]["last_commit"])
            self.assertEqual(report["history"], [])

    def test_live_status_rejects_pending_or_stale_checkout_before_render(self):
        with patch("profile_release.subprocess.run") as dispatch:
            with self.assertRaisesRegex(ReleaseError, "clean profile checkout"):
                verify_live_checkout(self.root, "a"*40, pending=True)
            dispatch.assert_not_called()
            dispatch.return_value = subprocess.CompletedProcess([], 0, "b"*40 + "\tHEAD\n", "")
            with self.assertRaisesRegex(ReleaseError, "current default HEAD"):
                verify_live_checkout(self.root, "a"*40, pending=False)
            self.assertEqual(dispatch.call_count, 1)
            dispatch.side_effect = [subprocess.CompletedProcess([], 0, f"{'a'*40}\tHEAD\n", ""),
                                    subprocess.CompletedProcess([], 0, "", ""),
                                    subprocess.CompletedProcess([], 0, f"{'b'*40}\tHEAD\n", "")]
            with self.assertRaisesRegex(ReleaseError, "changed during verification"):
                verify_live_checkout(self.root, "a"*40, pending=False)

        (self.root / "scripts/verify_profile_visuals.py").write_text(f"PROFILE = {PROFILE!r}\n")
        result = self.command("status", "--live")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean profile checkout", result.stderr)

    def test_published_catalog_rejects_skipping_the_next_version_id(self):
        base = git(self.root, "rev-parse", "HEAD").decode().strip()
        data = catalog(self.root)
        current = data["active"]["id"]
        next_id = next_release_id(data["versions"])
        skipped = f"v{int(next_id[1:]) + 1:02d}"
        shutil.copytree(self.root / ARCHIVES / current, self.root / ARCHIVES / skipped)
        data["versions"][skipped] = data["versions"][current]
        data["active"] = {"id": skipped, "archive": True}
        (self.root / CATALOG).write_bytes(encode(data))
        self.assertIn(f"Use the next version ID: {next_id}", self.command("check", "--base", base).stderr)

    def test_published_catalog_is_append_only(self):
        base = git(self.root, "rev-parse", "HEAD").decode().strip()
        data = catalog(self.root)
        data["versions"]["v01"]["title"] = "Overwrite a permanent name"
        (self.root / CATALOG).write_bytes(encode(data))
        self.assertIn("immutable", self.command("check", "--base", base).stderr)

    def test_live_legacy_art_rejects_move_and_wrong_bytes(self):
        entry = catalog(self.root)["versions"]["v02"]
        blocks, files = read_archive(self.root, "v02", entry)
        blocks = archive_layout(blocks, "v02")
        header, = blocks["top"]
        bridge, = blocks["before_work"]
        repo_path = REPO.removeprefix("https://github.com")
        prefix = f"{repo_path}/raw/main/"
        headline = headline_in((ROOT / "README.md").read_text(encoding="utf-8"), False)
        profile = (f'<article class="markdown-body">{header}<h1>{headline}</h1><p>Intro</p><p>Explore:</p>'
                   f'{bridge}<h3>Selected work</h3><p>End</p></article>').replace(
                       'src="assets/', f'src="{prefix}assets/')
        urls = {PROFILE: profile.encode(), **{
            f"https://github.com{prefix}{ARCHIVES}/v02/{path}": data
            for path, data in files.items() if path != "README.md"
        }}
        with patch("verify_profile_visuals.read_url", side_effect=urls.__getitem__):
            verify_archived_public(blocks, "v02", files)
            invitation = (f'<p><strong>Explore projects.</strong> Start with the pins below. '
                          f'<a href="{REPOSITORIES_URL}">Browse all repositories</a></p>')
            with self.assertRaisesRegex(ProfileCheckError, "invitation"):
                verify_archived_public(blocks, "v02", files, invitation)
            urls[PROFILE] = profile.replace("</article>", invitation + "</article>").encode()
            verify_archived_public(blocks, "v02", files, invitation)
            urls[PROFILE] = profile.replace("<h3>Selected", "<p>Moved text</p><h3>Selected").encode()
            with self.assertRaisesRegex(ProfileCheckError, "text break"):
                verify_archived_public(blocks, "v02", files)
            urls[PROFILE] = profile.encode()
            urls[f"https://github.com{prefix}{ARCHIVES}/v02/assets/first-stitch.gif"] = b"stale"
            with self.assertRaisesRegex(ProfileCheckError, "differs"):
                verify_archived_public(blocks, "v02", files)


class PrivateRevisionTests(unittest.TestCase):
    def test_revision_scope_and_output_controls(self):
        from copy import deepcopy
        from PIL import Image
        from profile_release import verify_revision

        with TemporaryDirectory() as folder:
            root = Path(folder)
            def asset(name, size, color, mode="RGB"):
                path = root / name
                Image.new(mode, size, color).save(path)
                return {"path": name, "sha256": sha256(path.read_bytes()).hexdigest()}
            source = asset("source.png", (8, 8), "blue")
            mask = asset("mask.png", (8, 8), 255, "L")
            native = asset("native.png", (8, 8), "blue")
            packet = {"schema_version": 1, "source": source, "source_inspected": True,
                      "baseline": {"subject": "original", "light": "cool"},
                      "requested_delta": {"light": "warm"},
                      "proposed": {"subject": "original", "light": "warm"},
                      "rejected_variants": ["different subject"], "preservation_mode": "semantic",
                      "required_outputs": {"square": [8, 8], "wide": [16, 4]},
                      "attribute_review": {k: {"status": "PASS", "evidence": "fixture"}
                                           for k in ("subject", "light")},
                      "outputs": {"square": asset("square.png", (8, 8), "blue"),
                                  "wide": asset("wide.png", (16, 4), "orange")}}
            packet.update(geometry_required=False, native_output=None)
            path = root / "revision.json"
            authority_path = root / "authority.json"
            def authorize(data):
                keys = ("schema_version", "baseline", "requested_delta", "rejected_variants",
                        "required_outputs", "preservation_mode", "geometry_required", "native_output")
                authority = {k: data[k] for k in keys}
                authority["source_sha256"] = data["source"]["sha256"]
                if data["preservation_mode"] == "pixel_lock":
                    authority["mask_sha256"] = data["approved_mask"]["sha256"]
                authority_path.write_text(json.dumps(authority), encoding="utf-8")
            def run(data, review=True):
                path.write_text(json.dumps(data), encoding="utf-8")
                verify_revision(path, authority_path=authority_path, review=review)
            authorize(packet)
            run(packet, False)
            run(packet)
            for change in (
                lambda p: p["proposed"].update(subject="replacement"),
                lambda p: p["proposed"].pop("subject"),
                lambda p: p["proposed"].update(extra="new"),
                lambda p: p["proposed"].update(light="cool"),
                lambda p: p.update(source_inspected=False),
                lambda p: p.update(geometry_required=True),
                lambda p: (p["baseline"].update(subject="replacement"), p["proposed"].update(subject="replacement")),
                lambda p: p.update(rejected_variants=[]),
                lambda p: p["source"].update(sha256="0" * 64),
                lambda p: p.pop("rejected_variants"),
                lambda p: p["attribute_review"].pop("subject"),
                lambda p: p["attribute_review"]["subject"].update(status="UNPROVEN"),
                lambda p: p["outputs"].update(wide=p["outputs"]["square"]),
                lambda p: p["required_outputs"].update(wide=[4, 16]),
                lambda p: p.update(preservation_mode="pixel_lock"),
            ):
                bad = deepcopy(packet)
                change(bad)
                with self.assertRaises((ValueError, OSError)):
                    run(bad)
            pixel = deepcopy(packet)
            pixel.update(preservation_mode="pixel_lock", approved_mask=mask,
                         mask_approved=True, native_candidate=native, native_output="square")
            authorize(pixel)
            run(pixel)
            bad = deepcopy(pixel)
            bad["outputs"]["square"] = asset("unrelated.png", (8, 8), "red")
            with self.assertRaisesRegex(ValueError, "not derived"):
                run(bad)
            bad = deepcopy(pixel)
            bad["approved_mask"] = asset("replacement-mask.png", (8, 8), 0, "L")
            with self.assertRaisesRegex(ValueError, "not independently pinned"):
                run(bad)
            bad = deepcopy(pixel)
            bad.update(preservation_mode="semantic", native_output=None)
            with self.assertRaisesRegex(ValueError, "contradicts private authority"):
                run(bad)
            with self.assertRaisesRegex(ValueError, "separate private source"):
                verify_revision(path, authority_path=path)
            required = deepcopy(packet)
            required["geometry_required"] = True
            authorize(required)
            with self.assertRaisesRegex(ValueError, "Missing geometry evidence"):
                run(required)
            authorize(pixel)
            pixel["native_candidate"] = asset("changed.png", (8, 8), "red")
            with self.assertRaisesRegex(ValueError, "Protected native pixels changed"):
                run(pixel)

    def test_geometry_receipt(self):
        from math import sqrt
        from profile_release import validate_revision_geometry
        phi = (1 + sqrt(5)) / 2
        receipt = {"quarter_turn_radii": [208 / phi**i for i in range(6)],
                   "rim_end": [0, 1], "spiral_start": [0, 1],
                   "rim_end_tangent": [1, 0], "spiral_start_tangent": [1, 0]}
        self.assertFalse(validate_revision_geometry(receipt))
        for delta in ({"quarter_turn_radii": [208] * 4}, {"spiral_start": [0, 2]},
                      {"spiral_start_tangent": [0, 1]}, {"spiral_start_tangent": [2, 0]},
                      {"quarter_turn_radii": None}, {"rim_end_tangent": [0, 0]}):
            self.assertTrue(validate_revision_geometry(receipt | delta))
        self.assertTrue(validate_revision_geometry(None))


    def test_private_avatar_studio_preserves_source_and_never_overwrites(self):
        import base64
        from PIL import Image
        from profile_release import write_avatar_studio
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source, clip, output = (root / name for name in ("source.png", "clip.txt", "studio.html"))
            Image.new("RGB", (16, 16), "#123456").save(source)
            original = source.read_bytes()
            mask = "M 10 10 L 1230 10 L 1230 1230 L 10 1230 Z"
            clip.write_text(mask, encoding="utf-8")
            self.assertEqual(write_avatar_studio(source, clip, output), output.resolve())
            html = output.read_text(encoding="utf-8")
            self.assertIn(base64.b64encode(original).decode("ascii"), html)
            self.assertIn(json.dumps(mask), html)
            self.assertNotIn("__SOURCE_JSON__", html)
            self.assertNotIn("__CLIP_JSON__", html)
            for layer in ("portrait-layer", "wave-layer", "network-layer", "golden-geometry-layer"):
                self.assertIn(layer, html)
            self.assertEqual(source.read_bytes(), original)
            with self.assertRaises(FileExistsError):
                write_avatar_studio(source, clip, output)
            with self.assertRaisesRegex(ValueError, "distinct"):
                write_avatar_studio(source, clip, source)
            clip.write_text("M 0 0 <script>alert(1)</script>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SVG clipping path"):
                write_avatar_studio(source, clip, root / "bad.html")
            self.assertFalse((root / "bad.html").exists())

    @unittest.skipUnless(shutil.which("node"), "Node is needed for the SVG geometry test")
    def test_avatar_studio_constructs_connected_golden_geometry(self):
        from profile_release import AVATAR_STUDIO_TEMPLATE
        start = AVATAR_STUDIO_TEMPLATE.index("const f=n=>")
        end = AVATAR_STUDIO_TEMPLATE.index("function rand(seed)")
        constants = "const C={x:620,y:599},R=565,phi=(1+Math.sqrt(5))/2,k=Math.log(phi)/(Math.PI/2),TAU=2*Math.PI;\n"
        js = constants + AVATAR_STUDIO_TEMPLATE[start:end] + """
for (const angle of [-20,0,22,38]) for (const radius of [160,240,280]) {
    const g=geometry(angle,radius);
    if (g.joinError>1e-8 || g.tangentError>1e-8 ||
        g.radii.slice(1).some((r,i)=>Math.abs(r/g.radii[i]-1/phi)>1e-8) ||
        !g.path.includes(" A ") || !g.path.includes(" C ")) process.exit(1);
}
"""
        subprocess.run(["node", "--eval", js], check=True)
