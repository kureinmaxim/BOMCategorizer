"""Resource layout and final integrity checks for the macOS py2app bundle."""

import argparse
from collections import defaultdict
from pathlib import Path
import plistlib
import re
import shutil
import subprocess


def package_data_files(package_root: Path, edition: str):
    """Produce setuptools data-file groups without flattening the package."""
    groups = defaultdict(list)
    for path in sorted(package_root.rglob("*")):
        relative = path.relative_to(package_root)
        if edition == "modern" and relative == Path("gui.py"):
            continue
        if edition != "modern" and relative.parts[0] == "gui":
            continue
        if path.is_file() and path.suffix in {".py", ".md"} and not any(
            part.startswith(".") or part == "__pycache__" for part in relative.parts
        ):
            target = Path(package_root.name) / relative.parent
            groups[target.as_posix()].append(path.as_posix())
    return sorted(groups.items())


def output(*args):
    return subprocess.check_output(args, text=True)


def validate_dylib(path):
    return subprocess.run(
        ["codesign", "--verify", "--strict", str(path)], capture_output=True
    ).returncode == 0


def repair_liblzma_if_needed(app: Path, executable: Path):
    """Restore a broken py2app copy from the active interpreter's dependency."""
    bundled = app / "Contents" / "Frameworks" / "liblzma.5.dylib"
    if not bundled.is_file() or validate_dylib(bundled):
        return
    if bundled.is_symlink() or bundled.parent.is_symlink():
        raise ValueError(f"Refusing to overwrite a symlink: {bundled}")

    import _lzma

    libpaths = re.findall(r"^\s*(/[^\n]+/liblzma\.5\.dylib) \(", output("otool", "-L", _lzma.__file__), re.M)
    if len(libpaths) != 1:
        raise ValueError("Could not identify liblzma linked to the build Python")
    source = Path(libpaths[0]).resolve(strict=True)
    launch_arches = set(output("lipo", "-archs", str(executable)).split())
    source_arches = set(output("lipo", "-archs", str(source)).split())
    if not launch_arches or not launch_arches.issubset(source_arches):
        raise ValueError(f"liblzma architecture mismatch: {source_arches} vs {launch_arches}")
    if not validate_dylib(source):
        raise ValueError(f"Invalid source liblzma signature: {source}")
    install_id = output("otool", "-D", str(bundled)).splitlines()[-1].strip()
    if not install_id.startswith(("@executable_path/", "@loader_path/", "@rpath/")):
        raise ValueError(f"Unexpected bundle liblzma install name: {install_id}")
    shutil.copyfile(source, bundled)
    subprocess.run(["install_name_tool", "-id", install_id, str(bundled)], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(bundled)], check=True)


def finalize_bundle(app: Path, version: str):
    contents = app / "Contents"
    with (contents / "Info.plist").open("rb") as info:
        metadata = plistlib.load(info)
    if metadata["CFBundleShortVersionString"] != version:
        raise ValueError(f"Expected bundle version {version}, got {metadata['CFBundleShortVersionString']}")
    resources = contents / "Resources"
    required = [
        "config/config.json.template",
        "config/config_qt.json.template",
        "config/rules.json",
        "data/component_database_template.json",
        "bom_categorizer/__init__.py",
        "bom_categorizer/tru_rkm_processor.py",
    ]
    if metadata["CFBundleIdentifier"] == "com.kurein.bomcategorizer.modern":
        required += [
            "bom_categorizer/gui/__init__.py",
            "bom_categorizer/gui/main_window.py",
            "bom_categorizer/DRAG_DROP_README.md",
        ]
    missing = [path for path in required if not (resources / path).is_file()]
    if missing:
        raise ValueError(f"Missing application resources: {', '.join(missing)}")
    executable = contents / "MacOS" / metadata["CFBundleExecutable"]
    repair_liblzma_if_needed(app, executable)
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    finalize_bundle(args.app, args.version)
