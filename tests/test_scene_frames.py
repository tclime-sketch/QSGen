import struct

from PySide6.QtGui import QColor

from qsgen.ui.scene_frames import HEADER, SceneFrames


def packet(path, *, sequence=2, slot=0, flags=0):
    pixels = struct.pack("<4I",0xffff0000,0xff00ff00,0xff0000ff,0xffffffff)
    header = HEADER.pack(b"QSGFRAME",1,2,2,8,1,flags,sequence,100,slot)
    path.write_bytes(header+pixels+pixels[::-1])


def test_shared_frame_copy_is_owned_and_latest_only(tmp_path):
    path = tmp_path/"frame.shm"
    packet(path)
    reader = SceneFrames()
    try:
        image = reader.read(path)
        assert image.pixelColor(0,0) == QColor("#ff0000")
        assert image.pixelColor(1,0) == QColor("#00ff00")
        assert reader.read(path) is None
        # Publishing a new slot must not mutate the image currently displayed.
        with path.open("r+b") as stream:
            stream.seek(32)
            stream.write(struct.pack("<Q",4))
            stream.seek(48)
            stream.write(struct.pack("<I",1))
        latest = reader.read(path)
        assert latest is not None
        assert image.pixelColor(0,0) == QColor("#ff0000")
        assert latest.pixel(0,0) != image.pixel(0,0)
    finally:
        reader.close()


def test_shared_frame_skips_incomplete_or_malformed_header(tmp_path):
    path = tmp_path/"frame.shm"
    reader = SceneFrames()
    try:
        assert reader.read(path) is None
        for sequence in (0,1,3):
            packet(path,sequence=sequence)
            assert reader.read(path) is None
        packet(path,slot=3)
        assert reader.read(path) is None
        path.write_bytes(b"bad")
        assert reader.read(path) is None
    finally:
        reader.close()


def test_shared_frame_remaps_replaced_file_and_y_inversion(tmp_path):
    path = tmp_path/"frame.shm"
    packet(path)
    reader = SceneFrames()
    try:
        assert reader.read(path).pixelColor(0,0) == QColor("#ff0000")
        replacement = tmp_path/"replacement"
        packet(replacement,flags=1)
        replacement.replace(path)
        assert reader.read(path).pixelColor(0,0) == QColor("#0000ff")
    finally:
        reader.close()
