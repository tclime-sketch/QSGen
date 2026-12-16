"""Landscape artboards. Each layout sets the type area, accent and data rail."""
from .face_nodes import N, P, S, T, action, box, label, meter, symbol, tile

# shape, color, bounds, reading band (top/bottom), supporting line, emblem,
# meter. A bare reading band is still aligned to its own optical center.
PLATES=(
    ("cove",P,(2,3,98,97),(39,81),(10,12,60,30),("sun","tertiary",70,1,98,36),("wave",17,82,83,91)),
    ((52,12,12,52),N,(2,5,66,95),(20,67),(68,59,98,92),("pillow","primary",68,5,98,56),("cells",12,69,56,81)),
    ("hourglass",T,(17,3,83,97),(29,65),(32,67,68,80),("oval","primary",2,30,18,70),("vertical",87,22,93,78)),
    ("flower",P,(2,2,61,98),(34,63),(62,55,98,74),("leaf","tertiary",64,10,96,53),("arc",11,16,52,84)),
    (80,"primary",(3,19,97,81),(26,60),(30,60,70,73),(60,"tertiary",6,32,24,68),("vertical",81,33,86,67)),
    ("canopy",S,(8,3,92,81),(28,67),(20,82,80,98),("clover","primary",40,3,60,27),("segments",21,68,79,74)),
    ("leaf",T,(34,3,99,97),(25,62),(47,64,87,81),("clover","primary",1,14,35,71),("ticks",5,76,34,88)),
    (None,None,(3,14,97,84),(26,74),(30,78,94,94),("sail","tertiary",4,2,32,26),None),
    ("oval","inverseSurface",(30,3,97,97),(31,65),(44,65,83,78),("oval",T,2,12,35,67),("horseshoe",3,13,34,66)),
    ("folio",N,(2,3,98,96),(32,76),(8,7,52,22),("slant","primary",68,2,97,21),("cells",10,77,90,88)),
    ("step",S,(3,4,97,96),(15,55),(11,65,57,84),("diamond","tertiary",69,61,98,98),("line",12,56,56,61)),
    ((12,60,12,60),"primary",(3,4,97,96),(30,75),(27,11,73,28),("bloom",T,7,7,27,34),("wave",24,76,76,89)),
    ("banner",T,(2,12,76,88),(23,60),(12,61,62,77),("gem","primary",73,5,98,51),("horseshoe",73,53,98,96)),
    ((70,70,10,10),P,(13,3,87,74),(11,56),(4,76,61,96),("pillow","tertiary",64,64,97,98),("ticks",24,57,62,69)),
    (26,N,(26,4,98,72),(10,64),(27,74,97,96),(25,"primary",2,4,24,48),("arc",2,51,24,94)),
    ((10,10,70,10),"inverseSurface",(3,5,97,95),(10,69),(9,70,56,87),("lozenge","tertiary",67,67,92,89),None),
    ("lozenge",P,(3,4,97,96),(31,69),(29,70,71,84),("gem","primary",41,6,59,31),("vertical",14,35,18,65)),
    (None,None,(2,2,98,98),(35,73),(28,76,72,89),("scallop","primary",36,1,64,36),None),
    ((9,48,48,9),S,(27,3,98,97),(31,72),(32,12,93,30),("arch","tertiary",2,3,24,75),("segments",36,75,89,85)),
    ("bloom",T,(37,1,99,99),(36,64),(3,54,39,75),("leaf","primary",5,11,37,53),("wave",6,77,36,89)),
    (48,P,(6,22,94,77),(24,75),(16,78,84,98),("pillow","tertiary",19,2,81,21),None),
    ("sun","primary",(9,1,91,99),(31,62),(33,64,67,76),None,None),
    ("sail",S,(2,4,73,96),(28,67),(16,67,59,83),("lozenge","tertiary",73,27,99,73),("cells",10,17,50,24)),
    ((55,8,55,8),T,(2,24,79,96),(34,84),(7,3,67,22),("sail","primary",69,3,98,45),("vertical",84,50,92,92)),
    ("pillow",P,(3,5,54,95),(28,71),(57,67,96,86),("arch",S,56,5,97,63),("horseshoe",57,7,96,62)),
    ((32,8,8,8),"primary",(2,4,71,70),(11,63),(4,73,71,96),((8,32,8,8),T,73,4,98,70),("cells",74,78,96,90)),
    ("keel",S,(4,4,96,96),(16,60),(23,61,77,74),("leaf","tertiary",40,74,60,98),("line",21,10,79,14)),
    ("slant","primary",(8,12,92,88),(26,71),(36,74,82,86),("sun",T,1,2,25,40),None),
    ("gem",P,(23,1,100,99),(29,68),(2,60,32,82),("diamond","tertiary",1,5,35,60),("line",5,85,31,91)),
    ("wing",T,(2,3,98,97),(34,78),(53,10,89,27),("pillow","primary",3,2,39,26),("ticks",12,79,88,89)),
    (None,None,(2,2,98,98),(21,75),(6,3,58,20),None,("wave",6,78,94,95)),
    ("breakwater",S,(1,1,99,81),(29,73),(34,6,88,26),("diamond","primary",2,1,26,23),("wave",9,83,91,98)),
    ("arch",P,(18,3,82,87),(32,69),(21,70,79,85),("sun","tertiary",34,2,66,32),("line",26,91,74,96)),
    ("slant","inverseSurface",(2,14,80,89),(28,69),(16,69,67,84),("clover",T,71,3,99,45),("vertical",87,48,93,91)),
    ("dovetail",T,(1,4,81,96),(20,62),(21,63,61,78),("gem","primary",78,30,100,70),("ticks",22,80,60,88)),
    ("flower",S,(36,1,100,99),(36,62),(3,40,36,64),("bloom","tertiary",4,1,36,39),("wave",4,66,35,85)),
    ("quay",P,(2,3,98,97),(23,63),(55,74,89,91),("pillow","tertiary",3,76,45,97),("line",12,11,88,18)),
    ("apron",N,(2,3,98,97),(11,51),(31,66,69,88),("sun","primary",1,65,24,97),("cells",14,52,86,60)),
    ("oval",T,(12,2,88,98),(32,61),(27,62,73,78),("leaf","primary",1,6,30,37),("vertical",90,35,96,81)),
    ("sun","tertiary",(1,1,67,99),(35,65),(66,12,98,37),("arch",P,68,39,98,84),("segments",68,86,98,97)),
    ((12,60,60,12),N,(1,7,67,93),(13,65),(6,67,58,84),("oval",S,65,20,99,80),("arc",66,21,98,79)),
    ("envelope",P,(4,2,96,98),(33,73),(24,75,76,91),("lozenge","tertiary",31,6,69,30),("vertical",10,36,15,73)),
    ("shoal",S,(2,2,98,98),(31,69),(60,74,92,91),("sail","primary",5,2,31,25),("ticks",53,5,94,17)),
    ("bloom","primary",(17,0,83,100),(32,61),(34,63,66,75),("flower",T,77,2,99,34),("vertical",7,24,13,79)),
    ("lantern",T,(16,9,84,91),(26,60),(30,62,70,76),("pillow","primary",31,0,69,22),("wave",29,83,71,97)),
    ("arch","primary",(4,3,96,76),(22,60),(3,78,61,98),("leaf",S,63,77,97,99),("line",20,61,80,68)),
    ((44,10,10,10),P,(2,2,98,66),(8,60),(5,69,50,95),((8,8,36,8),"tertiary",52,69,74,96),("cells",76,72,98,92)),
    ("clover",T,(21,3,90,97),(33,63),(36,65,75,79),("flower","primary",1,31,24,70),("vertical",91,19,97,81)),
    ("terrace",S,(1,3,99,97),(43,81),(6,8,41,23),("gem","primary",76,2,99,35),("wave",9,82,91,92)),
    (None,None,(4,24,96,80),(31,74),(32,2,90,23),("sun","tertiary",3,1,30,30),("segments",12,80,88,94)),
    ("skyline",P,(2,1,98,99),(37,79),(25,6,61,24),("arch","primary",68,1,98,28),("cells",14,80,86,90)),
)

