"""Read-only inventory of base and episode radio assets; no game files changed."""
import argparse
import hashlib
import json
from pathlib import Path
import re

def inventory(root, station="beat"):
    root = Path(root).resolve()
    if not (root / "GTAIV.exe").is_file():
        raise ValueError("Select the directory containing GTAIV.exe")
    records = []
    for prefix in ("", "update", "TLAD", "TBoGT", "update/TLAD", "update/TBoGT"):
        audio = root / prefix / "pc" / "audio"
        if not audio.is_dir():
            continue
        for path in sorted(audio.rglob("*")):
            name = path.name.lower()
            if not path.is_file() or not (name.endswith((".dat15", ".dat16", ".xml")) or
                    name.endswith(".rpf") and (station.lower() in name or "ep1" in name or "ep2" in name or "extra" in name)):
                continue
            digest = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(block)
            item = {"path": path.relative_to(root).as_posix(), "size": path.stat().st_size,
                    "sha256": digest.hexdigest()}
            if name.endswith((".dat15", ".dat16")):
                item["readable_station_strings"] = sorted({s.decode("ascii") for s in
                    re.findall(rb"[ -~]{5,}", path.read_bytes()) if station.lower().encode() in s.lower()})
            records.append(item)
    return {"station": station, "files": records,
            "note": "Inventory only; presence and readable strings do not establish runtime selection."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_directory")
    parser.add_argument("--station", default="beat")
    args = parser.parse_args()
    print(json.dumps(inventory(args.game_directory, args.station), indent=2))
