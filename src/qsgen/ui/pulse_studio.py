"""Tune a draft against a local CAVA output monitor, without running a shell."""
import copy
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..generator import cava_config
from ..intrinsic_motion import MOTION_PATTERNS, motion_pattern
from ..material import material_tokens
from ..model import PULSE_INPUTS, PULSE_STYLES, DesktopWidget, Widget
from ..services import clean_process_environment
from .faces import paint_face
from .icons import icon
from .preview import draw_bar, wallpaper
from .pulse import Levels

PRESETS={
    "Drift": ("Silk",110,60,350,"Gentle sway"),
    "Club": ("Equalizer",165,100,95,"Double step"),
    "Afterglow": ("Halo",145,90,245,"Surge"),
}


class Stage(QWidget):
    def __init__(self,project):
        super().__init__()
        self.project=project
        self.tokens=material_tokens(project)
        self.levels=Levels()
        self.start=time.monotonic()
        self.last_frame=0
        self.setMinimumSize(420,298)
        self.setAccessibleName("Sample bar and widgets with live bass, mids, treble and beat meters")
        self.clock=DesktopWidget("clock",appearance="extra-rounded")
        self.card=DesktopWidget("lyrics",appearance="square")
        self.sample=copy.copy(project)
        self.sample.widgets=[Widget("launcher","left"),Widget("volume","left"),Widget("clock","center"),
                             Widget("battery","right"),Widget("controlcenter","right")]
        self.sample.barWidthPercent=100
        self.sample.height=60

    def tick(self):
        now=time.monotonic()
        if now-self.last_frame>.2 and (self.levels.hit or any(self.levels.bins)):
            self.levels.advance([0]*24,now,self.project)
        self.update()

    def paintEvent(self,event):
        project=self.project
        phase=time.monotonic()-self.start
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width=self.width()
        h=self.height()-88
        wallpaper(p,QRectF(0,0,width,h),project.colors,24)
        for key in ("pulseBar","pulseIntensity","pulseStyle","materialAmbientPattern"):
            setattr(self.sample,key,getattr(project,key))
        scale=min(.86,(width-24)/670)
        draw_bar(p,QRectF(12,14,width-24,60*scale),self.sample,scale=scale,phase=phase,levels=self.levels)
        size=min((width-44)/2.6,h-42-60*scale)
        left=(width-size*2.6-12)/2
        y=(h+16+60*scale-size)/2
        for card,rect in ((self.clock,QRectF(left,y,size,size)),(self.card,QRectF(left+size+12,y,1.6*size,size))):
            paint_face(p,card,rect,project.colors,size/240,project,phase=phase,levels=self.levels)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.tokens["surfaceContainerHigh"]))
        p.drawRoundedRect(QRectF(0,h+10,width,78),20,20)
        font=QFont(self.font())
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        p.setFont(font)
        step=(width-22)/4
        for i,(name,values,role) in enumerate((
                ("Bass",self.levels.bins[:7],"primary"),("Mids",self.levels.bins[7:16],"secondary"),
                ("Treble",self.levels.bins[16:],"tertiary"),("Beat",[self.levels.hit],"primary"))):
            x=11+i*step
            p.setPen(QColor(self.tokens["onSurface"]))
            p.drawText(QRectF(x,h+52,step,25),Qt.AlignCenter,name)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.tokens[role]))
            center=x+step/2
            if name=="Beat":
                r=4+12*self.levels.hit
                p.drawEllipse(QRectF(center-r,h+35-r,2*r,2*r))
            else:
                pitch=min(10,(step-12)/len(values))
                for j,v in enumerate(values):
                    height=5+27*v
                    p.drawRoundedRect(QRectF(center+(j-len(values)/2)*pitch,h+35-height/2,
                                             pitch-2,height),4,4)
        p.end()


