"""Portrait folios. The editing viewport and its tools never move with the ink."""
from .face_nodes import N, P, S, T, action, box, content, label, meter, symbol, tile

# Main cut, viewport, index tab, heading, command area and content treatments.
# The viewport stays large enough for a real list, including its input row.
FOLIOS=(
    (("cove",P,2,2,98,98),(8,36,92,89),("sun","tertiary",68,1,98,31),(10,7,61,23),(10,23,58,33),"quiet","large","list"),
    (((9,9,44,44),N,3,33,97,98),(9,39,91,92),("arch",P,3,2,40,32),(43,5,96,17),(44,19,95,30),"month","margin","kanban"),
    (("hourglass",S,5,2,95,98),(21,24,79,78),None,(23,8,77,21),(26,81,74,92),"agenda","poem","compact"),
    (((50,9,50,9),T,3,31,97,97),(11,40,89,82),("flower","primary",29,1,71,39),(4,7,29,25),(29,84,71,94),"week","poster","tiles"),
    ((62,N,3,20,97,80),(10,28,90,72),(50,P,3,5,34,19),(36,5,96,18),(22,83,78,95),"week","strip","steps"),
    (("canopy",P,3,3,97,88),(13,31,87,79),None,(24,12,76,27),(22,89,78,99),"monthBands","manuscript","timeline"),
    (((12,42,12,42),N,28,3,98,97),(33,22,93,89),("clover","tertiary",1,3,27,29),(33,7,93,19),(4,36,24,84),"agenda","numbered","focus"),
    (None,(7,26,93,80),("sail",P,3,3,29,24),(33,5,94,21),(8,84,60,96),"quiet","quiet","editorial"),
    (("oval",S,3,10,97,90),(17,22,83,78),None,(23,1,77,11),(26,88,74,99),"radial","center","pills"),
    (("folio",T,2,2,98,98),(9,26,91,79),None,(9,5,53,18),(47,83,91,94),"matrix","dotgrid","matrix"),
    (("step",P,2,2,98,98),(9,16,91,56),("gem","tertiary",69,62,98,98),(10,5,84,15),(10,67,61,80),"week","letter","steps"),
    (((54,54,10,10),N,4,22,96,98),(10,30,90,81),(50,"primary",4,2,28,20),(31,3,95,18),(9,85,62,95),"year","outline","numbered"),
    (("banner",S,2,3,86,97),(9,23,66,79),("diamond",T,75,32,99,68),(11,8,68,21),(23,81,73,93),"weekColumn","narrow","ledger"),
    (((10,54,10,54),T,17,7,98,94),(23,29,91,86),("oval","primary",1,1,33,29),(36,10,93,24),(4,42,19,82),"month","book","stack"),
    ((28,N,3,22,97,82),(8,27,92,76),(22,P,3,2,24,20),(27,3,95,19),(48,84,96,97),"monthBands","cards","columns"),
    (((10,10,58,10),P,2,2,98,86),(8,30,91,75),None,(8,6,92,26),(5,87,66,99),"quarter","poster","poster"),
    (("lozenge",T,2,3,98,97),(22,25,78,74),None,(25,10,75,23),(26,77,74,90),"weekOrbit","poem","agenda"),
    (None,(12,39,88,85),("scallop","primary",34,1,66,26),(13,27,87,38),(28,87,72,98),"month","quiet","quiet"),
    (((8,48,48,8),S,26,2,98,98),(32,10,91,79),((34,8,8,34),"primary",2,2,24,49),(30,81,89,94),(3,52,23,96),"monthStrip","margin","agenda"),
    (("leaf",P,3,3,91,80),(20,21,76,66),("bloom","tertiary",66,67,99,99),(17,9,64,20),(8,82,60,95),"agenda","center","compact"),
    ((34,S,4,18,96,83),(10,25,90,75),None,(6,3,94,16),(15,85,85,98),"quiet","letter","bubbles"),
    ((46,N,3,9,97,91),(11,28,89,80),("sun",T,68,1,99,27),(10,12,63,25),(26,82,74,96),"radial","book","cards"),
    (("sail",S,1,3,99,97),(11,31,89,67),("gem","primary",69,1,99,29),(11,11,63,27),(35,73,86,86),"week","strip","focus"),
    (((56,9,56,9),P,2,24,83,98),(9,33,76,88),("sail","tertiary",70,1,99,29),(7,4,65,21),(84,38,99,85),"year","dotgrid","ledger"),
    (((9,40,40,9),N,38,4,98,96),(43,9,92,90),("pillow",T,2,4,36,53),(3,55,36,72),(3,74,36,91),"weekColumn","narrow","numbered"),
    (((8,8,34,34),S,2,28,98,98),(8,34,92,92),((9,34,9,9),"primary",70,2,98,26),(5,3,68,14),(6,15,64,26),"monthBands","manuscript","tiles"),
    (("keel",T,2,3,98,90),(11,22,89,67),("leaf","primary",34,71,66,98),(10,8,90,20),(6,87,35,98),"month","center","pills"),
    (("slant",S,3,10,97,90),(21,26,79,77),None,(13,12,73,24),(38,82,93,94),"week","outline","steps"),
    (((50,8,50,8),P,5,14,95,88),(13,30,87,76),("diamond","tertiary",2,1,36,32),(39,16,90,27),(20,89,80,99),"quarter","poem","focus"),
    (("wing",N,2,2,98,98),(9,33,91,89),("pillow",T,2,2,39,24),(53,6,93,18),(51,19,94,30),"agenda","numbered","timeline"),
    (None,(7,29,93,79),None,(6,3,94,26),(46,84,94,97),"quiet","large","numbered"),
    (("breakwater",S,2,2,98,98),(9,30,91,79),("diamond","primary",2,1,28,23),(34,6,92,24),(12,82,66,94),"monthBands","letter","tiles"),
    (("arch",P,6,11,94,97),(15,39,85,82),("sun","tertiary",34,1,66,26),(22,26,78,38),(24,84,76,96),"agenda","center","pills"),
    (("slant",T,2,6,81,98),(18,25,71,82),("clover","primary",72,1,99,29),(19,10,69,24),(82,34,98,86),"weekColumn","narrow","numbered"),
    (("dovetail",N,1,2,99,84),(24,21,76,75),("gem",P,73,71,99,99),(20,6,68,20),(9,86,67,98),"week","poem","focus"),
    (((42,42,10,42),P,4,35,96,98),(11,43,89,90),("flower","tertiary",2,1,40,35),(42,3,94,18),(43,20,95,32),"matrix","dotgrid","kanban"),
    (("quay",S,2,3,98,98),(8,24,92,71),("pillow","primary",3,76,47,98),(9,7,89,22),(52,82,94,94),"monthStrip","numbered","ledger"),
    (("apron",N,2,2,98,98),(9,21,91,62),("sun",T,1,67,24,96),(10,6,90,20),(29,71,71,87),"week","strip","steps"),
    (("oval",T,2,1,98,83),(16,24,84,65),("leaf","primary",2,69,34,97),(22,10,78,23),(37,84,93,97),"radial","poem","bubbles"),
    (((10,48,48,10),S,2,3,74,97),(8,24,67,86),("sun","tertiary",70,3,100,34),(8,7,61,23),(77,39,97,96),"monthRail","book","agenda"),
    (((10,44,10,44),P,3,5,97,97),(10,37,90,89),("oval","primary",7,8,36,35),(38,8,89,20),(38,21,92,33),"quarter","manuscript","columns"),
    (("envelope",T,3,4,97,87),(12,35,88,81),("lozenge","primary",31,1,69,19),(19,20,81,34),(5,88,59,99),"quiet","letter","timeline"),
    (("shoal",S,1,2,99,98),(9,27,91,74),("sail","primary",3,2,31,20),(48,3,94,18),(55,80,95,94),"agenda","outline","poster"),
    (((56,10,10,56),N,8,20,98,98),(19,30,92,83),("bloom","tertiary",2,1,35,32),(37,2,94,18),(37,85,90,96),"monthBands","cards","tiles"),
    (("lantern",T,2,5,98,98),(22,31,78,82),("pillow",P,29,1,71,15),(24,16,76,30),(26,83,74,95),"weekOrbit","center","compact"),
    (("arch",S,2,1,98,75),(12,19,88,68),("leaf","primary",63,76,98,99),(27,6,73,18),(4,80,59,95),"year","poster","stack"),
    (((54,8,8,8),P,2,2,98,75),(10,23,92,68),((8,8,36,8),"tertiary",69,76,98,98),(17,6,94,22),(3,78,65,96),"month","margin","matrix"),
    (((50,9,50,9),T,22,2,98,98),(29,21,89,90),("flower","primary",1,1,25,28),(32,6,90,20),(3,31,20,77),"weekColumn","book","numbered"),
    (("terrace",S,2,1,98,98),(9,42,91,91),("gem","primary",76,1,99,34),(6,4,43,18),(10,23,68,36),"quiet","large","editorial"),
    (None,(7,27,93,83),("scallop",T,1,1,29,26),(33,4,95,24),(30,85,93,98),"monthStrip","manuscript","pills"),
    (("skyline",P,2,2,98,98),(10,38,90,91),("arch","tertiary",67,1,98,26),(25,4,63,16),(24,17,64,30),"month","dotgrid","kanban"),
)


