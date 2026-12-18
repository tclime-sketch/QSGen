"""Documented hosting adapters around the unmodified, pinned upstream source.

No tray, notification, launcher, drawing, or animation implementation lives here.
Those are copied from Caelestia. The approved boundaries are settings hosting,
project storage, locked taskbar editing, and preview isolation.
"""
import json
from importlib.resources import files

from .caelestia import SOURCE, configuration_files, provenance

ADAPTER_HEADER = "// QSGen integration adapter; original source is in CaelestiaUpstream/.\n"


def substitute(text, old, new):
    if old not in text:
        raise ValueError("Caelestia integration is out of sync: "+old[:100])
    return text.replace(old, new)


def config_path_adapter(text):
    """Build only a separate adapted copy of the native settings path helper."""
    return substitute(
        text,
        'return QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + u"/caelestia"_s;',
        '''// QSGen: explicit project config path; the upstream default is retained.
    const auto project = qEnvironmentVariable("QSGEN_CAELESTIA_CONFIG_DIR");
    return project.isEmpty()
        ? QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + u"/caelestia"_s
        : project;''',
    )


def adapt_native(name, text):
    if name == "Config/common.cpp":
        return config_path_adapter(text)
    if name == "Images/imagecacher.cpp":
        return substitute(text, '        QString cache = qEnvironmentVariable("XDG_CACHE_HOME");',
                          '''        const auto project = qEnvironmentVariable("QSGEN_CAELESTIA_CACHE_DIR");
        if (!project.isEmpty()) return project + u"/imagecache"_s;
        QString cache = qEnvironmentVariable("XDG_CACHE_HOME");''')
    if name == "Services/lyrics.cpp":
        for kind in ("state", "cache"):
            text = substitute(
                text, f'        QString {kind} = qEnvironmentVariable("XDG_{kind.upper()}_HOME");',
                f'''        const auto project = qEnvironmentVariable("QSGEN_CAELESTIA_{kind.upper()}_DIR");
        if (!project.isEmpty()) return project + u"/lyrics"_s;
        QString {kind} = qEnvironmentVariable("XDG_{kind.upper()}_HOME");''')
        return text
    raise ValueError("Unrecognized native adapter: "+name)


NATIVE_ADAPTERS = ("Config/common.cpp", "Images/imagecacher.cpp", "Services/lyrics.cpp")


def adapt_qml(name, text):
    original = text
    if name == "utils/Paths.qml":
        for key in ("data", "state", "cache", "config"):
            marker = f"readonly property string {key}: "
            text = substitute(text, marker, marker+f'Quickshell.env("QSGEN_CAELESTIA_{key.upper()}_DIR") || ')
    elif name == "modules/nexus/WindowFactory.qml":
        # Every original Nexus entry point continues to call this same factory.
        # Its host is the existing QSGen Settings UI instead of another app.
        text = substitute(text, "        nexusComp.createObject(parent ?? dummy, props);",
                          '        Quickshell.execDetached(["sh", Quickshell.shellPath("qsgen-open-settings.sh")]);')
    elif name == "modules/nexus/pages/PanelsPage.qml":
        text = substitute(text, '            icon: "dock_to_bottom"',
                          '            enabled: false\n            opacity: 0.45\n            icon: "dock_to_bottom"')
    elif name == "modules/nexus/NexusState.qml":
        text = substitute(text, "    function openSubPage(idx: int): void {",
                          '''    function openSubPage(idx: int): void {
        // QSGen: guard taskbar routes, including direct programmatic navigation.
        if (currentPageIdx === 6 && [2,6,7,8,9,10].includes(idx)) return;''')
    elif name == "modules/nexus/common/StackPage.qml":
        text = substitute(text, "    function openSubPage(idx: int, immediate: bool): void {",
                          '''    function openSubPage(idx: int, immediate: bool): void {
        if (nState.currentPageIdx === 6 && [2,6,7,8,9,10].includes(idx)) return;''')
    elif name == "services/Colours.qml":
        text = substitute(text, "    function reloadHyprRules(): void {",
                          '''    function reloadHyprRules(): void {
        // Settings is a project draft, never an implicit live compositor edit.
        if (Quickshell.env("QSGEN_CAELESTIA_SETTINGS") === "1") return;''')
    elif name == "services/Hypr.qml":
        text = substitute(text, "    function reloadDynamicConfs(): void {",
                          '''    function reloadDynamicConfs(): void {
        // Settings must not add global compositor shortcuts while editing a draft.
        if (Quickshell.env("QSGEN_CAELESTIA_SETTINGS") === "1") return;''')
    return ADAPTER_HEADER+text if text != original else text


