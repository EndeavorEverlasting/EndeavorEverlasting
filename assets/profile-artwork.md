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

GitHub Actions checks every pull request for out-of-scope file paths and
for README copy changes bundled with artwork. Put unrelated changes in their
own repository or the appropriate separate change. To run the same scope
check before local commits, configure a checkout with no existing hook path:

```sh
git config --local core.hooksPath .githooks
```

If a checkout already defines a hook path, add
`python scripts/verify_profile_scope.py --staged` to its existing pre-commit
hook. The CI check reports failures for direct pushes after they arrive.
Requiring that check before merge is a separate branch-protection setting.

After an authorized merge, run `python scripts/verify_profile_visuals.py --live`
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

Commit the two-file patch and merge through the normal PR workflow after the
checks are green. To return to the latest expression, repeat the steps with `v11`.
If a rollback needs a text break whose anchor was edited out, restore the
supported section anchor in a separate editorial change. Saved working edits to
the README or catalog must be committed or stashed before applying rollback.

For a new design, produce and review the working artwork and README, then
capture them before the PR is merged. The command provides the next available
ID if you choose an existing or out-of-sequence one. Capture from working
media paths under `assets/`, then select the newly archived paths in the same
PR so each artwork release has fresh URLs.

```sh
python scripts/profile_release.py capture v12 --title "Your new expression"
git add -- README.md assets scripts
git commit -m "Capture profile artwork v12"
python scripts/profile_release.py restore v12 --apply
python scripts/profile_release.py check
```

CI verifies the selected expression, the bytes of every archived file and
immutability against the PR base. Keep archived releases intact and capture
a new release for subsequent changes.

## Editorial single-source and production dispatch boundary

For all **new** GitHub or LinkedIn brand art, the one active wording authority is [`brand-direction.v1.json`](brand-direction.v1.json), not this historical guide, V11 archived titles, exported pictures or old pull requests. The [production plan](brand-production-plan.md) and `scripts/brand_copy.py packet --platform github|linkedin` derive copy and output dimensions from that contract. New editable SVG candidates must pass `brand_copy.py validate-svg` with the packet digest, then independent visual review at native/display dimensions. Existing V11 archived art and published README are protected as historical expressions only; their words are not an acceptable generation input. The operator's visual approval, immutable capture, live GitHub and separate LinkedIn publication remain independent gates.

## V13 candidate studies — cosmic continuity motion (2026-12-03)

**State: prototype evaluation; no selection, capture, README promotion, or publication.**
This candidate group follows the operator-approved V12 UNIVERSAL cosmic hero.
The current README still uses the published V12 assets and their reduced-motion PNGs.
Do not mutate `assets/profile-releases/v12/` or recycle an archived filename.

The 2026-12-03 candidate gallery is supplied as an independently downloadable
conversation artifact, `EndeavorEverlasting_Cosmic_GIF_Prototypes.zip`.
The archive includes the three **real animated GIFs**, frame-0 PNG fallbacks,
`manifest.json`, and a dark-surface `gallery.html`. Its payload is **not in
Git** at this checkpoint: this branch is the review contract, not a claim of
a binary GIF push. GitHub's existing scope guard does not yet admit unselected
prototype asset paths. Do not weaken that guard in an artwork PR.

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

**Operator decision: PENDING.** Select any candidate (or keep the original)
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
admitted prototype directory. This stage must be completed and read back
before saying "prototypes landed in Git".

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

## 2026-12-03 correction — HOLISTIC AESTHETICS / single-field continuity

**Priority: this section supersedes the prior three INDEPENDENT candidate studies above.** Do not assemble Convergence Spine + Nebula Relay + Orbit Nexus as three unrelated images. Their independent SHA digests remain historical prototypes only, not selected replacement components. The operator requires a single, authored spatial/temporal composition whose sections remain congruent with *both* preceding and ensuing images and the intervening README content. Do not interpret three successful isolated renders as a successful page.

### Coherent V13 candidate (still awaiting selection)

