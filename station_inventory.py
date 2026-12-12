"""Read-only station discovery, including unknown names and hidden entries."""
import argparse
import json
from pathlib import Path
from radio_archive import RadioParser
from radio_stream import StreamMetadata

def scan(root, station):
    root = Path(root).resolve()
    exe = root / "GTAIV.exe"
    if not exe.is_file():
        raise ValueError("GTAIV.exe not found")
    needle = station.lower()
    results = []
    errors = []
    for prefix in ("", "update", "TLAD", "TBoGT", "update/TLAD", "update/TBoGT"):
        folder = root / prefix / "pc" / "audio" / "sfx"
        for archive in sorted(folder.glob("*.rpf")):
            try:
                parser = RadioParser(str(archive), str(exe))
                for entry in parser.paths:
                    path = entry["path"]
                    named = needle in path.lower() or needle in archive.name.lower()
                    if not named:
                        continue
                    row = {"archive": archive.relative_to(root).as_posix(),
                           "entry": path, "offset": entry["offset"], "size": entry["size"]}
                    # Read the header only, with offsets relative to the entry.
                    import struct
                    with archive.open("rb") as stream:
                        stream.seek(entry["offset"])
                        raw = stream.read(48)
                        if len(raw) == 48:
                            end, _, _, _, directory, events, count, groups, start = struct.unpack("<QIIIQQIII", raw)
                            if 0 < count <= 16 and 48 <= directory <= events <= end <= start <= entry["size"] and directory + 16*count <= events:
                                stream.seek(entry["offset"] + directory)
                                row["channels"] = []
                                for _ in range(count):
                                    _, h, _ = struct.unpack("<QII", stream.read(16))
                                    row["channels"].append({"hash": h, "name": parser.known_filenames.get(h)})
                                row["event_groups"] = groups
                    results.append(row)
            except Exception as exc:
                errors.append({"archive": str(archive.relative_to(root)), "error": str(exc)})
    return {"station": station, "entries": results, "errors": errors,
            "note": "Name matches are candidates, not proof of runtime routing. No files modified."}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game_directory")
    p.add_argument("--station", default="beat")
    p.add_argument("--output", default="station_inventory.json")
    args = p.parse_args()
    report = scan(args.game_directory, args.station)
    Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Found {len(report['entries'])} entries; {len(report['errors'])} archive errors. Report: {args.output}")
