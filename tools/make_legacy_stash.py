"""Regenerate the Legacy stash layout and its DC6 art using the pinned toolkit."""
import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

import pd2_art

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "files/data/global/ui"
LAYOUT = UI / "layouts/bankexpansionlayout.json"
PANEL = UI / "panel"
CELL = 29
GRID_X, GRID_Y = 15, 63
TAB_Y = 29  # leaves room for Pyre's search overlay above BankTabs
PREFIX = "PanelManager:OpenPanel:core-ui/Stash"
TAB_SHEET = r"PANEL\buyselltabs"
# A negative Legacy DC6 frame index can overwrite the frame offset table.
INACTIVE_TAB_FRAME = 4


def rect(x, y, width=None, height=None):
    bounds = {"x": x, "y": y}
    if width is not None:
        bounds.update(width=width, height=height)
    return bounds


def widget(kind, name, children=None, **fields):
    out = f'{{"type": "{kind}", "name": "{name}", "fields": {json.dumps(fields, ensure_ascii=False)}'
    if children is not None:
        out += ', "children": [\n' + ',\n'.join('    ' + s.replace('\n', '\n    ') for s in children) + '\n]'
    return out + '}'


def image(name, filename, x, y, **fields):
    return widget("ImageWidget", name, rect=rect(x, y), filename=filename, visible=False, **fields)


def button(name, command, filename, x, y, normal, pressed, **fields):
    return widget(
        "ButtonWidget", name, rect=rect(x, y), filename=filename, normalFrame=normal,
        pressedFrame=pressed, hoveredFrame=normal, disabledFrame=normal,
        onClickMessage=command, **fields,
    )