The exact-byte review packet `EndeavorEverlasting_Holistic_GIF_Continuity_V13.zip` from the originating conversation contains the generated source image, reproducible renderer `holistic_motion.py`, three GIFs, three PNG stills, a single master, a faithful README-flow HTML preview, 255px mockup, seam receipt, and host handoff. The binary packet is **not present in Git yet**. This document is a landed design checkpoint on the draft branch, not proof of actual binary admission or publication.

- One global raster coordinate plane **704 × 772**, split at y=308 and y=565 into exactly three panels: `stitch-descent` **704 × 308**, `stitch-resume` **704 × 257**, and `stitch-pulse` **704 × 207**.
- A global C1-continuous (PCHIP) route travels from (560, 0) through (405, 308) and (330, 565) to the footer. These coordinates are shared across every section: do not recenter or transform the path per GIF. The first panel's gallery/hero match is a VISUAL check, not proven hero pixel equality.
- A single palette, global frame clock (21 frames × 130 ms), shared signal field, source seed/digest, and matched frame slicing. The review build also blends the opener's top 45 rows to the screenshot-derived hero: the local PNG entry row matches that reference (max pixel difference 0), but GIF palette mean difference is about 10.4 RGB levels; this is **not** original V12 hero-source proof. The executing host must pass and verify the actual repository V12 hero PNG, then remeasure before publication. **All 42 GIF boundary comparisons (21 × two boundaries) have max RGB pixel difference 0** at the exact adjacent pixel rows. Both PNG boundary comparisons have max difference 0.
- Existing accessible CTA wording `Explore the projects. Build with me.` is preserved in the third image; the enclosing README link and reduced-motion fallbacks remain required.
- Artifact digests: source art `9bf19cefc21b07c705af76962280d158fb668d6fa1626ef686c5701ed07eca2f`; GIFs: opener `457d78e52a05d851f0a55b29b14a5a746ee860c5b2f380edb9cab07c523f6673`, continuation `d6d825d4d6855f0aa73e8d587919a53e3538b6982d99b8f22ee02dcea1faa4dc`, footer `86dda8ccd25a85645a8a8e30c87a5751b90cd645ca16a3c55018151c122e4c92`; PNG SHA-256 values are in the packaged `holistic_receipt.json`.
- GIF bytes: opener **177,141**, continuation **119,963**, footer **128,937**, all below 250,000. Keep the current profile's display width, motion text, mobile and accessibility validators in the release acceptance suite.

### Mandatory holistic acceptance (do not reduce to picture checks)

1. Inspect exact approved hero/source reference alongside all three slices as a full-page scroll. The new artwork must flow from the **hero's actual bottom boundary** into the opener, through the subsequent copy/sections, into continuation, and from continuation into the closing CTA. Check compositional entry/exit lanes, luminous hierarchy and negative space; the 2026-12-03 screenshot is comparison evidence, not the new source master.
2. Quantitatively compare the complete decoded GIF edge rows at every frame and still-image boundaries in the same color space and the same physical WIDTH. Fail closed on nonzero edge differences and divergent frame counts/cadence.
3. Test at 255px and native width under dark/light GitHub appearances, inspect the actual text interruptions, alt, reduced motion, link behavior, and avoid visual seams/cropping/independent galactic focal points that overpower the headline.
4. **Do not claim perfect cross-element temporal phase lock**: GitHub independently loads GIF elements, so same frame count/duration and phase functions do not synchronize decode wall clocks. Spatial continuity must remain legible without clock lock.
5. Commit the **real binary GIF and PNG prototypes** after narrowly scoped path admission and readback of their exact digests; keep them separate from production release paths. The connector cannot directly transfer this conversation's local binary files to GitHub. The local agent must recover the exact provided ZIP. Do not forge a binary file receipt.
6. Operator chooses/approves the coordinated set as an indivisible composition. Only then capture a new immutable release with the current scope/quality floors, full test suite, exact-head PR review, merge, and rendered public profile readback. Leave published V12 untouched until that gate.

**Dimensions:** candidate generated and visually inspected; GitHub binary commit NOT DONE; operator visual acceptance PENDING; README release NOT CHANGED; published profile NOT CHANGED.
