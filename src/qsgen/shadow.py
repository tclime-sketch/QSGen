"""DarkShadow's Shell 7.23: desktop registry and natural, unscaled sizes.

The upstream widget ids are the keys in rice-desktop/shell.qml allWidgets.
Use a distinct project namespace so a native widget never resolves to an
Expressive face, even when both families have a Clock or Lyrics.
"""
from importlib.resources import files

SOURCE = files("qsgen").joinpath("DarkShadowShell")


def option(label, choices, default=None):
    return dict(type="enum",label=label,choices=choices,default=default or choices[0])


def number(label,default,low,high):
    return dict(type="integer",label=label,default=default,min=low,max=high)


def native(label,component,width,height,icon,**props):
    return dict(label=label,component=component,width=width,height=height,
                minWidth=round(width*.3),minHeight=round(height*.3),icon=icon,
                props=props | {"opacity":number("Opacity (%)",100,0,100),
                               "background":number("Card strength (%)",100,0,100)})


WEATHER={"place":dict(type="string",label="Weather location",default="",
                      tooltip="A place name goes to wttr.in. Empty uses your DarkShadowShell setting.")}
SHADOW={
    "dssClock":native("Clock","ClockWidget",470,220,"clock",
                      variant=option("Clock style",["expressive","stacked","shape","analog"]),
                      clockFont=option("Clock font",["default","bebas","orbitron","outfit","grotesk","unbounded","shoulders"])),
    "dssDate":native("Date","DateWidget",190,190,"calendar",
                     variant=option("Shape",["flower","cookie","clover","sun","square","circle"])),
    "dssDatepill":native("Date & time","DatePillWidget",224,52,"clock"),
    "dssCalendar":native("Calendar","CalendarWidget",340,340,"calendar"),
    "dssUsercard":native("User","UserCard",340,120,"usercard"),
    "dssFocus":native("Focus","FocusWidget",260,300,"focus",minutes=number("Focus minutes",25,5,120)),
    "dssNotes":native("Note","NotesWidget",300,260,"notes"),
    "dssTodo":native("To-do","TodoWidget",330,390,"todos"),
    "dssMedia":native("Music","MediaWidget",400,120,"media"),
    "dssMusic":native("Music card","MusicCardWidget",420,132,"media"),
    "dssNowring":native("Now playing","NowRingWidget",210,210,"media"),
    "dssPlayer":native("Player","PlayerWidget",320,380,"media"),
    "dssPlaypill":native("Play button","PlayPillWidget",430,150,"play"),
    "dssLyrics":native("Lyrics","LyricsWidget",320,320,"lyrics"),
    "dssWeather":native("Weather","WeatherWidget",300,120,"weather",**WEATHER),
    "dssSky":native("Sky","SkyWidget",220,220,"weather",**WEATHER),
    "dssForecast":native("Forecast","ForecastWidget",360,240,"weather",**WEATHER),
    "dssWpills":native("Weather pills","WeatherPillsWidget",260,290,"weather",**WEATHER),
    "dssBattery":native("Battery","BatteryWidget",280,110,"battery"),
    "dssStorage":native("Storage","StorageWidget",330,76,"storage"),
    "dssResources":native("CPU & RAM","ResourcesWidget",160,380,"resources"),
    "dssTrio":native("CPU · GPU · RAM","TrioWidget",330,104,"resources"),
    "dssProgress":native("Progress","ProgressWidget",300,214,"resources"),
    "dssGauge":native("Gauge","GaugeWidget",220,220,"resources",
                      variant=option("Gauge shape",["water","pentagon","cookie","flower","clover","hexagon","sun","circle"],"pentagon"),
                      metric=option("Metric",["cpu","ram","gpu","temp","battery"])),
    "dssVisualizer":native("Visualizer","VizWidget",640,180,"visualizer",
                           variant=option("Style",["bars","mirror","wave","dots","liquid","orb"]),
                           colors=option("Colors",["accent","gradient","rainbow","mono"]),
                           edge=option("Edge",["bottom","top","left","right"]),
                           bars=option("Bars",["16","32","48","64"],"64"),
                           gain=option("Gain",["1","1.4","2","2.8"],"1.4"),
                           ends=option("Bar ends",["square","rounded","pill"]),
                           gap=option("Spacing",["thin","normal","wide"],"normal")),
}
SHADOW_MEDIA={key for key,spec in SHADOW.items() if spec["icon"] in ("media","play","lyrics")}
SHADOW["dssVisualizer"].update(minWidth=60,minHeight=60)
SHADOW["dssClock"].update(minWidth=75,minHeight=66)
for key in ("dssClock","dssVisualizer"):
    del SHADOW[key]["props"]["background"]


def natural_size(card):
    if card.id=="dssClock":
        return {"expressive":(470,220),"stacked":(250,360),"shape":(290,290),"analog":(290,290)}[card.props["variant"]]
    return SHADOW[card.id]["width"],SHADOW[card.id]["height"]


def thumbnail(key,variant=""):
    return SOURCE.joinpath("previews",key+("-"+variant if variant else "")+".png")
