#!/usr/bin/env python3
"""Single-owner brand-copy preflight. Emits an art packet; NEVER renders or publishes."""
import argparse
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/brand-direction.v1.json"
NAMESPACE = "{http://www.w3.org/2000/svg}"


class BrandContractError(ValueError):
    pass


def words(text):
    return " ".join(re.findall(r"[a-z0-9]+", unescape(str(text)).casefold()))


def contains_words(haystack, needle):
    return (" " + words(needle) + " ") in (" " + words(haystack) + " ")


def load_contract(path=MANIFEST):
    raw = Path(path).read_bytes()
    source = json.loads(raw)
    if source.get("schema_version") != 1 or source.get("owner") != "EndeavorEverlasting/EndeavorEverlasting":
        raise BrandContractError("Unrecognized or foreign brand contract.")
    editorial = source.get("editorial", {})
    candidate = editorial.get("lead_candidate")
    if not isinstance(candidate, str) or not candidate.strip():
        raise BrandContractError("Brand contract must specify one nonempty lead candidate.")
    if editorial.get("lead_status") != "visually_approved_for_exact_universal_png":
        raise BrandContractError("Editorial status must record the approved UNIVERSAL PNG release state.")
    rejected = editorial.get("explicitly_rejected")
    superseded = editorial.get("unapproved_superseded")
    if not isinstance(rejected, list) or not isinstance(superseded, list):
        raise BrandContractError("The operator's rejection and supersession history is required.")
    if "Threading complexity into stability" not in rejected:
        raise BrandContractError("The explicitly rejected inversion cannot be forgotten.")
    if "Threading stability through complexity" not in superseded:
        raise BrandContractError("The assistant's unapproved reversal cannot become canonical.")
    prior_support = editorial.get("previous_supporting_copy")
    if (not isinstance(prior_support, str) or not prior_support.strip()
            or words(prior_support) == words(candidate)):
        raise BrandContractError("The historical subtitle and new lead must be distinct, explicit contract fields.")
    if any(contains_words(candidate, phrase) or contains_words(phrase, candidate)
           for phrase in rejected + superseded):
        raise BrandContractError("The lead candidate collides with rejected or unapproved wording.")
    flow = source.get("value_flow", {})
    if (not any(contains_words(candidate, term) for term in flow.get("input", []))
            or not any(contains_words(candidate, term) for term in flow.get("outcome", []))):
        raise BrandContractError("The lead candidate must express the input and robust engineering outcome.")
    if editorial.get("acceptable_but_not_lead") != "Finding the structure beneath the chaos.":
        raise BrandContractError("Keep the operator's acceptable alternative as supporting context.")
    if source.get("visual", {}).get("protected_baseline") != "v11":
        raise BrandContractError("Approved visual baseline must stay pinned to v11.")
    expected = {
        "github": (2200, 715, "png"),
        "linkedin": (1584, 396, "svg"),
    }
    outputs = source["visual"]["outputs"]
    if set(outputs) != set(expected):
        raise BrandContractError("Both original destination platforms must be specified.")
    for platform, (w, h, fmt) in expected.items():
        if (outputs[platform].get("width"), outputs[platform].get("height"),
                outputs[platform].get("format")) != (w, h, fmt):
            raise BrandContractError("Native target geometry is not approved.")
    github = outputs["github"]
    if (github.get("approved_source_sha256") !=
            "76fcce6469819a2d6f428743269aa27c077a48b616fcb9771a4f45b23273c987"):
        raise BrandContractError("GitHub production PNG must pin the approved UNIVERSAL digest.")
    gates = source.get("gates", {})
    if (gates.get("art_generation_dispatch") != "not_issued"
            or gates.get("visual_approval") != "approved"
            or gates.get("release_promotion") != "authorized_exact_approved_universal_png"
            or gates.get("account_upload") != "not_authorized"):
        raise BrandContractError("Release authority is limited to the exact approved UNIVERSAL PNG.")
    if set(source.get("value_flow", {})) != {"input", "mechanism", "outcome", "invariants"}:
        raise BrandContractError("The cause / mechanism / outcome contract is missing.")
    return source, sha256(raw).hexdigest()


