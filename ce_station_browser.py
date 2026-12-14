"""Complete Edition radio browser. Fixed-duration replacements only."""
from pathlib import Path
import os
import shutil
import tempfile
from radio_archive import RadioParser, rebuild_archive_entry, check_archive_layout
from audio_utils import replace_special_audio

# Explicit mappings for confirmed shared episode streams.
MIXES = {"E1_BEAT_MIX_P1": "The Beat 102.7", "E1_BEAT_MIX_P2": "The Beat 102.7",
         "EUROBEAT_MIX": "Vladivostok FM"}
NAMES = {"radio_beat_95": "The Beat 102.7", "radio_afro_beat": "IF99"}

def catalog(root):
    root = Path(root)
    rows = []
    errors = []
    for campaign in ("", "TLAD", "TBoGT"):
        folder = root / campaign / "pc/audio/sfx"
        if not folder.is_dir():
            continue
        for archive in sorted(folder.iterdir()):
            stem = archive.stem.lower()
            if archive.suffix.lower() != ".rpf" or not (stem.startswith("radio_") or stem in ("ep1_sfx", "ep2_sfx")):
                continue
            relative = archive.relative_to(root)
            override = root / "update" / relative
            try:
                parser = RadioParser(str(override if override.exists() else archive), str(root / "GTAIV.exe"))
                for e in parser.paths:
                    name = e["path"].rsplit("/", 1)[-1]
                    if stem.startswith("radio_"):
                        if name.startswith(("ID_", "SOLO_")):
                            continue
                        station = NAMES.get(stem, stem.removeprefix("radio_").replace("_", " ").upper())
                    elif name in MIXES:
                        station = MIXES[name]
                    else:
                        continue
                    rows.append((station, campaign or "GTA IV", str(relative), e["path"]))
            except Exception as exc:
                errors.append(f"{relative}: {exc}")
    return sorted(rows), errors

def replace(root, relative, target, audio):
    root = Path(root)
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid archive path")
    base = root / relative
    dest = root / "update" / relative
    source = dest if dest.exists() else base
    exe = str(root / "GTAIV.exe")
    parser = RadioParser(str(source), exe)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        parser.extract_file(target, work)
        encoded = Path(work) / target.rsplit("/", 1)[-1]
        replace_special_audio(str(encoded), audio, parser.known_filenames, preserve_duration=True)
        staged = Path(work) / "staged.rpf"
        rebuild_archive_entry(str(staged), parser, target, str(encoded))
        check = RadioParser(str(staged), exe)
        check_archive_layout(check)
        before = {e["path"]: e for e in parser.paths}
        after = {e["path"]: e for e in check.paths}
        if before.keys() != after.keys():
            raise ValueError("Archive directory changed")
        with source.open("rb") as old, staged.open("rb") as new:
            for name, e in before.items():
                other = after[name]
                expected = encoded.open("rb") if name == target else old
                try:
                    size = encoded.stat().st_size if name == target else e["size"]
                    if size != other["size"]:
                        raise ValueError("Size mismatch: " + name)
                    expected.seek(0 if name == target else e["offset"])
                    new.seek(other["offset"])
                    while size:
                        n = min(size, 1048576)
                        if expected.read(n) != new.read(n):
                            raise ValueError("Payload mismatch: " + name)
                        size -= n
                finally:
                    if name == target:
                        expected.close()
        backup = dest.with_name(dest.name + ".ce-original")
        if not backup.exists():
            pending = Path(work) / "backup"
            shutil.copy2(source, pending)
            os.replace(pending, backup)
        os.replace(staged, dest)

def build_library(parent, root):
    from PySide6.QtWidgets import QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem, QPushButton, QFileDialog, QMessageBox, QLabel
    from PySide6.QtCore import Qt
    dialog = QWidget(parent)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("Fixed-duration replacements • FusionFix only • close GTA IV first"))
    tree = QTreeWidget()
    tree.setHeaderLabels(["Station / broadcast", "Campaign", "Archive"])
    layout.addWidget(tree)
    rows, errors = catalog(root)
    groups = {}
    for station, campaign, relative, entry in rows:
        if station not in groups:
            groups[station] = QTreeWidgetItem(tree, [station])
        item = QTreeWidgetItem(groups[station], [entry.rsplit("/", 1)[-1], campaign, relative])
        item.setData(0, Qt.ItemDataRole.UserRole, (relative, entry))
    layout.addWidget(QLabel(f"{len(rows)} entries; {len(errors)} archive errors. Episode mapping is partial."))
    button = QPushButton("Replace selected broadcast")
    layout.addWidget(button)
    def run():
        item = tree.currentItem()
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not data:
            return
        audio, _ = QFileDialog.getOpenFileName(dialog, "Select replacement audio", "", "Audio (*.wav *.mp3 *.ogg *.flac *.m4a)")
        if not audio:
            return
        button.setEnabled(False)
        try:
            replace(root, *data, audio)
            QMessageBox.information(dialog, "Installed", "Archive verified. Test playback in GTA IV.")
        except Exception as exc:
            QMessageBox.critical(dialog, "Replacement failed", str(exc))
        finally:
            button.setEnabled(True)
    button.clicked.connect(run)
    studio = QPushButton("Build broadcast and install")
    layout.addWidget(studio)
    def build():
        item = tree.currentItem()
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if data:
            from broadcast_studio import open_studio
            open_studio(dialog, lambda audio: replace(root, *data, audio))
    studio.clicked.connect(build)
    return dialog

def open_browser(parent, root):
    from PySide6.QtWidgets import QDialog, QVBoxLayout
    dialog = QDialog(parent)
    dialog.resize(850, 600)
    QVBoxLayout(dialog).addWidget(build_library(dialog, root))
    dialog.exec()
