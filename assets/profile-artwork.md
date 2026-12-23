# Profile artwork

The banner introduces fragmented handoffs, the needle and a repeatable workflow.
Its lower-right output dissolves into the opener's blue and orange field. The v11 opener carries cyan and ember signals down through fine filaments toward
the introduction. The second GIF resumes the same vertical field beneath the
copy, using the texture and glow of the v10 closing invitation. The v10 finale sets “Explore the projects.” and “Build with me.”
inside the GIF. The centered Instrument Sans setting gives the second line
more weight and makes it the first invitation the eye lands on. Distinct cores
and soft halos light up junctions down the cyan and ember routes in turn. Each
junction has a faint afterglow. The entire image opens the public repository list. Its alternative
text includes how to collaborate through an issue or pull request.

The v11 upper cosmic web uses neighboring slices of one deterministic field.
It remaps the type-free margins of the v10 Nexus poster into short, interlaced
filament sections over a recessed layer from the v09 field.
Neighboring clouds connect through granular blue and orange filaments.
Orange dust sits behind brighter ribbons and knots, threading between and
through the blue field. Both colors come from the banner and avatar. Dark voids provide scale and separate the
layers. Keep individual paths buried in the density and let bright regions
emerge where clouds meet. Exposed wireframes, concentric rings, metallic tubes,
claws and repeated root silhouettes fail visual review. Fibonacci proportions
govern the density scales, phase period and cadence. The first two scenes use
21 frames at 130 milliseconds. The Nexus footer has 34 frames at 80 milliseconds
and alternates the two paths in one 2.72-second loop. The banner retains its
Fibonacci spiral.

## Use the portable workflow

