#!/usr/bin/env python3
"""Submit an exact release source to OBS and retrieve its signed noarch RPM."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "packaging/release.json").read_text())
PROJECT = CONFIG["obs"]["project"]
PACKAGE = CONFIG["package"]
REPOSITORY = CONFIG["obs"]["repository"]
ARCHES = set(CONFIG["obs"]["architectures"])


def run(*args, cwd=None):
    return subprocess.check_output([str(a) for a in args], cwd=cwd, text=True)


def active_results(xml):
    required = {(REPOSITORY, arch) for arch in ARCHES}
    results = {}
    for result in ET.fromstring(xml).findall("result"):
        target = (result.get("repository"), result.get("arch"))
        status = result.find(f"status[@package='{PACKAGE}']")
        code = status.get("code") if status is not None else "unknown"
        if target in required or (status is not None and code not in {"disabled", "excluded"}):
            results[target] = (result, code)
    return results


def builds_ready(xml):
    results = active_results(xml)
    if not {(REPOSITORY, arch) for arch in ARCHES}.issubset(results):
        return False
    ready = True
    for (repository, arch), (result, code) in results.items():
        if result.get("dirty", "false") != "false":
            ready = False
            continue
        if code in {"failed", "broken", "unresolvable", "disabled", "excluded"}:
            raise RuntimeError(f"OBS {repository}/{arch}: {code}")
        if code != "succeeded" or result.get("state") != "published":
            ready = False
    return ready


def validate_rpmlint(log, target):
    summaries = re.findall(r"\b(\d+) errors?,\s+(\d+) warnings?,[^\n]*?\b(\d+) badness\b", log)
    if not summaries:
        raise ValueError(f"OBS {target}: RPMLint summary is missing")
    if any(any(int(count) for count in summary) for summary in summaries):
        findings = [line for line in log.splitlines() if re.search(r"\s[EW]:|\d+ errors?,\s+\d+ warnings?", line)]
        raise ValueError(f"OBS {target}: RPMLint reported findings:\n" + "\n".join(findings))
    print(f"OBS {target}: RPMLint 0 errors, 0 warnings, 0 badness", flush=True)


def validate_changelog(changelog):
    lines = changelog.splitlines()
    if len(lines) < 2 or not re.fullmatch(r"-{20,}", lines[0]):
        raise ValueError("Missing OBS changelog header")
    timestamp, separator, author = lines[1].partition(" - ")
    if not separator or not re.fullmatch(r"(?:[^<>]+ <[^<>\s@]+@[^<>\s@]+>|[^<>\s@]+@[^<>\s@]+)", author):
        raise ValueError("OBS changelog author must include an email address")
    datetime.strptime(timestamp, "%a %b %d %H:%M:%S UTC %Y")


def validate_rpm_info(info, version, source_md5):
    name, actual_version, arch, vendor, signature, disturl = info.strip().split("\t")
    if (name != PACKAGE or actual_version != version or arch != "noarch"
            or vendor != f"obs://build.opensuse.org/{PROJECT}"
            or signature in {"", "(none)"}
            or disturl != f"obs://build.opensuse.org/{PROJECT}/{REPOSITORY}/{source_md5}-{PACKAGE}"):
        raise ValueError(f"Unexpected RPM provenance/version/signature: {info.strip()}")


def main():
    global CONFIG, PROJECT, PACKAGE, REPOSITORY, ARCHES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "obs-rpms")
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+(?:\.[0-9]+)?", args.tag):
        parser.error("tag must have the form vX.Y or vX.Y.Z")
    version = args.tag[1:]
    CONFIG = json.loads(run("git", "show", f"{args.tag}:packaging/release.json", cwd=ROOT))
    PROJECT, PACKAGE = CONFIG["obs"]["project"], CONFIG["package"]
    REPOSITORY, ARCHES = CONFIG["obs"]["repository"], set(CONFIG["obs"]["architectures"])
    if not PROJECT or not re.fullmatch(r"[A-Za-z0-9_:.-]+", PROJECT):
        parser.error("Configure your own OBS project in packaging/release.json first")
    if not re.fullmatch(r"[a-z][a-z0-9-]*", PACKAGE) or "x86_64" not in ARCHES:
        parser.error("Invalid package name or missing x86_64 download architecture")
    metadata = json.loads(run("git", "show", f"{args.tag}:package/metadata.json", cwd=ROOT))
    if metadata["KPlugin"]["Version"] != version:
        parser.error("tag does not match widget metadata")
    commit = run("git", "rev-parse", f"{args.tag}^{{commit}}", cwd=ROOT).strip()
    with tempfile.TemporaryDirectory(prefix="plasmoid-obs-") as directory:
        checkout = Path(directory) / "package"
        print(run("osc", "checkout", f"{PROJECT}/{PACKAGE}", "-o", checkout), flush=True)
        for old in checkout.glob(f"{PACKAGE}-*.tar.gz"):
            if old.name != f"{PACKAGE}-{version}.tar.gz":
                print(run("osc", "delete", old.name, cwd=checkout), flush=True)
        if (checkout / "_service").exists():
            raise RuntimeError("Use a release-only OBS package without a moving source service")
        spec = run("git", "show", f"{args.tag}:packaging/widget.spec", cwd=ROOT)
        if not re.search(rf"^Name:\s+{re.escape(PACKAGE)}\s*$", spec, re.M):
            raise ValueError("RPM Name must match the configured package and OBS spec filename")
        if not re.search(r"^BuildArch:\s+noarch\s*$", spec, re.M):
            raise ValueError("This release tool requires a pure-QML noarch RPM")
        other_specs = [path for path in checkout.glob("*.spec") if path.name != f"{PACKAGE}.spec"]
        if other_specs:
            raise ValueError(f"Unexpected OBS spec filenames: {other_specs}; migrate to {PACKAGE}.spec first")
        (checkout / f"{PACKAGE}.spec").write_text(re.sub(r"^Version:.*$", f"Version:        {version}", spec, flags=re.M))
        changelog = run("git", "show", f"{args.tag}:packaging/widget.changes", cwd=ROOT)
        validate_changelog(changelog)
        (checkout / f"{PACKAGE}.changes").write_text(changelog)
        run("git", "archive", "--format=tar.gz", f"--prefix={PACKAGE}-{version}/",
            "--output", checkout / f"{PACKAGE}-{version}.tar.gz", commit, cwd=ROOT)
        print(run("osc", "addremove", cwd=checkout), flush=True)
        if run("osc", "status", cwd=checkout).strip():
            print(run("osc", "commit", "-m", f"Release {args.tag} from {commit}", cwd=checkout), flush=True)
        source = ET.fromstring(run("osc", "api", f"/source/{PROJECT}/{PACKAGE}"))
        expected_md5 = source.get("srcmd5")
        if not expected_md5:
            raise RuntimeError("OBS did not return a source checksum")
        print(f"Waiting for OBS source {expected_md5} ({commit})", flush=True)
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            xml = run("osc", "api", f"/build/{PROJECT}/_result?package={PACKAGE}")
            print(xml, flush=True)
            if builds_ready(xml):
                matching = True
                targets = sorted(active_results(xml))
                for repository, arch in targets:
                    info = ET.fromstring(run("osc", "api", f"/build/{PROJECT}/{repository}/{arch}/{PACKAGE}/_buildinfo"))
                    matching &= info.findtext("srcmd5") == expected_md5
                if matching:
                    for repository, arch in targets:
                        log = run("osc", "api", f"/build/{PROJECT}/{repository}/{arch}/{PACKAGE}/rpmlint.log")
                        validate_rpmlint(log, f"{repository}/{arch}")
                    break
            time.sleep(20)
        else:
            raise TimeoutError("OBS has not published the requested source on all architectures")
        download = Path(directory) / "binaries"
        download.mkdir()
        print(run("osc", "getbinaries", PROJECT, PACKAGE, REPOSITORY, "x86_64", "-d", download), flush=True)
        rpms = list(download.glob(f"{PACKAGE}-*.noarch.rpm"))
        if len(rpms) != 1:
            raise RuntimeError(f"Expected one noarch RPM, got {rpms}")
        info = run("rpm", "-qp", "--qf", "%{NAME}\t%{VERSION}\t%{ARCH}\t%{VENDOR}\t%{RSAHEADER:pgpsig}\t%{DISTURL}", rpms[0])
        validate_rpm_info(info, version, expected_md5)
        # Check the signature cryptographically against this project's OBS key,
        # in a disposable RPM database rather than importing keys on the host.
        key = Path(directory) / "obs-key.asc"
        key.write_text(run("osc", "api", f"/source/{PROJECT}/_pubkey"))
        database = Path(directory) / "rpmdb"
        database.mkdir()
        run("rpm", "--dbpath", database, "--initdb")
        run("rpm", "--dbpath", database, "--import", key)
        print(run("rpm", "--dbpath", database, "--checksig", rpms[0]), flush=True)
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rpms[0], output / rpms[0].name)
        print(f"Verified OBS RPM: {rpms[0].name}", flush=True)


if __name__ == "__main__":
    main()
