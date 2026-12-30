#!/usr/bin/env python3
"""Builds dist/bond-paper-<version>.xpi from addon/ and theme/."""
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
def main():
    version = json.loads((HERE / "addon/manifest.json").read_text())["version"]
    out = HERE / "dist" / ("bond-paper-%s.xpi" % version)
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(str(out), "w", zipfile.ZIP_DEFLATED) as z:
        for folder, prefix in (("addon", ""), ("theme", "theme/")):
            for path in sorted((HERE / folder).rglob("*")):
                if not path.is_file():
                    continue
                name = prefix + path.relative_to(HERE / folder).as_posix()
                z.write(str(path), name)
        z.write(str(HERE / "LICENSE"), "LICENSE")
    print(out)


if __name__ == "__main__":
    main()
