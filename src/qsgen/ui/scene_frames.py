"""Read the latest native frame without PNG/PPM files or GUI-thread decoding."""
import mmap
import struct
import sys

from PySide6.QtGui import QImage

HEADER = struct.Struct("<8s6I2QI12x")
FORMATS = {
    0: QImage.Format_ARGB32, 1: QImage.Format_RGB32,
    0x34324241: QImage.Format_RGBA8888, 0x34324258: QImage.Format_RGBX8888,
}


class SceneFrames:
    def __init__(self):
        self.mapping = None
        self.identity = None
        self.sequence = 0

    def close(self):
        if self.mapping is not None:
            self.mapping.close()
        self.mapping = self.identity = None
        self.sequence = 0

    def read(self, path):
        if sys.byteorder != "little":
            return None
        try:
            stat = path.stat()
            identity = (str(path), stat.st_dev, stat.st_ino, stat.st_size)
            if identity != self.identity:
                self.close()
                if stat.st_size < HEADER.size or stat.st_size > 1024*1024*1024:
                    return None
                with path.open("rb") as stream:
                    self.mapping = mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ)
                self.identity = identity
            magic, version, w, h, stride, fmt, flags, seq, _timestamp, slot = HEADER.unpack_from(self.mapping)
            if (magic != b"QSGFRAME" or version != 1 or seq == 0 or seq & 1
                    or seq == self.sequence or not 0 < w <= 8192 or not 0 < h <= 8192
                    or not w*4 <= stride <= 8192*8 or slot > 1 or fmt not in FORMATS):
                return None
            length = stride*h
            if 64+length*2 != len(self.mapping):
                return None
            view = memoryview(self.mapping)[64+slot*length:64+(slot+1)*length]
            try:
                borrowed = QImage(view,w,h,stride,FORMATS[fmt])
                image = borrowed.copy()
                del borrowed
            finally:
                view.release()
            # Writer can publish while we copy. Drop the frame, never block the
            # UI or show mixed buffers; the next timer reads the newest frame.
            if struct.unpack_from("<Q",self.mapping,32)[0] != seq:
                return None
            self.sequence = seq
            return image.mirrored(False,True) if flags & 1 else image
        except (OSError, ValueError, struct.error):
            return None
