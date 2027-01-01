"""Package a native release build or checksum all four archives in target/dist."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


DIST = Path("target/dist")
TARGETS = {
    "aarch64-apple-darwin": "hizuke-macos-arm64.tar.gz",
    "x86_64-unknown-linux-gnu": "hizuke-linux-x64-gnu.tar.gz",
    "aarch64-pc-windows-msvc": "hizuke-windows-arm64.zip",
    "x86_64-pc-windows-msvc": "hizuke-windows-x64.zip",
}
FILES = (
    "README.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY_LICENSES.txt", "icon.svg",
    "completions/_hizuke", "completions/hizuke.bash", "completions/hizuke.fish",
)


def require_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise SystemExit(f"Missing or empty file: {path}")


def release_version():
    metadata = subprocess.check_output(
        ["cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"]
    )
    crate, = json.loads(metadata)["packages"]
    return crate["version"]


def binary_target(path):
    # Windows on ARM and Rosetta can run a binary of the wrong architecture.
    with path.open("rb") as file:
        header = file.read(64)
        if header.startswith(b"\xcf\xfa\xed\xfe\x0c\x00\x00\x01"):  # Mach-O arm64
            return "aarch64-apple-darwin"
        if header.startswith(b"\x7fELF\x02\x01") and header[18:20] == b"\x3e\x00":
            return "x86_64-unknown-linux-gnu"
        if header.startswith(b"MZ"):
            file.seek(int.from_bytes(header[60:64], "little"))
            signature = file.read(6)
            if signature == b"PE\x00\x00\x64\xaa":
                return "aarch64-pc-windows-msvc"
            if signature == b"PE\x00\x00\x64\x86":
                return "x86_64-pc-windows-msvc"
    raise SystemExit(f"Unsupported executable: {path}")


def smoke_test(binary, host, version):
    if binary_target(binary) != host:
        raise SystemExit(f"Expected a {host} executable: {binary}")
    output = subprocess.check_output([binary, "--version"]).strip()
    if output != f"hizuke {version}".encode():
        raise SystemExit(f"Expected hizuke {version}, got {output!r}")
    subprocess.run([binary, "--help"], check=True, stdout=subprocess.DEVNULL)
    preview = subprocess.check_output([binary, "preview", "tests/fixtures", "--json"])
    rows = {row["source"]: row["target"] for row in json.loads(preview)["rows"]}
    if rows.get("exif.jpg") != "2016-05-04 03.02.01.jpg":
        raise SystemExit("Extracted executable failed the EXIF preview check")


def package():
    rustc = subprocess.check_output(["rustc", "-vV"], text=True)
    host = next(line[6:] for line in rustc.splitlines() if line.startswith("host: "))
    if host not in TARGETS:
        raise SystemExit(f"Unsupported release host: {host}")
    version = release_version()
    archive = DIST / TARGETS[host]
    windows = archive.suffix == ".zip"
    binary = Path("target/release") / ("hizuke.exe" if windows else "hizuke")
    suffix = archive.name.removeprefix("hizuke-").removesuffix(".zip" if windows else ".tar.gz")
    folder = f"hizuke-{version}-{suffix}"

    DIST.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIST.parent) as tmp:
        stage = Path(tmp) / folder
        stage.mkdir()
        require_file(binary)
        shutil.copy2(binary, stage)
        for name in FILES:
            require_file(Path(name))
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(name, dest)

        packed = shutil.make_archive(str(stage), "zip" if windows else "gztar", tmp, folder)
        unpacked = Path(tmp) / "unpacked"
        shutil.unpack_archive(packed, unpacked)
        smoke_test(unpacked / folder / binary.name, host, version)
        Path(packed).replace(archive)
        print(archive)


def checksums():
    expected = set(TARGETS.values())
    actual = {path.name for path in DIST.glob("*")} - {"SHA256SUMS"}
    if actual != expected:
        raise SystemExit(f"Missing or unexpected archives: {sorted(expected ^ actual)}")
    lines = []
    for name in sorted(expected):
        path = DIST / name
        require_file(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {name}\n")
    (DIST / "SHA256SUMS").write_bytes("".join(lines).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checksums", action="store_true", help="write SHA256SUMS instead of packaging")
    if parser.parse_args().checksums:
        checksums()
    else:
        package()
