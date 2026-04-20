"""Convert a MusicXML file (plain .xml / .musicxml or MuseScore-compressed .mxl)
to ABC notation.

This is a thin wrapper around the bundled ``data/xml2abc.py`` (Wim Vree's
xml2abc), which already handles:

  * MuseScore-compressed ``.mxl`` archives (via ``zipfile``),
  * pickup / anacrusis measures,
  * mid-piece time-signature changes (e.g. 4/4 -> 2/4 -> 6/8).

We invoke it with the same flags NotaGen's own preprocessing pipeline uses
(see ``data/1_batch_xml2abc.py``): ``-d 8 -c 6 -x``.

Usage:
    python musicxml_to_abc.py <input.mxl|.xml|.musicxml> [output.abc]

If the output path is omitted it defaults to the input path with its
extension replaced by ``.abc``.
"""

from __future__ import annotations

import os
import subprocess
import sys

SUPPORTED_EXTS = (".mxl", ".xml", ".musicxml")


def convert(input_path: str, output_path: str | None = None) -> str:
    """Convert ``input_path`` to ABC. Returns the path written."""
    input_path = os.path.abspath(input_path)
    if not os.path.isfile(input_path):
        raise FileNotFoundError(input_path)

    ext = os.path.splitext(input_path)[1].lower()
    if ext not in SUPPORTED_EXTS:
        raise ValueError(
            f"Unsupported extension {ext!r}; expected one of {SUPPORTED_EXTS}"
        )

    if output_path is None:
        output_path = os.path.splitext(input_path)[0] + ".abc"
    output_path = os.path.abspath(output_path)

    xml2abc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xml2abc.py")
    if not os.path.isfile(xml2abc):
        raise FileNotFoundError(
            f"Could not find bundled xml2abc.py at {xml2abc}"
        )

    # Flags match NotaGen's own preprocessing pipeline:
    #   -d 8  : set L:1/8 as the default unit length
    #   -c 6  : credit-text filter level
    #   -x    : no automatic line breaks (one tune on long lines)
    cmd = [sys.executable, xml2abc, "-d", "8", "-c", "6", "-x", input_path]

    # Force UTF-8 so titles / lyrics with CJK characters don't crash on
    # Windows consoles (cp1252 default).
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        check=False,
    )

    stdout = proc.stdout.decode("utf-8", errors="replace")
    stderr = proc.stderr.decode("utf-8", errors="replace")

    if proc.returncode != 0 or not stdout.strip():
        raise RuntimeError(
            "xml2abc.py produced no output.\n"
            f"stderr:\n{stderr}"
        )

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(stdout)

    return output_path


def main(argv: list[str]) -> int:
    if len(argv) < 2 or len(argv) > 3 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) >= 2 and argv[1] in ("-h", "--help") else 1

    input_path = argv[1]
    output_path = argv[2] if len(argv) == 3 else None
    try:
        written = convert(input_path, output_path)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"wrote {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))