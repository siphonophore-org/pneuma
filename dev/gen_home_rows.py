"""Writes skin.pneuma/xml/Includes_HomeRows.xml from the helper's home_rows.py.

Home's rows sit in one group, each placed below the rows shown before it in the viewer's order
(Settings → Home → Change row order). Each row slides the group up by its own height once focus is
on a row below it, so the focused row always sits in the same place with the next one peeking below. The hero gives its space to the rows once focus is past the first row shown.
On the last row shown, the row above it stays, so Home never scrolls past its end.

Run it after changing home_rows.py:  python3 dev/gen_home_rows.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "script.pneuma.helper", "resources", "lib"))
import home_rows  # noqa: E402

ROWS = home_rows.ROWS
OUT = os.path.join(HERE, "..", "skin.pneuma", "xml", "Includes_HomeRows.xml")
INCLUDE = {"landscape": "PneumaLandscapeRow", "poster": "PneumaPosterRow", "square": "PneumaSquareRow"}
HERO_SPACE = 420
LAST_ROW_LIFT = 70


def shown(key):
    return "[!Skin.HasSetting(pneuma.hide_{0}) + Integer.IsGreater(Window(Home).Property(Pneuma.Count.{0}),0)]".format(key)


def focus(control):
    return "Control.HasFocus({})".format(control)


def any_of(parts):
    return "[" + " | ".join(parts) + "]" if parts else "false"


def all_of(parts):
    return "[" + " + ".join(parts) + "]" if parts else "true"


# The service publishes the first, last and second-to-last rows shown (Pneuma.Home.First, .Last,
# .BeforeLast), so these compare the focused row with one property instead of testing every row.
FOCUSED = "System.CurrentControlId"


def is_row(name):
    return "String.IsEqual({},Window(Home).Property(Pneuma.Home.{}))".format(FOCUSED, name)


def before(j, k):
    """Row j sits above row k in the viewer's order. The service publishes one property a pair."""
    return "!String.IsEmpty(Window(Home).Property(Pneuma.Home.Before.{}.{}))".format(ROWS[j][0], ROWS[k][0])


def kept_above(k):
    """Row k stays because it is the row shown just above the focused last row."""
    return "[{} + String.IsEqual(Window(Home).Property(Pneuma.Home.BeforeLast),{})]".format(is_row("Last"), ROWS[k][1])


def passed(k):
    below = ["[{} + {}]".format(focus(ROWS[j][1]), before(k, j)) for j in range(len(ROWS)) if j != k]
    return all_of([shown(ROWS[k][0]), any_of(below), "!$EXP[PneumaHomeKept{}]".format(k)])


def neighbor(way, control):
    """Up or Down from a row: the service names the row shown next to it, which changes with the order."""
    return "SetFocus($INFO[Window(Home).Property(Pneuma.Home.{}.{})])".format(way, control)


def main():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           "<!-- Written by dev/gen_home_rows.py from the helper's home_rows.py. Don't edit by hand. -->",
           "<includes>"]
    for k, (key, control, _, _, _) in enumerate(ROWS):
        out.append('\t<expression name="PneumaHomeKept{}">{}</expression>'.format(k, kept_above(k)))
        out.append('\t<expression name="PneumaHomePassed{}">{}</expression>'.format(k, passed(k)))
    out.append("\t<!-- Focus is on a Home row below the first one shown. -->")
    out.append('\t<expression name="PneumaHomePastFirst">[ControlGroup(2001).HasFocus() + !{}]</expression>'.format(is_row("First")))
    out.append('\t<expression name="PneumaHomeOnLast">{}</expression>'.format(is_row("Last")))
    out.append('\t<include name="PneumaHomeRows">')
    out.append('\t\t<control type="group" id="2001">')
    out.append("\t\t\t<top>560</top>\n\t\t\t<width>1920</width>\n\t\t\t<height>8000</height>")
    slide = '\t\t\t<animation effect="slide" end="0,-{}" time="300" tween="cubic" easing="out" condition="{}">Conditional</animation>'
    out.append(slide.format(HERO_SPACE, "$EXP[PneumaHomePastFirst]"))
    for k, (_, _, card, _, _) in enumerate(ROWS):
        out.append(slide.format(home_rows.HEIGHTS[card], "$EXP[PneumaHomePassed{}]".format(k)))
    out.append(slide.format(LAST_ROW_LIFT, "$EXP[PneumaHomePastFirst] + $EXP[PneumaHomeOnLast]"))
    place = '\t\t\t\t<animation effect="slide" end="0,{}" time="0" condition="{} + {}">Conditional</animation>'
    for k, (key, control, card, label, _) in enumerate(ROWS):
        # Each row sits below every row shown that comes before it in the viewer's order.
        out.append('\t\t\t<control type="group">')
        for j, (above, _, above_card, _, _) in enumerate(ROWS):
            if j != k:
                out.append(place.format(home_rows.HEIGHTS[above_card], shown(above), before(j, k)))
        out.append('\t\t\t\t<include content="{}">'.format(INCLUDE[card]))
        for name, value in (("id", control), ("onup", neighbor("Up", control)), ("ondown", neighbor("Down", control)),
                            ("onback", "SetFocus(9001)"),
                            ("header", "$ADDON[script.pneuma.helper {}]".format(label)),
                            ("content", "plugin://script.pneuma.helper/?row=home&amp;key={}".format(key)),
                            # Each row reloads only when the service sees its titles change.
                            ("refresh", "&amp;r=$INFO[Window(Home).Property(Pneuma.Refresh.{})]".format(key)),
                            ("visible", shown(key)),
                            ("passed", "$EXP[PneumaHomePassed{}]".format(k)),
                            ("header_hidden", "$EXP[PneumaHomeKept{}]".format(k))):
            out.append('\t\t\t\t\t<param name="{}" value="{}" />'.format(name, value))
        out.append("\t\t\t\t</include>")
        out.append("\t\t\t</control>")
    out.append("\t\t</control>\n\t</include>\n</includes>\n")
    with open(OUT, "w") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()