def navigation(edges):
    x,y,r,b=edges
    vertical=(b-y)>(r-x)
    def zone(start,end):
        if vertical:
            return box(x,y+(b-y)*start,r,y+(b-y)*end)
        return box(x+(r-x)*start,y,x+(r-x)*end,b)
    return [action("previousMonth",zone(0,.235),"‹","tonal"),
            action("today",zone(.25,.75),"Today"),
            action("nextMonth",zone(.765,1),"›","tonal")]


def document(role,i):
    panel,viewport,tab,heading,tools,calendar,notes,tasks=FOLIOS[i]
    layers=[]
    if panel:
        shape,tone,*rect=panel
        layers.append(tile(shape,rect,tone))
    if i==20:
        layers.append(tile((40,40,7,7),heading,T))
    if tab:
        shape,tone,x,y,r,b=tab
        layers.append(tile(shape,(x,y,r,b),tone))
        dx,dy=(r-x)*.19,(b-y)*.19
        inner=box(x+dx,y+dy,r-dx,b-dy)
        if role=="calendar":
            layers.append(content("calendar",inner,"day",compact=b-y<23 or r-x<25))
        elif role=="todos":
            layers.append(label("$taskCount",inner,44,weight=810))
        elif r-x>=30 and b-y<=20:
            layers.append(label("$wordCount",inner,15))
        else:
            layers.append(symbol("notes",inner))
    x,y,r,b=heading
    align="center" if i not in (0,1,7,9,10,11,14,15,18,23,25,30) else "left"
    text={"calendar":"$month","notes":"Notes","todos":"$taskSummary"}[role]
    size=54 if i in (15,30) else 32 if b-y>=13 else 24
    layers.append(label(text,box(x,y,r,b),size,align,760,inkRole="primary" if not panel else "onSurface"))
    x,y,r,b=tools
    if role=="calendar":
        layers.extend([content("calendar",box(*viewport),calendar),*navigation(tools)])
    elif role=="notes":
        layers.append(content("notes",box(*viewport),notes))
        vertical=b-y>r-x
        if vertical:
            save=box(x,y,r,y+12)
            status=box(x,y+14,r,b)
        else:
            split=r-min(24,(r-x)*.49)
            save=box(split,y,r,b)
            status=box(x,y,split-1,b)
        layers.extend([label("$noteStatus",status,14,vertical=vertical),action("save",save)])
    else:
        vertical=b-y>r-x
        kind="vertical" if vertical else "wave" if not panel else ("wave","cells","ticks","segments")[i%4]
        if vertical:
            area=box((x+r)/2-3,y,(x+r)/2+3,b)
        else:
            area=box(x,y+2,r,b-2)
        layers.extend([meter(kind,"taskProgress",area,breathing=kind=="wave"),
                       content("tasks",box(*viewport),tasks,entry="top" if i in (0,6,10,12,15,18,24,28,30,31,34,36,38,40,43,46,49) else "bottom")])
    return layers
