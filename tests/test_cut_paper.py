"""Invariants for the working content, independent of style names and color."""
from itertools import combinations

import pytest

from qsgen.bar_design import MATERIAL_BAR_PRESETS, PRESET_ALIASES
from qsgen.faces import WIDGET_FACES
from qsgen.material import apply_material_bar
from qsgen.material_shapes import CUTS, outline
from qsgen.model import Project
from qsgen.spectra import SPECTRA


@pytest.mark.parametrize("role",WIDGET_FACES)
def test_reading_fields_and_actions_do_not_collide(role):
    for key,face in WIDGET_FACES[role].items():
        # A dial surrounds other content. The rest of the foreground must
        # have disjoint layout rectangles at any exported aspect ratio.
        foreground=[n for n in face["layers"] if n["type"] not in ("form","squircle")
                    and n.get("kind") not in ("arc","horseshoe")]
        for a,b in combinations(foreground,2):
            assert any(a[p]+a[s]<=b[p]+1e-6 or b[p]+b[s]<=a[p]+1e-6
                       for p,s in (("x","w"),("y","h"))),(key,a,b)
        if role=="notes":
            assert sum(n.get("kind")=="notes" for n in foreground)==1
            assert sum(n.get("action")=="save" for n in foreground)==1
        elif role=="media":
            assert {n["action"] for n in foreground if "action" in n}=={"previous","play","next"}


def test_morph_targets_keep_the_same_closed_path_topology():
    for name in CUTS:
        rest,open_path=outline(name),outline(name,True)
        assert rest!=open_path
        assert [p[0] for p in rest]==[p[0] for p in open_path]
        for path in (rest,open_path):
            assert path[0][1:]==path[-1][-2:]
            assert all(0<=v<=1 for segment in path for v in segment[1:])


def test_every_spectrum_uses_every_bin_and_stays_inside_the_artboard():
    assert set(SPECTRA)=={f["wave"] for f in WIDGET_FACES["visualizer"].values()}
    for name,pattern in SPECTRA.items():
        reactive=set()
        for _,*path in pattern["paths"]:
            for i,x,y,dx,dy in path:
                if dx or dy:
                    reactive.add(i)
                assert max(abs(x),abs(y),abs(x+dx),abs(y+dy))<=1,name
        assert reactive==set(range(24)),name


def test_previous_bar_preset_names_resolve_without_duplicate_gallery_entries():
    assert PRESET_ALIASES.keys().isdisjoint(MATERIAL_BAR_PRESETS)
    for old,new in PRESET_ALIASES.items():
        legacy,current=Project(),Project()
        apply_material_bar(legacy,old)
        apply_material_bar(current,new)
        assert legacy==current