def packet(platform, path=MANIFEST):
    data, digest = load_contract(path)
    target = data["visual"]["outputs"][platform]
    return {
        "schema_version": 1,
        "source_contract": data["contract_id"],
        "source_path": "assets/brand-direction.v1.json",
        "source_sha256": digest,
        "platform": platform,
        "target": target,
        "headline": data["editorial"]["lead_candidate"],
        "supporting_copy": data["editorial"]["existing_supporting_copy"],
        "meaning": data["value_flow"],
        "protected_release": data["visual"]["protected_baseline"],
        "preserve": data["visual"]["retain"],
        "render_rules": data["visual"]["render_rules"],
        "dispatch_authorized": False,
        "visual_approved": True,
        "publish_authorized": False,
        "exact_bytes_required": platform == "github",
    }


def inspect_candidate_svg(source, platform, expected_digest=None, path=MANIFEST):
    """Check textual SVG candidates before human visual review; no raster OCR."""
    data, digest = load_contract(path)
    if platform not in data["visual"]["outputs"]:
        raise BrandContractError("Unknown destination platform.")
    if expected_digest is not None and digest != expected_digest:
        raise BrandContractError("Brand contract changed since the agent's dispatch packet.")
    goal = data["visual"]["outputs"][platform]
    if goal.get("format") != "svg":
        raise BrandContractError("SVG textual preflight applies only to SVG platform targets.")
    if isinstance(source, bytes):
        source = source.decode("utf-8")
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise BrandContractError("Candidate is not valid SVG.") from exc
    if root.tag != NAMESPACE + "svg":
        raise BrandContractError("Only editable SVG sources can pass textual preflight.")
    if (root.attrib.get("width"), root.attrib.get("height")) != (str(goal["width"]), str(goal["height"])):
        raise BrandContractError("Candidate native dimensions do not match the platform contract.")
    title = root.find(NAMESPACE + "title")
    desc = root.find(NAMESPACE + "desc")
    if title is None or desc is None:
        raise BrandContractError("Accessible SVG title and description are required.")
    headline = data["editorial"]["lead_candidate"]
    header = "".join(title.itertext())
    description = "".join(desc.itertext())
    visible = " ".join(" ".join(el.itertext()) for el in root.findall(".//" + NAMESPACE + "text"))
    if not all(contains_words(piece, headline) for piece in (header, description, visible)):
        raise BrandContractError("Visible headline, title and description must agree with the canonical candidate.")
    if not contains_words(visible, data["editorial"]["existing_supporting_copy"]):
        raise BrandContractError("Preserve the existing operator-approved support line.")
    all_copy = " ".join((header, description, visible))
    retired = (data["editorial"]["explicitly_rejected"]
               + data["editorial"]["unapproved_superseded"]
               + [data["editorial"]["previous_supporting_copy"]])
    for phrase in retired:
        if contains_words(all_copy, phrase):
            raise BrandContractError("Rejected or retired wording was introduced into new visual copy.")
    return {"platform": platform, "contract_sha256": digest, "copy_preflight": "pass",
            "visual_review": "still_required", "publish_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("audit", help="Validate the one editorial owner without modifying art.")
    emission = sub.add_parser("packet", help="Print the deterministic pre-dispatch art packet.")
    emission.add_argument("--platform", required=True, choices=("github", "linkedin"))
    preview = sub.add_parser("validate-svg", help="Validate the candidate SVG copy and native size.")
    preview.add_argument("--platform", required=True, choices=("github", "linkedin"))
    preview.add_argument("--source", type=Path, required=True)
    preview.add_argument("--contract-sha256")
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            source, digest = load_contract()
            print("PASS brand-copy contract " + source["contract_id"] + " SHA-256 " + digest)
        elif args.command == "packet":
            print(json.dumps(packet(args.platform), indent=2, sort_keys=True))
        else:
            print(json.dumps(inspect_candidate_svg(args.source.read_bytes(), args.platform,
                                                   args.contract_sha256), sort_keys=True))
    except (BrandContractError, OSError, UnicodeError, ValueError, KeyError) as exc:
        parser.exit(1, "FAIL: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
