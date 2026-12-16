"""Material palettes from CAM16 hue/chroma and CIE L* tone (sRGB, D65).

Solve the inverse appearance model at a fixed luminance, reducing chroma
only when the requested color is outside the display gamut. No runtime
color library or per-frame palette calculations in the generated shell.
"""
import math
from bisect import bisect_right
from functools import lru_cache

SCHEMES = ("Expressive", "Vibrant", "Tonal spot", "Monochrome")

# CAT16 × sRGB-to-XYZ with average surround, 50 L* background and 200 lux.
# The viewing-condition adaptation and FL/100 are folded into each row.
_TO_CONES = (
    (.00120083357, .00238969449, .00027957429),
    (.00058910867, .00297855026, .00032706661),
    (.00010146692, .00053642144, .00329794018),
)
_TO_RGB = (
    (1373.21987, -1100.42512, -7.27868),
    (-271.81597, 559.65805, -32.46047),
    (1.96229, -57.17381, 308.72332),
)


def hue(linear_rgb):
    def adapt(x):
        response = x**.42
        return 400*response/(27.13+response)
    r,g,b = (adapt(100*sum(c*v for c,v in zip(row,linear_rgb))) for row in _TO_CONES)
    return math.degrees(math.atan2((r+g-2*b)/9, (11*r-12*g+b)/11)) % 360


def _linear(h, chroma, y):
    angle = math.radians(h)
    cos, sin = math.cos(angle), math.sin(angle)
    eccentricity = (math.cos(angle+2)+3.8)/4
    scale = 50000/13 * eccentricity * 1.01691918
    # Newton iteration on CAM16 lightness J, initially estimated from Y.
    j = math.sqrt(y)*11
    for _ in range(8):
        t = chroma / math.sqrt(j/100)
        t = (t / (1.64-.29**.18418652)**.73)**(1/.9)
        p = 29.98099719*(j/100)**(1/(.69*1.90916957))/1.01691918
        length = 23*(p+.305)*t / (23*scale+t*(11*cos+108*sin))
        a,b = length*cos, length*sin
        cones = ((460*p+451*a+288*b)/1403, (460*p-891*a-261*b)/1403,
                 (460*p-220*a-6300*b)/1403)
        if max(map(abs,cones))>=400:
            return None
        linear = [math.copysign((27.13*abs(v)/(400-abs(v)))**(1/.42),v) for v in cones]
        rgb = [sum(k*v for k,v in zip(row,linear)) for row in _TO_RGB]
        actual = .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]
        if abs(actual-y)<.0001:
            return rgb if min(rgb)>=-.0001 and max(rgb)<=100.0001 else None
        if actual<=0:
            return None
        j *= (1+y/actual)/2
    return None


@lru_cache(maxsize=4096)
def color(h, chroma, tone):
    y = 100*((tone+16)/116)**3 if tone>8 else tone/9.03296296
    rgb = [y]*3
    if chroma and 0<tone<100:
        low, high = 0, chroma
        # A near-gamut green can change one 8-bit channel for a chroma
        # difference of just .02. Resolve that boundary before quantization.
        for i in range(17):
            trial = high if i==0 else (low+high)/2
            result = _linear(h,trial,y)
            if result is None:
                high = trial
            else:
                low,rgb = trial,result
                if i==0:
                    break

    def encode(v):
        v = max(0,min(1,v/100))
        return round(255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055))
    return "#"+"".join(f"{encode(v):02x}" for v in rgb)


def palettes(h, scheme):
    """Primary, secondary, tertiary, neutral and neutral-variant axes."""
    if scheme=="Monochrome":
        return [(h,0)]*5
    if scheme=="Tonal spot":
        return [(h,36),(h,16),(h+60,24),(h,6),(h,8)]
    if scheme=="Vibrant":
        i = bisect_right((41,61,101,131,181,251,301),h)
        return [(h,200),(h+(18,15,10,12,15,18,15,12)[i],24),
                (h+(35,30,20,25,30,35,30,25)[i],32),(h,10),(h,12)]
    i = bisect_right((21,51,121,151,191,271,321),h)
    return [(h+240,40),(h+(45,95,45,20,45,90,45,45)[i],24),
            (h+(120,120,20,45,20,15,20,120)[i],32),(h+15,8),(h+15,12)]
