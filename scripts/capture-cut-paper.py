"""Reproduce the bar, dial and spectrum design sheets with offline examples."""
import os
import subprocess
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from qsgen.bar_design import MATERIAL_BAR_PRESETS  # noqa: E402
from qsgen.clock_dials import DIALS  # noqa: E402
from qsgen.expressive_pack import FAMILIES  # noqa: E402
from qsgen.material import apply_material_bar, material_tokens  # noqa: E402
from qsgen.model import Project, Widget  # noqa: E402
from qsgen.ui.desktop import DesktopCanvas  # noqa: E402
from qsgen.ui.material_components import load_typeface  # noqa: E402
from qsgen.ui.preview import draw_bar  # noqa: E402
from qsgen.ui.style_gallery import illustration, render  # noqa: E402

app=QApplication([])
load_typeface()
target=Path("docs/screenshots")
target.mkdir(parents=True,exist_ok=True)
project=Project(materialTone="Dark",font="Roboto Flex",widgets=[
    Widget("launcher","left"),Widget("notes","left"),Widget("focus","left"),
    Widget("clock","center"),Widget("calendar","right"),Widget("volume","right"),Widget("battery","right")])
tokens=material_tokens(project)


def sheet(height):
    image=QImage(1240,height,QImage.Format_ARGB32_Premultiplied)
    image.fill(QColor(tokens["surface"]))
    pen=QPainter(image)
    pen.setRenderHint(QPainter.Antialiasing)
    return image,pen


def label(text,rect,size=16):
    font=QFont("Roboto Flex")
    font.setPixelSize(size)
    font.setWeight(QFont.DemiBold)
    pen.setFont(font)
    pen.setPen(QColor(tokens["onSurface"]))
    pen.drawText(rect,Qt.AlignVCenter|Qt.AlignLeft,text)


image,pen=sheet(118+len(MATERIAL_BAR_PRESETS)*104)
label("Tidelines   /   Bar presets",QRectF(30,18,900,60),32)
for i,name in enumerate(MATERIAL_BAR_PRESETS):
    apply_material_bar(project,name)
    y=92+104*i
    label(name,QRectF(32,y,172,100))
    _,overflow=draw_bar(pen,QRectF(200,y+(100-project.height)/2,1010,project.height),project,phase=1.6)
    assert not overflow,name
pen.end()
assert image.save(str(target/"tidelines-bars.png"))

canvas=DesktopCanvas(project)
canvas.motion_phase=1.6
image,pen=sheet(530+350+150*((len(FAMILIES)+5)//6))
label("Clock Studio",QRectF(30,16,900,56),32)
for i,key in enumerate(DIALS):
    card=illustration(project,"clock",key)
    card.props["dialTheme"]=("Iris ink","Citrus cream","Sea glass","Cherry soda",
                             "Night garden","Blue porcelain","Rose quartz","Monochrome")[i]
    card.width=card.height=320
    x,y=i%4*300,i//4*350
    render(canvas,card,pen,QRectF(30+x,90+y,280,280))
    label(DIALS[key]["name"],QRectF(40+x,384+y,280,28),19)
label("Spectra   /   Sample audio levels",QRectF(30,801,1000,56),32)
for i,(key,(name,_)) in enumerate(FAMILIES.items()):
    card=illustration(project,"visualizer",key)
    x,y=30+i%6*200,875+i//6*150
    render(canvas,card,pen,QRectF(x,y,180,105))
    label(name,QRectF(x+4,y+108,180,22))
pen.end()
assert image.save(str(target/"tidelines-dials-and-spectra.png"))

# Freeze the sample text and disable desktop motion so this loop shows just
# the independent bar animation. Inline clocks have no rotating rim to jump
# across the loop boundary. The last sample is one frame before the seam.
project.materialAmbientMotion=False
with tempfile.TemporaryDirectory(prefix="qsgen-bars-") as directory:
    for frame in range(120):
        image,pen=sheet(470)
        label("Tidelines   /   Bar motion",QRectF(30,10,900,60),32)
        for i,name in enumerate(("Folded console","Stair rail","Boardwalk","Breakwater")):
            apply_material_bar(project,name)
            y=76+i*96
            label(name,QRectF(32,y,172,96),18)
            draw_bar(pen,QRectF(200,y+(96-project.height)/2,1010,project.height),project,phase=frame/20)
        pen.end()
        assert image.save(str(Path(directory)/f"{frame:03}.png"))
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","20","-i",str(Path(directory)/"%03d.png"),
                    "-filter_complex","[0:v]split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
                    "-loop","0",str(target/"tidelines-bars.gif")],check=True)
