"""Discover campaign resources without assuming archive-to-station routing."""
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Campaign:
    name: str
    directory: str
    metadata: str

CAMPAIGNS = (
    Campaign("Niko", "", "sounds.dat15"),
    Campaign("Johnny", "TLAD", "EP1_RADIO_SOUNDS.DAT15"),
    Campaign("Luis", "TBoGT", "EP2_RADIO_SOUNDS.DAT15"),
)

def find_child(directory, name):
    directory = Path(directory)
    if not directory.is_dir():
        return None
    matches = [p for p in directory.iterdir() if p.name.casefold() == name.casefold()]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous case-insensitive path: {directory / name}")
    return matches[0] if matches else None

def discover(root):
    root = Path(root)
    results = []
    for campaign in CAMPAIGNS:
        for override in (False, True):
            base = root / "update" if override else root
            if campaign.directory:
                base = find_child(base, campaign.directory)
                if base is None:
                    continue
            audio = base / "pc" / "audio"
            config = find_child(audio / "config", campaign.metadata)
            sfx = audio / "sfx"
            archives = sorted(p for p in sfx.iterdir() if p.is_file() and p.suffix.lower() == ".rpf") if sfx.is_dir() else []
            if config or archives:
                results.append({"campaign": campaign.name, "override": override,
                                "metadata": str(config) if config else None,
                                "archives": [str(p) for p in archives]})
    return results