Use the [portable profile artwork capability](https://github.com/EndeavorEverlasting/Automation/blob/main/capabilities/profile-artwork/CAPABILITY.md)
to generate fresh artwork for a new GitHub profile or roll back artwork while
preserving the current README Markdown prose. For EndeavorEverlasting, import
the exact v11 GIFs and PNG stills from the [v11 assets](profile-releases/v11/assets/).

## Regenerate and review

The renderer uses NumPy, SciPy and Pillow. The current assets used NumPy 2.3.5,
SciPy 1.17.0 and Pillow 13.0.0. The visual checker uses Pillow to decode
shipped GIFs.

```sh
python scripts/render_profile_motion.py --output /path/to/legacy-preview
python scripts/render_profile_motion.py --nexus-footer
python scripts/render_profile_motion.py --nexus-upper
python scripts/verify_profile_banner.py
python scripts/verify_profile_visuals.py
python -m unittest discover -s scripts -v
```

The v10 PNG is the source poster for its GIF, with a generated cosmic-web plate
and [Instrument Sans](https://github.com/Instrument/instrument-sans) lettering
rasterized from the SIL Open Font License 1.1 typeface. The `--nexus-footer`
command uses that poster and regenerates
only the GIF. The v11 upper renderer reads the immutable v10 poster and updates
only the opening and continuation GIFs and PNGs. The unrestricted legacy renderer
produces the earlier three-panel
expression for comparison.

Inspect each encoded GIF and its PNG still at desktop width and at 255 px.
Check that the banner output meets the projected opening field. Keep a visible
anchor at each text break and fade the surrounding light at the image edges.
The validator checks the sequence, detached or misplaced panels, repeat
metadata, downward signal, two independently descending footer pulses and matching reduced-motion stills.
The first two panels retain the density and palette checks. The v10 footer checks
two lines of steady, legible text, the repository link, a continuous seam and
descending glints with a minimum visible core and halo on both sides at 255 px.
Retain the visual review for shape and depth.
Keep the three GIFs under 250 kB combined. Update
[profile-artwork-review.json](profile-artwork-review.json) after inspecting
the exact files.

## Compare new artwork with V11

[profile-artwork-review.json](profile-artwork-review.json) contains the approved V11
quality floor and per-criterion review rubric. Its values come from the archived
V11 delivery, including the published GIFs and reduced-motion stills. Each
measurement records its value, unit, allowed direction and tolerance at 255 px.
The tolerances keep minor resampling or composition differences from triggering
a regression. Each measurement must pass separately.

```sh
python scripts/verify_profile_visuals.py --measure active
python scripts/verify_profile_visuals.py --measure working
```

The first command measures the artwork selected in the release catalog. The
second measures the files in `assets/` before capture. Each emits a JSON object
keyed by the metric names used in the rubric. Motion measurements use decoded
frames. The handoff distance measures how similarly bright regions are
distributed across the two edges. Inspect the actual transitions at desktop
and phone width to judge filament depth, correspondence across the copy, and
legibility of the invitation.

For a new artwork release, update `candidate_evaluation` in the review record.
Set `baseline` to `v11`, record the seven candidate artwork SHA-256 hashes in
`sha256`, and supply every criterion in `criteria`. Each entry contains an
integer `score` and an `evidence` note identifying the exact observation
or side-by-side comparison. Score 0 means regression, 1 means V11 parity,
and 2 means a visible improvement under that criterion's rubric. Every
criterion must reach 1, and at least one must reach 2. Retain the ordinary asset
and renderer digest review as well. Capture archives the assessment in the
release catalog so restoring a version recovers its own evidence. The
operator's visual approval still governs publication.

Keep the V11 floor unchanged and land evaluator changes separately from
artwork releases. The base-commit scope check rejects edits to the floor.
The full release check evaluates candidates at capture and on pinned Git
snapshots. A deliberate restore of an earlier archived version uses the
existing two-file rollback path. It does not reset the V11 floor for new work.

## Keep changes scoped

GitHub Actions checks every push for out-of-scope file paths and
for README copy changes bundled with artwork. Put unrelated changes in their
own repository or the appropriate separate change. To run the same scope
check before local commits, configure a checkout with no existing hook path:

```sh
git config --local core.hooksPath .githooks
```

If a checkout already defines a hook path, add
`python scripts/verify_profile_scope.py --staged` to its existing pre-commit
hook. The CI check reports failures for direct pushes after they arrive.
Requiring that check before a direct mainline push is a separate branch-protection setting.

After an authorized direct mainline push, run `python scripts/verify_profile_visuals.py --live`
and inspect the four images on the public GitHub profile.

## Browse and restore profile versions

The [profile release archive](profile-releases/) holds the published snapshots.
Each folder renders the README and artwork as they appeared in that version.
The catalog records the original commit and checksums for its archived files.

| Version | Expression |
| --- | --- |
| [v01](profile-releases/v01/) | Fibonacci workflow banner |
| [v02](profile-releases/v02/) | First Stitch |
| [v03](profile-releases/v03/) | Motion woven through the introduction |
| [v04](profile-releases/v04/) | Top-down threads |
| [v05](profile-releases/v05/) | Layered dendritic artwork |
| [v06](profile-releases/v06/) | Looping Fibonacci panels |
| [v07](profile-releases/v07/) | Continuous cosmic web |
| [v08](profile-releases/v08/) | Teal and coral cosmic web with a handoff to Pinned |
| [v09](profile-releases/v09/) | Layered blue and orange cosmic web |
| [v10](profile-releases/v10/) | Linked Nexus invitation for users and collaborators |
| [v11](profile-releases/v11/) | Nexus filaments and halos carry through both upper transitions |

Create a branch from current main. The first restore command prints a patch.
The second applies it to your checkout. It changes the media blocks and the
active version in the catalog while preserving the current README prose.
The v10 invitation rolls back and returns with its GIF. A separately written
legacy invitation stays with the copy when restoring legacy artwork.
GitHub account settings, including the avatar and bio, live outside this archive.

```sh
git switch -c profile/restore-v06
python scripts/profile_release.py list
python scripts/profile_release.py restore v06
python scripts/profile_release.py restore v06 --apply
python scripts/verify_profile_visuals.py
git diff
```

Commit the two-file patch and push directly to main after the checks are green;
do not create a pull request. To return to the latest expression, repeat the steps with `v11`.
If a rollback needs a text break whose anchor was edited out, restore the
supported section anchor in a separate editorial change. Saved working edits to
the README or catalog must be committed or stashed before applying rollback.

For a new design, produce and review the working artwork and README, then
capture them before the push to main. The command provides the next available
ID if you choose an existing or out-of-sequence one. Capture from working
media paths under `assets/`, then select the newly archived paths in the same
change so each artwork release has fresh URLs.

```sh
python scripts/profile_release.py capture v12 --title "Your new expression"
git add -- README.md assets scripts
git commit -m "Capture profile artwork v12"
python scripts/profile_release.py restore v12 --apply
python scripts/profile_release.py check
```

CI verifies the selected expression, the bytes of every archived file and
immutability against the prior mainline base. Keep archived releases intact and capture
a new release for subsequent changes.

## Editorial single-source and production dispatch boundary

For all **new** GitHub or LinkedIn brand art, the one active wording authority is [`brand-direction.v1.json`](brand-direction.v1.json), not this historical guide, V11 archived titles, exported pictures or old pull requests. The [production plan](brand-production-plan.md) and `scripts/brand_copy.py packet --platform github|linkedin` derive copy and output dimensions from that contract. New editable SVG candidates must pass `brand_copy.py validate-svg` with the packet digest, then independent visual review at native/display dimensions. Existing V11 archived art and published README are protected as historical expressions only; their words are not an acceptable generation input. The operator's visual approval, immutable capture, live GitHub and separate LinkedIn publication remain independent gates.

## V13 candidate studies — cosmic continuity motion (2026-12-03)

**State: prototype evaluation; no selection, capture, README promotion, or publication.**
This candidate group follows the operator-approved V12 UNIVERSAL cosmic hero.
The current README still uses the published V12 assets and their reduced-motion PNGs.
Do not mutate `assets/profile-releases/v12/` or recycle an archived filename.

The original 2026-12-03 candidate bytes arrived as the conversation artifact
`EndeavorEverlasting_Cosmic_GIF_Prototypes.zip`. Exact approved sources and the
later source-preserving orchestration package are now admitted under the
review-only path
[`profile-prototypes/approved-gif-orchestration-20261203/`](profile-prototypes/approved-gif-orchestration-20261203/).
That directory holds originals, both arrangement previews, `gallery.html`,
`manifest.json`, and the reproducible verifier. README and `profile-releases/v12/`
remain untouched. Prototype paths are admitted only through the narrow
`assets/profile-prototypes/` scope rule; do not treat them as production media.

### Motion candidates

| Candidate | Intended visual role | 480px prototype | GIF SHA-256 |
| --- | --- | --- | --- |
| **Convergence Spine** | Continuation below hero: cyan/amber energy travels toward the luminous nexus | 480 × 158, 6 frames × 220 ms, 184,516 bytes | `df7c30d48cc2beb9884285326bf5f4ba4070dbfb73ae01c317c258df3d1649bb` |
| **Nebula Relay** | Intermediate handoff: deep-blue origin linked by an S-curved filament to an orange core | 480 × 212, 6 frames × 220 ms, 238,703 bytes | `6901bc6b66882f26cdcf8f5c4e43860c33be64902b29badcedfd212edd407f0d` |
| **Orbit Nexus** | Closing invitation: luminous orbital galaxy and subdued blue-orange motion | 480 × 158, 6 frames × 220 ms, 163,741 bytes | `fa44ce2f58127a93c0d9260666aa5725fe8f9c383d6b449404e7d235c8c6f761` |

PNG fallback SHA-256:
- Convergence Spine: `41fe3c1cddec74e597f75ff56ec002547dcf286aa43105677dc30ee227b72bd0`
- Nebula Relay: `8e23b8df84a29151b38934e71c86d4df2a0e93b5e9bf6a873cadff27bfb8cf64`
- Orbit Nexus: `58ad3568cfcc2015fa97c88a5d958b0eeb494ae8c2e2dafbd27cd30514b44371`

### Selection contract and release handoff

**Original illustrations: OPERATOR APPROVED; slot composition remains PENDING.** Select any candidate (or keep the original)
independently for each of the three existing slots:
`stitch-descent`, `stitch-resume`, `stitch-pulse`. The names above are
concepts, not hard-wired placement approvals. Check the hero-to-motion seam,
full-width 900px and 255px phone views, motion continuity, and dark/light
GitHub surfaces before accepting a mapping. Avoid redundant galaxies, noisy
pulsing, decorative technical dots, and any new copy that diverges from
`assets/brand-direction.v1.json`.

**Gate A — prototype retention:** recover the exact GIF/PNG bytes from the
supplied package, verify all six SHA-256 values and actual dimensions, frame
count and duration. If the package cannot be recovered, report missing bytes;
do not regenerate and falsely attribute the result to this review.

**Gate B — repository admission:** add a narrowly scoped, tested prototype
path rule to `scripts/verify_profile_scope.py` in a separate governance
change, without relaxing archive immutability, quality floor or promotion
rules. Then commit all three non-production candidate GIF/PNG pairs to the
admitted prototype directory. **Completed on this branch:** scope rule + tests,
then exact-byte import under
`assets/profile-prototypes/approved-gif-orchestration-20261203/`. Confirm
GitHub hash readback after push before treating Gate B as remotely observed.

**Gate C — after visual selection:** re-export selected assets for existing
production constraints: 21 frames at 130ms, GIF ≤ 250,000 bytes, correct
image dimensions and quality floor, static first-frame PNGs, and proper
reduced-motion `<picture>` markup. Use the existing release workflow to
capture a new immutable version (next verified ID) and update README
references in a reviewed artwork PR; never overwrite V12.

**Gate D — certified publication:** run `python scripts/brand_copy.py audit`,
`python scripts/profile_release.py verify --base <full-live-main-sha>`,
and the full native/hosted verifiers. Observe the exact public profile
before claiming the new GIF release is live. A green branch is not a merge,
and a merged commit is not live visual evidence.

**Design constraints:** retain V12's charcoal/navy void, intricate cyan
filaments, copper/ember highlights, galactic depth, luminous convergence,
and high-quality negative space. Motion must support narrative structure,
not compete with the banner or distract from the profile's prose.

## 2026-12-03 operator correction — ORCHESTRATE THE APPROVED ORIGINAL GIF DESIGNS

**Authoritative visual selection:** the original illustrated GIF studies **Convergence Spine**, **Nebula Relay**, and **Orbit Nexus** were already approved by the operator as artwork. The request was to **orchestrate those very designs** so their image bodies, incoming/outgoing filaments, colors, and motion line up with the preceding and ensuing content. The later generated continuous-field scenes are a separate OPTIONAL creative exploration, **not a superseding source**, not the selected production art, and not permission to replace the approved images. Stop regenerating new core artwork to solve a seam/layout problem.

### Approved immutable source identities

The three original GIFs are source-locked by exact SHA-256, retained under their own names in the operator's conversation archive `EndeavorEverlasting_Cosmic_GIF_Prototypes.zip`:

- `convergence-spine.gif`: `df7c30d48cc2beb9884285326bf5f4ba4070dbfb73ae01c317c258df3d1649bb`
- `nebula-relay.gif`: `6901bc6b66882f26cdcf8f5c4e43860c33be64902b29badcedfd212edd407f0d`
- `orbit-nexus.gif`: `fa44ce2f58127a93c0d9260666aa5725fe8f9c383d6b449404e7d235c8c6f761`

All originals are 480px wide, six frames with a 220ms cadence. Maintain original scene content and focal points. Edits to synchronize layout/spacing/entry and exit bands are permitted; unrelated visual resynthesis, new decorative elements, alternate celestial objects, replacement palettes, and rerendering of the approved centers are not.

### Deterministically orchestrated review candidates — produced and verified in conversation

Review artifact: `EndeavorEverlasting_Approved_GIF_Orchestration.zip`, SHA-256 `761da982f85e764e8fdbcecc1bbec8f6a0660bc5b239afe94a87b711d4aff17a`. It contains the exact original approved GIF sources, their original still references, a source-locking renderer (`orchestrate_approved.py`), orchestrated GIFs and PNG stills, source screenshot comparison, `manifest.json`, and `gallery.html` showing true README text breaks, dark/light and 255px mobile layouts.

- **Conservative original-role order:** Convergence Spine → Nebula Relay → Orbit Nexus. Source exit/entry luminance anchors are 20px and 262px apart before edge adaptation. This keeps the initial slot proposal and gives the footer its originally suggested Orbit Nexus.
- **Geometry-aligned alternative:** Convergence Spine → Orbit Nexus → Nebula Relay. Source luminance anchor distances are 54px and 110px; the latter dramatically reduces the discontinuity from the original middle/footer pairing. This option changes slot order only, not the approved art. **The operator has not yet selected which composition to publish.**
- Each preview touches only a 39-pixel band at the top/bottom of a source image. The interiors keep their original geometry and animation imagery, aside from palette quantization. All produced GIFs are ≤250,000 bytes.
- Edge correspondence: **all independently phased decoded GIF edge combinations match exactly (maximum RGB difference 0) at both joins** in either ordering. Static PNG boundaries match also. This is a measured edge condition; it is **not** proof of complete page-level harmony or banner source-pixel equality.
- Review frames deliberately preserve the source's **six frames × 220ms**. The production release validator expects **21 frames × 130ms**, so these review artifacts **must not** be promoted directly as production GIFs. Production cadence/export is a separate implementation gate after selection, with source preservation, output size, and quality-floor validation.

### Required full-page orchestration gate

1. **Source-locked restoration:** inspect and verify the three originals by exact hashes before every transformation. Preserve accepted galaxies, dust, filaments, textures, and focal hierarchy. The previous original artwork is not an archive-only historical footnote; it is the baseline of the requested work.
2. **Spatial correspondence:** compare hero-bottom → first entry; first outgoing → second incoming through the intervening README paragraphs; second outgoing → third incoming through the selected-work content; closing image → accessible repository link and CTA. Favor entry/exit warps, compositing, crossfades, scale normalization, and palette/time coordination over replacing the scene.
3. **Independent GIF clocks:** edge rows must remain identical even when different GIFs play at different phases, because GitHub does not guarantee synchronized starts. Preserve the appearance under reduced motion and when viewed at 255px.
4. **Typography and accessibility:** retain canonical copy from `assets/brand-direction.v1.json`, the closing visible invitation `Explore the projects. Build with me.`, the link to repositories, and the production PNG fallbacks. The review gallery's closing CTA is an **HTML-only approximation**, not proof of baked-in production text.
5. **Selection before publication:** compare both source-preserving arrangements against the exact 2200×715 V12 hero image, dark/light GitHub, mobile layout, and background/readability. The screenshot-derived hero crop in the review gallery is a reference, **not exact live asset proof**. Seek operator approval of the **composition/mapping**, not re-approval of the already accepted visual illustrations.
6. **Repository admission:** exact verified original and orchestrated bytes are imported under `assets/profile-prototypes/approved-gif-orchestration-20261203/` after the narrow prototype-path scope rule. Confirm remote hash readback after push. Do not relax profile release/quality floor or overwrite V12.
7. **Production and publication:** generate 21×130ms outputs while retaining source artwork, meet GIF byte/geometry and visual quality gates, capture immutable next-version release, verify full suite, merge only after admitted selection, and independently inspect the actual public profile. Do not claim a 6-frame test preview is a production-ready release.

**Dimensioned status:** ORIGINAL ART APPROVED; ORCHESTRATION RENDERED AND SOURCE-LOCKED; SEAM MEASUREMENT PASSED; REVIEW BINARIES ADMITTED LOCALLY UNDER `assets/profile-prototypes/approved-gif-orchestration-20261203/`; PAGE-LEVEL / ARRANGEMENT SELECTION PENDING; REMOTE HASH READBACK PENDING PUSH; 21-FRAME PRODUCTION NOT COMPLETED; V12 README AND PUBLIC PROFILE UNCHANGED.