class PulseStudio(QDialog):
    def __init__(self,project,parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pulse Studio")
        self.resize(930,560)
        self.draft=copy.deepcopy(project)
        self.temp=None
        self.process=QProcess(self)
        env=QProcessEnvironment()
        for key,value in clean_process_environment().items():
            env.insert(key,value)
        self.process.setProcessEnvironment(env)
        self.process.readyReadStandardOutput.connect(self.receive)
        self.process.finished.connect(self.stopped)
        self.process.errorOccurred.connect(self.failed)
        self.timer=QTimer(self)
        self.timer.setInterval(25)
        outer=QVBoxLayout(self)
        outer.setContentsMargins(24,18,24,18)
        outer.setSpacing(14)
        title=QLabel("Pulse Studio")
        title.setStyleSheet("font-size: 28px; font-weight: 650;")
        outer.addWidget(title)
        body=QHBoxLayout()
        body.setSpacing(24)
        outer.addLayout(body,1)
        left=QVBoxLayout()
        body.addLayout(left,3)
        self.stage=Stage(self.draft)
        left.addWidget(self.stage,1)
        self.timer.timeout.connect(self.stage.tick)
        listen=QHBoxLayout()
        self.listen=QPushButton("Listen live")
        self.listen.setCheckable(True)
        self.listen.setIcon(icon("visualizer",self.stage.tokens["onSecondaryContainer"]))
        self.listen.toggled.connect(self.monitor)
        listen.addWidget(self.listen)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.status.setObjectName("muted")
        listen.addWidget(self.status,1)
        left.addLayout(listen)
        right=QVBoxLayout()
        right.setSpacing(10)
        body.addLayout(right,2)
        presets=QHBoxLayout()
        self.presets={}
        for name in PRESETS:
            button=QPushButton(name)
            button.setObjectName("pulse-preset")
            button.setCheckable(True)
            self.presets[name]=button
            button.clicked.connect(lambda _,key=name:self.preset(key))
            presets.addWidget(button)
        right.addLayout(presets)
        switches=QHBoxLayout()
        right.addLayout(switches)
        self.controls={}
        for key,label in (("pulseBar","Bar"),("pulseDesktop","Desktop widgets")):
            switch=QCheckBox(label)
            switch.setChecked(getattr(project,key))
            if key == "pulseBar" and project.shellMode == "Caelestia":
                switch.setEnabled(False)
                switch.setToolTip("Caelestia owns the bar. Its editors are locked.")
            switch.toggled.connect(lambda value,k=key:self.change(k,value))
            self.controls[key]=switch
            switches.addWidget(switch)
        form=QFormLayout()
        form.setVerticalSpacing(10)
        right.addLayout(form)
        for key,label,items in (("pulseStyle","Effect",PULSE_STYLES),("materialAmbientPattern","Idle rhythm",MOTION_PATTERNS),
                                ("pulseInput","Audio input",PULSE_INPUTS)):
            combo=QComboBox()
            combo.addItems(items)
            combo.setCurrentText(motion_pattern(getattr(project,key)))
            combo.currentTextChanged.connect(lambda value,k=key:self.change(k,value))
            self.controls[key]=combo
            form.addRow(label,combo)
        for key,label,lo,hi,suffix in (("pulseGain","Sensitivity",25,300,"%"),("pulseIntensity","Intensity",1,100,"%"),
                                       ("pulseRelease","Release",60,500," ms")):
            row=QHBoxLayout()
            slider=QSlider(Qt.Horizontal)
            slider.setRange(lo,hi)
            slider.setValue(getattr(project,key))
            slider.setAccessibleName(label)
            self.controls[key]=slider
            value=QLabel(f"{slider.value()}{suffix}")
            value.setMinimumWidth(56)
            value.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
            slider.valueChanged.connect(lambda v,k=key:self.change(k,v))
            slider.valueChanged.connect(lambda v,out=value,s=suffix:out.setText(f"{v}{s}"))
            row.addWidget(slider,1)
            row.addWidget(value)
            form.addRow(label,row)
        self.hint=QLabel()
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        right.addWidget(self.hint)
        right.addStretch()
        self.update_hint()
        for key,control in self.controls.items():
            control.setObjectName(key)
        actions=QHBoxLayout()
        actions.addStretch()
        cancel=QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        save=QPushButton("Use settings")
        save.setObjectName("primary")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        actions.addWidget(save)
        outer.addLayout(actions)
        self.monitor(False)

    def update_hint(self):
        d=self.draft
        current=(d.pulseStyle,d.pulseGain,d.pulseIntensity,d.pulseRelease,d.materialAmbientPattern)
        for name,button in self.presets.items():
            button.setChecked(PRESETS[name]==current and d.pulseBar and d.pulseDesktop)
        if d.motion=="Off" or not d.materialMotion:
            message="Motion is off. Enable motion in General to see the effects."
        elif d.pulseBar and not (d.barMotion and d.barAmbientMotion):
            message="Bar motion is paused in Bar settings."
        elif d.pulseDesktop and not d.materialAmbientMotion:
            message="Desktop ambient motion is paused in General."
        elif not (d.pulseBar or d.pulseDesktop):
            message="Pick a preset or turn on a surface to make it react to music."
        else:
            message="Set Music band in each widget’s properties to follow bass, mids, treble or just the beat."
        self.hint.setText(message)

    def change(self,key,value):
        if key == "pulseBar" and self.draft.shellMode == "Caelestia":
            return
        setattr(self.draft,key,value)
        self.update_hint()
        self.stage.update()

    def preset(self,name):
        style,gain,depth,release,rhythm=PRESETS[name]
        self.controls["pulseStyle"].setCurrentText(style)
        self.controls["materialAmbientPattern"].setCurrentText(rhythm)
        for key,v in (("pulseGain",gain),("pulseIntensity",depth),("pulseRelease",release)):
            self.controls[key].setValue(v)
        for key in ("pulseBar","pulseDesktop"):
            if key == "pulseBar" and self.draft.shellMode == "Caelestia":
                continue
            self.controls[key].setChecked(True)
        self.update_hint()

    def commit(self,project):
        for key in self.controls:
            if key == "pulseBar" and project.shellMode == "Caelestia":
                continue
            setattr(project,key,getattr(self.draft,key))

    def showEvent(self,event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self,event):
        self.timer.stop()
        self.listen.setChecked(False)
        super().hideEvent(event)

    def monitor(self,on):
        self.controls["pulseInput"].setEnabled(not on)
        self.listen.setText("Stop listening" if on else "Listen live")
        self.stage.levels=Levels()
        if not on:
            if self.process.state()!=QProcess.NotRunning:
                self.process.terminate()
                if not self.process.waitForFinished(450):
                    self.process.kill()
                    self.process.waitForFinished(500)
            if self.temp:
                self.temp.cleanup()
                self.temp=None
            self.status.setText("Sample layout · Listen to your audio output locally with CAVA.")
            return
        self.status.setText("Connecting to CAVA…")
        self.temp=tempfile.TemporaryDirectory(prefix="qsgen-pulse-")
        config=Path(self.temp.name)/"cava.conf"
        config.write_text(cava_config(self.draft.pulseInput))
        self.process.start("cava",["-p",str(config)])

    def failed(self,error):
        if error==QProcess.FailedToStart:
            self.listen.setChecked(False)
            self.status.setText("Install CAVA to use live music response.")

    def stopped(self,*_):
        if self.listen.isChecked():
            self.listen.setChecked(False)
            self.status.setText("CAVA stopped. Check your audio input or try a different backend.")

    def receive(self):
        while self.process.canReadLine():
            parts=bytes(self.process.readLine()).strip().removesuffix(b";").split(b";")
            if len(parts)!=24 or not all(v.isdigit() for v in parts):
                continue
            values=[min(1,int(v)/100) for v in parts]
            self.stage.last_frame=time.monotonic()
            self.stage.levels.advance(values,self.stage.last_frame,self.draft)
            self.status.setText("Live output · Sample layout" if any(self.stage.levels.bins) else "Listening · Play music to see the levels.")
