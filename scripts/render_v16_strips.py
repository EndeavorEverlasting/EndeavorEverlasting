#!/usr/bin/env python3
"""Render the V16 Convergence seam strips as a separate candidate entry point.

This script is artwork tooling only. It does not change the accepted V15
release, catalog, or README. Candidate GIF and PNG bytes are written to the
private review workspace passed with --output; they are not published.

The cloud and orb geometry comes from scripts/profile_cloud_motion.py so the
renderer and verifier share one deterministic owner.
"""

import argparse
from pathlib import Path

import profile_cloud_motion as cloud
from render_profile_motion import render_v16


def render_v16_strips(output):
    """Render descent, resume, and pulse strips into output."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    # Keep this entry point tied to the deterministic owner. The renderer still
    # uses the accepted V15 geometry; the owner re-declares that same geometry.
    from render_profile_motion import V16_BLOBS, V16_ORBS, V16_TEXT_CLEAR
    assert cloud.BLOBS == V16_BLOBS
    assert cloud.ORBS == V16_ORBS
    assert cloud.TEXT_CLEAR == V16_TEXT_CLEAR
    return render_v16(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("private-review") / "v16-cloud",
        help="Directory for candidate GIF and PNG bytes.",
    )
    args = parser.parse_args()
    render_v16_strips(args.output)


if __name__ == "__main__":
    main()
