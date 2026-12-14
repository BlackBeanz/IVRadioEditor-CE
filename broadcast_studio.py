"""Integrated broadcast builder using the editor's audio pipeline."""
import json
import tempfile
from pathlib import Path
from pydub import AudioSegment
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget,
    QPushButton, QFileDialog, QMessageBox, QSpinBox, QLabel)
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

def compile_mix(paths, output, fade=0):
    if not paths:
        raise ValueError("Add at least one audio clip.")
    mix = None
    for path in paths:
        clip = AudioSegment.from_file(path).set_frame_rate(44100).set_channels(2).set_sample_width(2)
        if not len(clip):
            raise ValueError("Empty clip: " + path)
        mix = clip if mix is None else mix.append(clip, crossfade=min(fade, len(mix), len(clip)))
    mix.export(output, format="wav")

def open_studio(parent, install):
    dialog = QDialog(parent)
    dialog.setWindowTitle("Liberty City Radio Studio")
    dialog.resize(760, 520)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("Broadcast timeline — songs, DJ clips, jingles and adverts in playback order"))
    clips = QListWidget()
    layout.addWidget(clips)
    fade = QSpinBox()
    fade.setRange(0, 10000)
    fade.setSuffix(" ms crossfade")
    layout.addWidget(fade)
    player = QMediaPlayer(dialog)
    output = QAudioOutput(dialog)
    player.setAudioOutput(output)
    def paths():
        return [clips.item(i).text() for i in range(clips.count())]
    def add():
        files, _ = QFileDialog.getOpenFileNames(dialog, "Add audio clips", "", "Audio (*.wav *.mp3 *.ogg *.flac *.m4a)")
        clips.addItems(files)
    def move(delta):
        i = clips.currentRow()
        if i >= 0 and 0 <= i + delta < clips.count():
            clips.insertItem(i + delta, clips.takeItem(i))
            clips.setCurrentRow(i + delta)
    def remove():
        if clips.currentRow() >= 0:
            clips.takeItem(clips.currentRow())
    def save():
        name, _ = QFileDialog.getSaveFileName(dialog, "Save project", "", "JSON (*.json)")
        if name:
            Path(name).write_text(json.dumps({"clips": paths(), "crossfade": fade.value()}, indent=2), encoding="utf-8")
    def load():
        name, _ = QFileDialog.getOpenFileName(dialog, "Open project", "", "JSON (*.json)")
        if name:
            data = json.loads(Path(name).read_text(encoding="utf-8"))
            clips.clear()
            clips.addItems(data["clips"])
            fade.setValue(data.get("crossfade", 0))
    with tempfile.TemporaryDirectory() as work:
        wav = str(Path(work) / "broadcast.wav")
        def render():
            player.stop()
            player.setSource(QUrl())
            compile_mix(paths(), wav, fade.value())
        def preview():
            render()
            player.setSource(QUrl.fromLocalFile(wav))
            player.play()
        def export():
            name, _ = QFileDialog.getSaveFileName(dialog, "Export WAV", "", "WAV (*.wav)")
            if name:
                compile_mix(paths(), name, fade.value())
        def commit():
            if QMessageBox.question(dialog, "Install broadcast", "Replace the selected native broadcast? Audio will be fitted to its original duration.") != QMessageBox.StandardButton.Yes:
                return
            render()
            install(wav)
            QMessageBox.information(dialog, "Installed", "Archive verified. Test playback in game.")
        def guarded(fn):
            def run():
                try:
                    fn()
                except Exception as exc:
                    QMessageBox.critical(dialog, "Studio error", str(exc))
            return run
        for actions in ((("Add clips", add), ("Remove", remove), ("Up", lambda: move(-1)), ("Down", lambda: move(1)), ("Save", save), ("Load", load)),
                        (("Preview", preview), ("Stop", player.stop), ("Export WAV", export), ("Compile and install", commit))):
            row = QHBoxLayout()
            for label, fn in actions:
                button = QPushButton(label)
                button.clicked.connect(guarded(fn))
                row.addWidget(button)
            layout.addLayout(row)
        dialog.exec()
        player.stop()
        player.setSource(QUrl())