# Companion sheets support the second reading, never the main reading.
COMPANIONS={
    31:((9,9,38,38),T,(2,81,98,100)),32:("leaf",S,(2,58,98,99)),
    33:("leaf",P,(78,46,99,97)),34:("arch",N,(75,4,99,96)),
    35:((38,8,8,38),P,(1,37,37,90)),37:("diamond",T,(76,65,99,98)),
    38:("lozenge",S,(87,22,99,94)),39:((40,40,8,8),T,(65,4,99,39)),
    41:("pillow",T,(30,1,70,32)),42:("pillow",P,(47,1,98,21)),
    43:("oval",S,(2,11,18,91)),44:((9,9,40,40),S,(23,79,77,99)),
    45:((8,8,8,40),T,(2,77,62,99)),46:((8,8,8,36),S,(2,68,51,98)),
    47:("leaf",N,(88,5,100,96)),
    49:("pillow",S,(27,1,97,25)),50:("diamond",T,(2,1,22,31)),
}

DATA={
    "clock":("$time","$weekday","$date"),
    "battery":("$value","$powerState","$caption"),
    "storage":("$value","$freeSpace","$caption"),
    "resources":("$cpu","$ramLabel","$network"),
    "usercard":("$name","$greeting","$uptime"),
    "weather":("$temperature","$location","$weatherStatus"),
    "focus":("$timer","$caption","$shortState"),
}