def make_layout(tiers):
    art = r"PANEL\pd2r_stash_"
    widgets = [
        widget("ClickCatcherWidget", "click_catcher"),
        widget("GridImageWidget", "background", filename=r"PANEL\expandedstash"),
        widget("Widget", "pd2rLegacyStash"),
    ]
    for tab in ("Maps", "Bossing"):
        widgets.append(widget(
            "GridImageWidget", f"pd2r{tab}Background", filename=art + tab.lower(),
            rect=rect(GRID_X, GRID_Y), frames=4, rows=2, visible=False,
        ))
    widgets += [
        widget("TextBoxWidget", "gold_max", rect=rect(15, 415, 270, 16)),
        widget("TextBoxWidget", "gold_amount", rect=rect(40, 358)),
        widget("ButtonWidget", "gold_withdraw", rect=rect(15, 357)),
        widget("ButtonWidget", "close", rect=rect(272, 384)),
        widget("InventoryGridWidget", "grid", rect=rect(GRID_X, GRID_Y),
               cellCount={"x": 10, "y": 10}, cellSize="$ItemCellSize"),
        widget("TabBarWidget", "BankTabs", rect=rect(0, TAB_Y), tabCount=2, filename=TAB_SHEET,
               inactiveFrames=[INACTIVE_TAB_FRAME, 5], activeFrames=[0, 1], disabledFrames=[INACTIVE_TAB_FRAME, 5],
               textStrings=["@personal", "@shared"], tabSize={"x": 79, "y": 24},
               tabPadding={"x": 1, "y": 0},
               tabMessages=["BankPanelMessage:SelectTab:Personal", "BankPanelMessage:SelectTab:Shared"]),
        widget("Widget", "SharedStashTabContainer", [
            widget("Widget", "PreviousSeasonToggleDisplay", [
                widget("TextBoxWidget", "ShowPreviousLadderText", rect=rect(35, 0, 75, 16),
                       text="@stashRemoveOnly", style={"fontColor": "$FontColorGold",
                                                       "alignment": {"v": "center", "h": "left"}}),
                widget("ToggleButtonWidget", "ShowPreviousLadderSeasonToggle", rect=rect(0, 0),
                       filename=r"PANEL\buysellbtn", untoggledFrame=0, untoggledPressedFrame=1,
                       toggledFrame=16, toggledPressedFrame=17,
                       onClickMessage="BankPanelMessage:TogglePreviousSeasonTabs",
                       tooltipString="@SharedStashPreviousSeasonToggleTooltip"),
            ], rect=rect(207, 355)),
            widget("Widget", "StashNavigation", [
                widget("ButtonWidget", "StashLeftArrow", rect=rect(0, 0, 32, 32),
                       filename=r"PANEL\buysellbtn", normalFrame=12, pressedFrame=13,
                       onClickMessage="BankPanelMessage:SharedStashLeft"),
                widget("TextBoxWidget", "CurrentSharedStashText", rect=rect(42, 5, 105, 23),
                       text="@SharedStashPage", style={"fontColor": "$FontColorGold",
                                                      "alignment": {"v": "center", "h": "center"}}),
                widget("ButtonWidget", "StashRightArrow", rect=rect(153, 0, 32, 32),
                       filename=r"PANEL\buysellbtn", normalFrame=14, pressedFrame=15,
                       onClickMessage="BankPanelMessage:SharedStashRight"),
            ], rect=rect(15, 385, 185, 32)),
        ]),
        widget("Widget", "advancedstash_horadriccube", [
            widget("InventoryGridWidget", "horadriccube_grid", rect=rect(GRID_X + 3 * CELL, GRID_Y + 6 * CELL),
                   cellCount={"x": 4, "y": 4}, cellSize="$ItemCellSize", gemSocketFilename=r"PANEL\gemsocket"),
            button("convert", "BankPanelMessage:Convert", art + "transmute", 173, 386, 0, 1,
                   textString="@strUiMenu2", tooltipString="@strUiMenu2", pointSize=12, textColor="$FontColorGold"),
            image("horadriccube_cover", art + "cube_cover", GRID_X + 3 * CELL, GRID_Y + 6 * CELL),
        ], visible=False),
        button("pd2rSharedOff", PREFIX + "Shared", TAB_SHEET, 80, TAB_Y, 5, 5,
               visible=False, textString="@shared", textColor="$FontColorWhite"),
    ]
    for tab, x in (("Maps", 160), ("Bossing", 240)):
        label = "@StashTab" + tab
        name = f"pd2r{tab}Tabs"
        widgets += [
            widget("TabBarWidget", name, rect=rect(x - 4079, TAB_Y), tabCount=2, filename=TAB_SHEET,
                   inactiveFrames=[INACTIVE_TAB_FRAME, INACTIVE_TAB_FRAME],
                   activeFrames=[INACTIVE_TAB_FRAME, INACTIVE_TAB_FRAME],
                   disabledFrames=[INACTIVE_TAB_FRAME, INACTIVE_TAB_FRAME],
                   textStrings=["", label], tabSize={"x": 79, "y": 24}, tabPadding={"x": 4000, "y": 0},
                   onSwitchTabMessage="BankPanelMessage:SelectTab",
                   tabMessages=[PREFIX + "Hidden", PREFIX + "Tab" + tab],
                   notificationIconTemplate={"filename": art + "tab_glow"}),
            image(name + "On", TAB_SHEET, x, TAB_Y, frame=0),
            widget("TextBoxWidget", name + "OnText", rect=rect(x, TAB_Y, 79, 24), text=label,
                   visible=False, style={"fontColor": "$FontColorGold", "alignment": {"h": "center", "v": "center"}}),
        ]
    for tier, codes in enumerate(tiers, 1):
        x, y = GRID_X + 71 + (tier - 1) * 30, GRID_Y + 3
        for suffix, frame in (("", 0), ("On", 1)):
            widgets.append(button(f"pd2rTier{tier}{suffix}", PREFIX + f"Tier{tier}", art + "selector", x, y,
                                  frame, 1, textString=f"@StashMapTier{tier}", pointSize=12,
                                  textColor="$FontColorGold", visible=False))
        widgets.append(image(f"pd2rTierGlow{tier}", art + "glow", x, y))
        for base, code in enumerate(codes):
            x, y = GRID_X + base * CELL + 1, GRID_Y + CELL + 2
            widgets += [
                image(f"pd2rBaseBox{tier}_{base}", art + "selector", x, y, frame=0),
                button(f"pd2rBase{tier}_{base}", PREFIX + f"Base{tier}_{base}", art + "selector",
                       x, y, 0, 1, textString=str(base + 1), tooltipString=f"@{code}", pointSize=12,
                       textColor="$FontColorGold", visible=False),
                image(f"pd2rBaseSel{tier}_{base}", art + "selected", x, y),
                image(f"pd2rBaseGlow{tier}_{base}", art + "glow", x, y),
            ]
    children = ",\n".join("        " + node.replace("\n", "\n        ") for node in widgets)
    text = (
        '{\n    "basedOn": "BankOriginalLayout.json",\n'
        '    "type": "BankPanel", "name": "BankExpansionLayout",\n'
        '    "fields": {"backgroundFile": ["PANEL\\\\expandedstash", "PANEL\\\\additionalstash"]},\n'
        '    "children": [\n' + children + '\n    ]\n}\n'
    )
    LAYOUT.write_text(text, encoding="utf-8", newline="\n")


