"""Reading order, timing and transport for the Cut Paper lyric artboards."""
from .expressive_pack import FAMILIES, TIDELINES
from .face_nodes import N, P, S, T, action, box, content, label, meter, tile
from .nocturne import NAMES, artboard

LYRIC_MODES=tuple(FAMILIES)
LYRIC_NAMES=("Cutaway verse","Album & verse","Bare type","Karaoke","Subtitle",
             "Facing lines","Pinwheel verse","Airplay","Afterglow","Conversation",
             "Step player","Transcript","Pennant verse","Ink poster","Card stack",
             "Big print","Compass rose","Postscript","Timecode","Quotation",
             "Refrain","Aster duet","Prism player","Bento","Counterpoint",
             "Patchwork verse","Ginkgo poem","Sash player","Kite lyric","Switchback verse","Broadside lyric",
             *(name+" "+kind for (name,_),kind in zip(TIDELINES.values(),(
                 "chorus","verse","timeline","duet","karaoke","player","poster","echo","single","transcript",
                 "poem","refrain","player","verse","karaoke","lyric","duet","headline","timeline","chorus"),strict=True)),
             "Nocturne "+NAMES["lyrics"])


def lyric_composition(i):
    def read(edges,reading="current",size=44,align="center"):
        return content("lyrics",box(*edges),LYRIC_MODES[i],reading=reading,size=size,align=align,
                       weight=750 if size>=42 else 550)
    def art(edges,disc=True):
        return content("lyricArt",box(*edges),disc=disc)
    def credit(edges,artist=False):
        return label("$artist" if artist else "$track",box(*edges),16,weight=570)
    def play(edges):
        return action("play",box(*edges))
    def follow(edges):
        return action("follow",box(*edges),"↓","tonal")
    def skip(edges):
        return action("next",box(*edges),treatment="tonal")
    def progress(edges):
        return meter("wave","lyricProgress",box(*edges),breathing=True)

    if i==0:
        return [tile("cove",(2,3,98,97),P),art((9,7,23,31),False),credit((25,10,56,28)),
                action("previous",box(57,9,67,29),treatment="tonal"),play((68,6,83,32)),
                action("next",box(84,9,94,29),treatment="tonal"),
                read((7,37,93,82),size=60),progress((12,84,88,92))]
    if i==1:
        return [tile((42,9,9,42),(2,5,38,95),S),art((5,11,35,65)),
                play((10,69,31,89)),tile((9,42,42,9),(39,5,98,95),N),
                credit((45,12,91,24)),read((44,26,92,86),"verse",24,"left")]
    if i==2:
        return [credit((6,7,56,19)),read((6,20,94,78),size=65,align="left"),
                play((77,78,94,96)),progress((6,82,72,93))]
    if i==3:
        return [tile("flower",(35,1,65,41),T),play((43,10,57,32)),
                read((4,40,96,79),"words",32),credit((16,81,84,95),True)]
    if i==4:
        return [tile(68,(2,32,98,78),P),play((6,40,23,70)),
                read((25,37,91,72),size=36),credit((22,15,78,29))]
    if i==5:
        return [tile("canopy",(2,8,48,93),S),tile("canopy",(50,8,98,93),P),
                read((10,33,40,75),"previous",24),read((57,29,91,77),size=36),play((43,6,56,29))]
    if i==6:
        return [tile("clover",(1,6,34,65),"tertiary"),art((8,17,27,54)),
                play((7,68,28,90)),read((36,8,94,91),"verse",28,"left")]
    if i==7:
        return [art((5,7,23,40)),credit((27,12,73,28)),play((78,10,94,34)),
                read((6,42,94,87),size=49),progress((7,87,93,96))]
    if i==8:
        return [tile("oval",(4,3,61,97),P),read((13,21,52,80),"poster",55),
                tile(42,(63,14,96,85),T),art((68,19,91,55)),play((71,58,88,78))]
    if i==9:
        return [tile("folio",(3,3,97,66),T),credit((9,7,50,20)),
                read((8,24,90,58),size=38,align="left"),
                tile((8,36,36,36),(5,68,71,97),S),read((12,71,65,94),"next",23),play((74,69,95,96))]
    if i==10:
        return [tile("step",(2,3,98,97),P),read((10,10,91,51),size=47),
                credit((10,64,59,82)),play((74,65,95,94)),progress((10,84,58,92))]
    if i==11:
        return [tile((48,48,10,10),(4,19,96,96),N),read((11,28,89,89),"transcript",22,"left"),
                credit((6,3,58,17)),follow((63,2,78,19)),play((79,2,95,19))]
    if i==12:
        return [tile("banner",(2,6,73,94),P),read((8,18,57,80),"headline",52,"left"),
                tile("lozenge",(70,8,98,70),T),art((75,15,93,63)),play((75,73,94,94))]
    if i==13:
        return [tile((64,12,64,12),(6,3,91,96),"primary"),read((17,12,78,81),"poster",74),
                credit((15,81,60,91),True),play((81,36,98,66))|{"treatment":"tonal"}]
    if i==14:
        return [read((3,4,76,96),"stack",38),tile(34,(78,6,97,94),T),
                art((80,12,95,40)),play((80,43,95,68)),skip((80,71,95,90))]
    if i==15:
        return [read((4,5,68,95),"headline",78,"left"),tile("sail",(69,9,97,62),S),
                play((74,24,92,48)),credit((69,65,97,91))]
    if i==16:
        return [tile("lozenge",(2,2,98,98),S),read((21,21,79,68),size=48),
                play((40,69,60,88))]
    if i==17:
        return [read((11,29,89,63),size=29),credit((12,65,66,79),True),play((70,64,86,82))]
    if i==18:
        return [tile((36,9,9,36),(2,4,27,96),P),play((6,14,23,43)),follow((6,54,23,82)),
                read((31,6,96,94),"timeline",26,"left")]
    if i==19:
        return [tile("bloom",(2,2,26,47),T),label("“",box(8,12,20,44),69),
                read((27,9,94,66),size=49,align="left"),credit((31,69,75,85),True),play((77,70,95,94))]
    if i==20:
        return [tile(28,(9,3,91,26),S),read((15,6,85,23),"previous",18),
                tile(48,(3,28,97,71),P),read((10,32,90,67),size=43),
                read((9,76,69,92),"next",20),play((71,74,89,96))]
    if i==21:
        return [tile("sun",(23,3,77,97),P),read((35,28,65,72),size=34),
                play((4,38,23,64)),skip((77,38,96,64))]
    if i==22:
        return [tile("sail",(2,4,55,96),S),art((10,19,47,82),False),
                tile(30,(56,6,98,72),P),read((61,13,93,64),size=38),
                play((58,74,74,96)),credit((75,73,98,95))]
    if i==23:
        return [tile(20,(2,4,32,66),T),art((5,9,29,61),False),
                tile(38,(34,4,98,66),P),read((40,10,92,60),size=47),
                play((3,69,31,96)),tile(18,(34,69,98,96),N),read((39,72,93,93),"next",20)]
    if i==24:
        return [tile("pillow",(2,9,52,91),T),read((10,21,44,79),size=38),
                tile((10,50,50,10),(54,25,98,90),N),read((59,32,92,81),"next",28),
                play((56,3,74,23)),credit((75,3,96,23),True)]
    if i==25:
        return [tile(22,(3,4,64,76),P),read((9,10,58,70),"words",28),play((68,5,97,35)),
                art((67,38,98,96),False),credit((6,79,62,94))]
    if i==26:
        return [tile("keel",(4,5,96,88),S),read((12,14,88,61),"verse",21),
                play((39,75,61,98))]
    if i==27:
        return [tile("slant",(7,13,93,79),T),read((24,23,77,68),size=44),
                play((3,69,24,95)),credit((28,81,82,95))]
    if i==28:
        return [tile("diamond",(1,5,41,95),P),play((11,36,31,64)),
                read((40,9,96,65),size=49,align="left"),read((41,68,96,91),"next",22,"left")]
    if i==29:
        return [tile("wing",(2,4,98,96),S),credit((55,10,91,28)),
                read((8,35,92,85),"words",36),play((4,4,27,27))]
    if i==30:
        return [read((5,4,96,77),"headline",82,"left"),action("previous",box(5,78,20,97),treatment="tonal"),
                credit((21,79,75,96)),play((76,77,96,98))]
    if i==31:
        return [tile("breakwater",(2,1,98,86),S),play((4,2,24,24)),credit((36,7,92,25)),
                read((10,30,90,78),size=53),progress((12,86,88,98))]
    if i==32:
        return [tile("arch",(9,9,91,98),P),art((37,1,63,38)),
                read((17,40,83,90),"verse",24),play((77,4,96,29))]
    if i==33:
        return [tile("slant",(1,4,79,96),T),read((18,13,64,87),"timeline",26,"left"),
                art((75,3,98,40)),follow((79,43,95,64)),play((78,67,96,93))]
    if i==34:
        return [tile("dovetail",(1,3,81,69),P),read((20,13,64,58),size=48),
                read((24,71,91,94),"next",21),play((81,17,98,52))]
    if i==35:
        return [tile("flower",(2,2,39,70),"tertiary"),art((10,14,31,57)),
                play((11,72,31,96)),read((41,10,95,70),"words",32),credit((41,73,95,91),True)]
    if i==36:
        return [tile("quay",(1,2,99,98),S),art((7,13,39,64),False),play((9,77,34,98)),
                read((42,9,93,65),size=44,align="left"),progress((54,72,91,87))]
    if i==37:
        return [tile("apron",(2,3,98,97),P),read((9,8,91,58),"poster",63),
                play((2,68,22,95)),credit((30,70,70,90)),skip((78,68,98,95))]
    if i==38:
        return [tile("oval",(4,3,96,80),T),read((19,21,81,60),size=49),
                play((5,71,24,97)),read((26,78,92,95),"next",19)]
    if i==39:
        return [tile("sun",(1,4,56,96),"primary"),art((13,20,44,80)),
                read((55,5,96,65),size=39),play((56,68,74,93)),credit((75,69,97,90))]
    if i==40:
        return [tile((9,54,54,9),(2,3,76,97),N),read((8,10,69,90),"transcript",23,"left"),
                tile("oval",(76,6,99,51),S),play((79,14,96,43)),follow((80,57,95,82))]
    if i==41:
        return [tile("envelope",(2,4,98,98),P),credit((28,10,72,26),True),
                read((10,29,90,70),"verse",19),play((40,72,60,93))]
    if i==42:
        return [tile("shoal",(2,3,98,97),S),play((5,7,26,29)),
                read((45,3,95,20),"previous",18),read((8,32,93,69),size=39),read((60,72,93,90),"next",17)]
    if i==43:
        return [tile("bloom",(57,1,99,77),T),art((66,14,90,65)),
                read((5,4,55,70),size=48,align="left"),progress((6,78,55,94)),play((62,76,89,98))]
    if i==44:
        return [tile("lantern",(12,1,88,99),T),read((26,23,74,76),"verse",21),
                credit((31,6,69,22)),play((40,77,60,97))]
    if i==45:
        return [tile("arch",(3,4,97,73),P),read((14,17,86,65),"words",34),
                play((5,74,27,98)),progress((31,77,90,92))]
    if i==46:
        return [tile((50,8,8,8),(2,4,66,92),S),read((11,13,60,80),"stack",34),
                art((68,4,97,57),False),play((69,62,85,92)),skip((86,63,99,91))]
    if i==47:
        return [tile("clover",(1,1,43,78),T),play((13,25,31,54)),read((45,6,96,67),size=42),
                read((20,70,94,92),"next",21)]
    if i==48:
        return [tile("terrace",(1,2,99,98),S),credit((7,7,41,21)),play((79,5,97,31)),
                read((8,43,92,90),"headline",61,"left")]
    if i==49:
        return [tile("scallop",(3,3,27,47),P),art((8,13,22,37)),read((30,5,95,95),"timeline",26,"left"),
                play((5,49,25,73)),follow((6,75,24,96))]
    if i==50:
        return [tile("skyline",(1,1,99,99),P),credit((26,7,62,23)),play((72,3,94,26)),
                read((8,38,92,70),size=40),progress((12,75,88,90))]
    if i>=0 and LYRIC_MODES[i]=="nocturne":
        return artboard("lyrics")
    raise IndexError(i)