def upstream_files():
    """Retain corresponding source and an independent upstream checksum manifest."""
    return {
        "CaelestiaUpstream/"+name: SOURCE.joinpath(name).read_bytes()
        for name in provenance()["files"]
    } | {"caelestia-source.json": json.dumps(provenance(), indent=2)+"\n"}


def export_modules():
    result = upstream_files()
    result["CaelestiaFonts.qml"] = files("qsgen").joinpath("templates/CaelestiaFonts.qml.j2").read_text()
    adapted = []
    for name in provenance()["files"]:
        if name.split("/")[0] not in ("assets", "components", "modules", "services", "utils"):
            continue
        data = SOURCE.joinpath(name).read_bytes()
        if name.endswith(".qml"):
            original = data.decode("utf-8")
            data = adapt_qml(name, original)
            if data != original:
                adapted.append(name)
        result[name] = data
    result["CAELESTIA-INTEGRATION.txt"] = (
        "Caelestia v2.5.0 is GPLv3, not MIT. See CaelestiaUpstream/LICENSE.\n"
        "The original source is unchanged in CaelestiaUpstream/.\n"
        "Only these generated QML copies have approved hosting/storage/bar-lock adapters:\n"
        + "\n".join(adapted)+"\n"
        "Private native storage path adapters: "+", ".join(NATIVE_ADAPTERS)+".\n"
        "The shell root hosts the original Caelestia services/modules alongside QSGen desktop widgets.\n"
        "Nexus pages and controls use the existing QSGen Settings host. No upstream shell is launched separately.\n"
    )
    return result


def compose_shell(qsgen, preview):
    """One ShellRoot: upstream shell initialization plus QSGen's desktop modules."""
    upstream = SOURCE.joinpath("shell.qml").read_text()
    imports, upstream_body = upstream.split("ShellRoot {", 1)
    if "ShellRoot {" not in qsgen:
        raise ValueError("QSGen entry point is missing")
    qsgen_imports, qsgen_body = qsgen.split("ShellRoot {", 1)
    qsgen_body = substitute(qsgen_body, "    Bar {}\n", "")
    if not upstream_body.rstrip().endswith("}"):
        raise ValueError("Invalid upstream shell root")
    # Keep upstream's ShellState.shellRoot binding and initialization intact.
    # Preview executes only in an isolated compositor/D-Bus environment.
    return imports+"\n"+qsgen_imports+"\nShellRoot {\n    CaelestiaFonts {}\n"+upstream_body.rstrip()[:-1]+qsgen_body


def export(project, qsgen_shell, preview):
    result = export_modules()
    result.update(configuration_files(project))
    result["shell.qml"] = compose_shell(qsgen_shell, preview)
    result["qsgen-open-settings.sh"] = '''#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
exec "${QSGEN_EXECUTABLE:-qsgen}" --settings "$HERE/qsgen-project.json"
'''
    if preview:
        result["qsgen-open-settings.sh"] = '''#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
printf '%s\\n' '{"nexus":true}' > "$HERE/open-settings.tmp"
mv -- "$HERE/open-settings.tmp" "$HERE/open-settings.json"
'''
    result["qsgen-start.sh"] = '''#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
exec "${QSGEN_EXECUTABLE:-qsgen}" --run-caelestia "$HERE"
'''
    return result
