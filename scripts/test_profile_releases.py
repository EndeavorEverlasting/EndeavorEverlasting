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
from verify_profile_visuals import ProfileCheckError, verify_archived_public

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
        profile = self.root / "README.md"
        # Carry a genuinely later, committed editorial edit through the restore.
        profile.write_text(profile.read_text().replace(
            "Turning everyday friction into durable systems.",
            "Turning everyday friction into durable systems. New editorial sentence."),
            encoding="utf-8")
        self.commit("Initialize rollback drill", init=True)

    def commit(self, message, init=False):
        if init:
            git(self.root, "init", "--quiet")
        git(self.root, "add", ".")
        git(self.root, "-c", "user.name=Regression", "-c", "user.email=regression@example.invalid",
            "commit", "-qm", message)
        return git(self.root, "rev-parse", "HEAD").decode().strip()

    def command(self, *args):
        return subprocess.run([sys.executable, "scripts/profile_release.py", *args],
                              cwd=self.root, capture_output=True, text=True)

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
        # Modern capture is based on the reviewed working art, even if this PR
        # starts at an older selected version.
        source = self.root / ARCHIVES / current / "README.md"
        shutil.copyfile(source, self.root / "README.md")
        data["active"] = {"id": current, "archive": False}
        (self.root / CATALOG).write_bytes(encode(data))
        self.assertIn("V11 restore", self.command("capture", next_version, "--title", "Repeat").stderr)
        banner = self.root / BANNER
        banner.write_bytes(banner.read_bytes() + b"\n<!-- Candidate test fixture -->\n")
        review_path = self.root / ARTWORK_REVIEW
        review = json.loads(review_path.read_text())
        digests = {path: sha256((self.root / path).read_bytes()).hexdigest() for path in ASSETS}
        review["sha256"].update(digests)
        evidence = {"baseline": "v11", "sha256": digests, "criteria": {
            name: {"score": 2 if name == "handoff_ontology" else 1, "evidence": "Capture test fixture"}
            for name in ARTWORK_CRITERIA
        }}
        review["candidate_evaluation"] = evidence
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
        readme.write_text(readme.read_text().replace("New editorial sentence.", "New editorial revision."))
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

        readme.write_text(readme.read_text().replace("I care about what happens", "How I think about what happens"))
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
        profile = (f'<article class="markdown-body">{header}<p>Intro</p><p>Explore:</p>'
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


class AvatarEngineTests(unittest.TestCase):
    def test_parameters_and_geometry(self):
        from profile_release import (avatar_parameters, avatar_geometry,
                                     avatar_parameter_schema, validate_revision_geometry)
        schema = avatar_parameter_schema()
        self.assertEqual(schema["engine_version"], 1)
        self.assertEqual({k: v["default"] for k, v in schema["parameters"].items()},
                         avatar_parameters({}))
        result = subprocess.run([sys.executable, str(ROOT / "scripts/profile_release.py"),
                                 "avatar-parameters"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), schema)
        for angle in (-180, -20, 22, 180):
            for radius in (.08, .19, .30):
                cfg = avatar_parameters({"join_angle": angle, "spiral_radius": radius})
                arc, spiral, receipt = avatar_geometry(cfg)
                self.assertFalse(validate_revision_geometry(receipt))
                self.assertAlmostEqual(abs(arc[-1] - spiral[0]), 0)
                self.assertGreater(abs(arc[0] - arc[-1]), .001)
                self.assertLessEqual(max(abs(z - (.5 + .5j)) for z in spiral), .45 + 1e-9)
                self.assertEqual(receipt["join_parameterization"], "arc_length")
        for values in ({"seed": True}, {"glow": float("nan")}, {"density": 1.1},
                       {"warm": "red"}, {"unknown": 0}, {"arc_coverage": 1}):
            with self.assertRaises(ValueError):
                avatar_parameters(values)

    def test_cli_repeatability_protection_and_parameter_scaling(self):
        from PIL import Image, ImageChops, ImageDraw
        from profile_release import generate_avatar, verify_revision
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.png"
            mask = root / "mask.png"
            original = Image.new("RGBA", (160, 160), (35, 66, 90, 177))
            original.save(source)
            protected = Image.new("L", original.size)
            ImageDraw.Draw(protected).ellipse((45, 35, 112, 135), fill=255)
            protected.save(mask)

            def record(path):
                return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}

            def inputs(values):
                baseline = {"avatar_parameters": {"seed": 421}}
                delta = {"avatar_parameters": values}
                packet = {"schema_version": 1, "source": record(source),
                          "source_inspected": True, "baseline": baseline,
                          "requested_delta": delta, "proposed": baseline | delta,
                          "rejected_variants": [], "required_outputs": {"profile": [500, 500]},
                          "preservation_mode": "pixel_lock", "geometry_required": True,
                          "native_output": "profile", "approved_mask": record(mask),
                          "mask_approved": True}
                authority = {k: packet[k] for k in ("schema_version", "baseline",
                             "requested_delta", "rejected_variants", "required_outputs",
                             "preservation_mode", "geometry_required", "native_output")}
                authority.update(source_sha256=record(source)["sha256"],
                                 mask_sha256=record(mask)["sha256"])
                pp, ap = root / "packet.json", root / "authority.json"
                pp.write_text(json.dumps(packet), encoding="utf-8")
                ap.write_text(json.dumps(authority), encoding="utf-8")
                return pp, ap, packet

            pp, ap, packet = inputs({"seed": 421, "density": .5})
            cmd = [sys.executable, str(ROOT / "scripts/profile_release.py"),
                   "avatar-generate", str(pp), "--authority", str(ap)]
            for name in ("first", "repeat"):
                result = subprocess.run(cmd + ["--output", str(root / name)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            first, repeat = root / "first", root / "repeat"
            for filename in ("native-candidate.png", "profile.png", "receipt.json"):
                self.assertEqual((first / filename).read_bytes(), (repeat / filename).read_bytes())
            receipt = json.loads((first / "receipt.json").read_text())
            self.assertEqual(receipt["metrics"]["protected_changed_pixels"], 0)
            self.assertEqual(receipt["visual_approval"], "NOT_REVIEWED")
            with Image.open(first / "native-candidate.png") as native:
                diff = ImageChops.difference(native.convert("RGBA"), original)
                self.assertFalse(any(ImageChops.multiply(c, protected).getbbox() for c in diff.split()))
                with Image.open(first / "profile.png") as exported:
                    self.assertEqual(exported.size, (500, 500))
                    self.assertEqual(exported.convert("RGBA").tobytes(),
                                     native.resize((500, 500), Image.Resampling.LANCZOS).tobytes())

            packet.update(geometry_receipt=receipt["geometry_receipt"],
                          native_candidate=record(first / "native-candidate.png"),
                          outputs={"profile": record(first / "profile.png")},
                          attribute_review={"avatar_parameters": {"status": "PASS",
                                              "evidence": "synthetic fixture only"}})
            pp.write_text(json.dumps(packet), encoding="utf-8")
            verify_revision(pp, authority_path=ap, review=True)
            with self.assertRaisesRegex(ValueError, "never overwrite"):
                generate_avatar(pp, ap, first)
            pp, ap, packet = inputs({"seed": 421, "density": .9, "glow": .8})
            changed = generate_avatar(pp, ap, root / "changed")
            self.assertGreater(changed["metrics"]["nodes"], receipt["metrics"]["nodes"])
            self.assertNotEqual(changed["native_candidate"]["sha256"],
                                receipt["native_candidate"]["sha256"])
            packet["mask_approved"] = False
            pp.write_text(json.dumps(packet), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "independently approved mask"):
                generate_avatar(pp, ap, root / "denied")
            self.assertFalse((root / "denied").exists())