def hero_area(index, role="clock"):
    if index == len(PLATES):
        from .nocturne import READOUTS
        return box(*READOUTS[role])
    return box(*PLATES[index][2])


def disk_map(edges):
    """Two lanes of allocation blocks; fill runs continuously across both."""
    x,y,r,b=edges
    half=(y+b)/2
    gap=(b-y)*.06
    return [meter("segments","fraction",box(x,y,r,half-gap),lane=0),
            meter("segments","fraction",box(x,half+gap,r,b),lane=1)]


def readout(role,index):
    shape,color,bounds,(top,bottom),caption,badge,rail=PLATES[index]
    value,detail,extra=DATA[role]
    instrument=role in ("resources","storage","battery","focus")
    layers=[]
    if index in COMPANIONS:
        form,tone,rect=COMPANIONS[index]
        layers.append(tile(form,rect,tone))
    if shape:
        layers.append(tile(shape,bounds,color,group="display"))
    if role=="storage" and index in (1,5,7,10,12,13,14,15,18,23,25,30,31,34,37,40,42,45,46,50):
        # Capacity-first layouts give free space the display and move usage
        # to a smaller companion label. The block map always means used space.
        value,detail="$freeSpace","$usedSpace"
    if role=="usercard" and index in (0,4,7,9,10,11,15,18,23,29,30):
        x,y,r,b=caption
        layers.append(tile((36,8,36,8),caption,"secondary"))
        caption=(x+3,y+1,r-3,b-1)
    if index in (1,5,13,14,20,25):
        x,y,r,b=caption
        layers.append(tile((9,9,38,38) if index in (14,25) else 42,(x,y,r,b),S if index!=5 else P))
        caption=(x+3,y+1,r-3,b-1)
    if badge:
        form,tone,x,y,r,b=badge
        layers.append(tile(form,(x,y,r,b),tone))
        dx,dy=(r-x)*.24,(b-y)*.24
        inside=box(x+dx,y+dy,r-dx,b-dy)
        if index==20:
            layers.append(label("CPU" if role=="resources" else extra if role!="usercard" else "$greeting",inside,16))
            if role=="usercard":
                detail="Local profile"
        elif role=="weather" and b-y>=35 and r-x>=23:
            w,h=r-x,b-y
            layers.extend([tile("sun",(x+w*.31,y+h*.08,x+w*.90,y+h*.70),"primaryFixed",iconPart=True),
                           tile("cloud",(x+w*.10,y+h*.37,x+w*.82,y+h*.88),"secondaryFixedDim",iconPart=True)])
        elif role=="storage" and r-x>=20 and b-y>=27:
            layers.append(label("$shortState",inside,24,weight=720))
        elif role=="battery" and b-y>=30 and r-x>=23:
            layers.append(label("$shortState",inside,25,weight=750))
        elif role=="resources":
            layers.append(label("CPU",inside,19,weight=760))
        elif role=="clock" and b-y>30:
            layers.append(label("$dayNumber",inside,39,weight=760))
        elif role=="usercard" and b-y>30:
            layers.append(label("$initial",inside,48,weight=760))
        else:
            layers.append(symbol(role,inside))
    x,_,r,_=bounds
    inset=(r-x)*(.29 if index==3 and instrument else .22 if shape in ("flower","sun","bloom","gem","oval","clover","dovetail","lantern") or index in (4,16) else .135 if isinstance(shape,str) else .09)
    display=box(x+inset,top,r-inset,bottom)
    if role=="clock" and index in (10,15,23,25,33,37,41,46,50):
        left,_,width,_=display
        mid=(left+width/2)*100
        layers.extend([label("$hour",box(x+inset,top,mid-2,bottom),112,"right",820),
                       label("$minute",box(mid+2,top,r-inset,bottom),112,"left",400)])
    elif role=="clock" and index in (2,8,14,17,28,34,38,44,49):
        layers.append(label("$timeWords",display,39,weight=710))
    else:
        layers.append(label(value,display,114 if bottom-top>45 else 88,
                            weight=810 if index in (0,4,9,11,15,21,30) else 630,group="display"))
    layers.append(label(detail,box(*caption),21 if caption[3]-caption[1]>=16 else 16,weight=590))
    if rail:
        kind,*edges=rail
        if role=="resources" and kind in ("cells","segments","ticks","wave") and edges[2]-edges[0]>=35:
            a,b,c,d=edges
            mid=(a+c)/2
            layers.extend([meter(kind,"cpu",box(a,b,mid-1,d),breathing=kind=="wave"),
                           meter(kind,"ram",box(mid+1,b,c,d),breathing=kind=="wave",memory=True)])
        elif role=="storage" and kind in ("cells","segments","ticks"):
            layers.extend(disk_map(edges))
        elif instrument:
            layers.append(meter(kind,"cpu" if role=="resources" else "fraction",box(*edges),
                                breathing=kind=="wave"))
        elif kind not in ("vertical","horseshoe","arc") and edges[3]-edges[1]>=9:
            if index==30:
                layers.append(tile("lozenge",edges,T))
            layers.append(label(extra,box(*edges),15))
    if role=="resources" and index in (21,30):
        layers.append(label("CPU",box(60,4,88,18) if index==30 else box(40,19,60,30),15))
    if role=="focus":
        # Reserve real hit targets below the instrument; never shrink text to
        # accommodate an overlay. Move the pair to the visual weight of the dial.
        if index in (2,11,15,16,20,21,26,32,34,38,41,43,44,47):
            left=index in (11,15,26,32,38,44)
            for n in layers:
                n["x"]=n["x"]*.765+(.235 if left else 0)
                n["w"]*=.765
            edge=.015 if left else .78
            layers.extend([action("toggle",(edge,.13,.205,.44),"Start")|{"corners":(1,1,.25,.25)},
                           action("reset",(edge,.585,.205,.285),"↻","tonal")|{"corners":(.25,.25,1,1)}])
        else:
            for n in layers:
                n["y"]*=.785
                n["h"]*=.785
            mid=max(.34,min(.66,(x+r)/200))
            layers.extend([action("toggle",(mid-.32,.80,.43,.185),"Start"),
                           action("reset",(mid+.12,.80,.20,.185),"↻","tonal")])
    return layers
