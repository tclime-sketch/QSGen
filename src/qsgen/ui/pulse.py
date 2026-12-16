"""Editor counterpart of the Pulse envelopes and clipped surface paint."""
import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen


class Levels:
    def __init__(self):
        self.bins=[0.]*24
        self.low=self.mid=self.high=self.hit=self.mean_rise=self.previous_bass=0.
        self.step=self.last_hit=0.

    def advance(self,values,now,project):
        dt=max(.001,min(.25,now-self.step if self.step else .025))
        self.step=now
        attack=math.exp(-dt/.028)
        release=math.exp(-dt*1000/project.pulseRelease)
        for i,v in enumerate(values):
            target=min(1,max(0,v-.015)*project.pulseGain/100)
            prev=self.bins[i]
            value=target+(prev-target)*(attack if target>prev else release)
            self.bins[i]=0 if value<.005 else value
        def power(bins):
            return min(1,1.55*math.sqrt(sum(v*v for v in bins)/len(bins)))
        self.low,self.mid,self.high=map(power,(self.bins[:7],self.bins[7:16],self.bins[16:]))
        bass=math.sqrt(sum(v*v for v in values[:7])/7)
        rise=max(0,bass-self.previous_bass)
        self.previous_bass=bass
        gain=project.pulseGain/100
        self.hit*=release**(1/.65)
        if rise>self.mean_rise*1.35+.095/gain and bass*gain>.105 and now-self.last_hit>.145:
            self.hit=min(1,.42+rise*gain*2.7)
            self.last_hit=now
        if self.hit<.005:
            self.hit=0
        self.mean_rise+=(rise-self.mean_rise)*(1-math.exp(-dt/.34))

    def level(self,project,widget,voice):
        band=widget.props["pulseBand"]
        mix=min(1,max(self.low,self.mid,self.high)*.78+(self.low+self.mid+self.high)*.12+self.hit*.18)
        value={"Bass":self.low,"Mids":self.mid,"Treble":self.high,"Full mix":mix,
               "Beat":self.hit,"Off":0}[voice if band=="Auto" else band]
        if band=="Auto":
            value=min(1,value*.79+mix*.28+(self.hit*.24 if voice=="Bass" else 0))
        return value*project.pulseIntensity/100*(.55 if project.motion=="Calm" else 1)

    def wash(self,p,box,path,style,level,ink,offset=0):
        if not level or min(box.width(),box.height())<4:
            return
        p.save()
        p.setClipPath(path,Qt.IntersectClip)
        p.translate(box.topLeft())
        w,h=box.width(),box.height()
        n=max(6,min(36,int(w/7)))
        pitch=w/n
        def sample(i):
            return self.bins[(i*23//n+offset)%24]
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ink))
        opacity=p.opacity()
        if style=="Equalizer":
            p.setPen(QPen(QColor(ink),max(1,pitch*.68),Qt.SolidLine,Qt.RoundCap))
            p.setOpacity(opacity*(.12+.19*level))
            for i in range(n):
                x=(i+.5)*pitch
                p.drawLine(QPointF(x,h+pitch),QPointF(x,h*(1-level*(.13+.61*sample(i)))+pitch*.34))
        elif style=="Halo":
            center=QPointF(w*(.28+level*.44),h*1.05)
            radius=math.hypot(w*.5,h)*(.27+.66*level)
            for i in (3,2,1):
                p.setOpacity(opacity*level*(.06+i*.022))
                p.drawEllipse(center,radius*i/3,radius*i/3)
        else:
            for layer in (0,1):
                y=[h*(1-level*(.13+.16*layer+.52*sample(n-i if layer else i))) for i in range(n+1)]
                wave=QPainterPath(QPointF(0,h))
                wave.lineTo(0,y[0])
                for i in range(1,n+1):
                    wave.quadTo(i*pitch,y[i],min(w,(i+.5)*pitch),(y[i]+y[min(n,i+1)])/2)
                wave.lineTo(w,h)
                wave.closeSubpath()
                p.setOpacity(opacity*(.06+.12*level))
                p.fillPath(wave,QColor(ink))
                p.setOpacity(opacity*(.12+.2*level))
                p.strokePath(wave,QPen(QColor(ink),max(1,min(2,h*.025))))
        p.restore()