def make_art(dc6, palette, maps, bossing):
    def save(name, frames):
        dc6.write(PANEL / f"pd2r_stash_{name}.dc6",
                  [dc6.encode((*frame.size, frame.tobytes()), palette) for frame in frames])

    def border(width, height, outline, fill=None):
        frame = Image.new("RGBA", (width, height))
        ImageDraw.Draw(frame).rectangle((0, 0, width - 1, height - 1), outline=outline, fill=fill)
        return frame

    for name, cells in (("maps", maps), ("bossing", bossing)):
        side = CELL * 10
        frame = Image.new("RGBA", (side, side), (35, 31, 28, 255))
        draw = ImageDraw.Draw(frame)
        for x, y in cells + [(x, y) for y in range(6, 10) for x in range(3, 7)]:
            left, top = x * CELL, y * CELL
            draw.rectangle((left, top, left + CELL - 2, top + CELL - 2), fill=(19, 17, 16),
                           outline=(82, 69, 57))
        half = side // 2
        save(name, [frame.crop((x, y, x + half, y + half)) for y in (0, half) for x in (0, half)])
    save("selector", [border(27, 24, (104, 83, 54), (45, 37, 30)),
                      border(27, 24, (195, 175, 113), (73, 56, 39))])
    save("transmute", [border(98, 24, (104, 83, 54), (45, 37, 30)),
                       border(98, 24, (195, 175, 113), (73, 56, 39))])
    save("selected", [border(27, 24, (195, 175, 113))])
    save("glow", [border(27, 24, (253, 201, 99))])
    save("tab_glow", [border(79, 24, (253, 201, 99))])
    save("cube_cover", [border(CELL * 4, CELL * 4, (82, 69, 57), (35, 31, 28))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("palette", type=Path, help="D2R global/palette/act1/pal.dat")
    args = parser.parse_args()
    home = (ROOT / "plugin/common/stash_home.h").read_text(encoding="utf-8")
    tiers = [re.findall(r'"(m\d+)"', line) for line in re.findall(r'const char\* Tier\d+\[\] = \{([^}]+)', home)]
    bossing = [(int(x), int(y)) for x, y in re.findall(r'\{(\d+), (\d+)\}', home.split("Cell BossingCell[] = ")[1].split(";")[0])]
    materials = re.findall(r'"\w+"', home.split("MapMaterials[] = ")[1].split(";")[0])
    maps = [(x, y) for y in (2, 3) for x in range(10)]
    maps += [(i % 2 + (8 if i >= 12 else 0), 4 + i % 12 // 2) for i in range(len(materials))]
    dc6, _, _ = pd2_art.modkit()
    make_art(dc6, dc6.palette(args.palette.read_bytes()), maps, bossing)
    make_layout(tiers)


if __name__ == "__main__":
    main()
