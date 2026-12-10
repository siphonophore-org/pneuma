"""Writes skin.pneuma/xml/Includes_HomeRows.xml from the helper's home_rows.py.

Home's rows sit in one grouplist that never scrolls itself. Each row slides the list up by its own
height once focus is on a row below it, so the focused row always sits in the same place with the
next one peeking below. The hero gives its space to the rows once focus is past the first row shown.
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


def last_shown(j):
    """Row j is the last row shown."""
    return all_of(["!" + shown(ROWS[i][0]) for i in range(j + 1, len(ROWS))])


def kept_above(k):
    """Row k stays because it is the row shown just above the focused last row."""
    cases = []
    for j in range(k + 1, len(ROWS)):
        between = ["!" + shown(ROWS[i][0]) for i in range(k + 1, j)]
        cases.append(all_of([focus(ROWS[j][1]), last_shown(j)] + between))
    return any_of(cases)


def passed(k):
    below = [focus(ROWS[j][1]) for j in range(k + 1, len(ROWS))]
    return all_of([shown(ROWS[k][0]), any_of(below), "!$EXP[PneumaHomeKept{}]".format(k)])


def main():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           "<!-- Written by dev/gen_home_rows.py from the helper's home_rows.py. Don't edit by hand. -->",
           "<includes>"]
    for k, (key, control, _, _, _) in enumerate(ROWS):
        out.append('\t<expression name="PneumaHomeKept{}">{}</expression>'.format(k, kept_above(k)))
        out.append('\t<expression name="PneumaHomePassed{}">{}</expression>'.format(k, passed(k)))
    past = []
    for j in range(1, len(ROWS)):
        past.append(all_of([focus(ROWS[j][1]), any_of([shown(ROWS[i][0]) for i in range(j)])]))
    out.append("\t<!-- Focus is on a Home row below the first one shown. -->")
    out.append('\t<expression name="PneumaHomePastFirst">{}</expression>'.format(any_of(past)))
    out.append('\t<expression name="PneumaHomeOnLast">{}</expression>'.format(
        any_of([all_of([focus(c), last_shown(j)]) for j, (_, c, _, _, _) in enumerate(ROWS)])))
    out.append("\t<!-- Home's first row shown. Down from the tab bar lands here, so Home always opens at its top. -->")
    out.append('\t<variable name="PneumaHomeFirstRow">')
    for key, control, _, _, _ in ROWS:
        out.append('\t\t<value condition="{}">{}</value>'.format(shown(key), control))
    out.append("\t\t<value>{}</value>".format(ROWS[-1][1]))
    out.append("\t</variable>")

    out.append('\t<include name="PneumaHomeRows">')
    out.append('\t\t<control type="grouplist" id="2001">')
    out.append('\t\t\t<animation effect="fade" start="0" end="100" time="250">Visible</animation>')
    out.append("\t\t\t<top>560</top>\n\t\t\t<width>1920</width>\n\t\t\t<height>8000</height>\n\t\t\t<itemgap>0</itemgap>\n\t\t\t<onup>100</onup>")
    slide = '\t\t\t<animation effect="slide" end="0,-{}" time="300" tween="cubic" easing="out" condition="{}">Conditional</animation>'
    out.append(slide.format(HERO_SPACE, "$EXP[PneumaHomePastFirst]"))
    for k, (_, _, card, _, _) in enumerate(ROWS[:-1]):
        out.append(slide.format(home_rows.HEIGHTS[card], "$EXP[PneumaHomePassed{}]".format(k)))
    out.append(slide.format(LAST_ROW_LIFT, "$EXP[PneumaHomePastFirst] + $EXP[PneumaHomeOnLast]"))
    for k, (key, control, card, label, _) in enumerate(ROWS):
        up = ROWS[k - 1][1] if k else 100
        down = ROWS[k + 1][1] if k + 1 < len(ROWS) else "noop"
        out.append('\t\t\t<include content="{}">'.format(INCLUDE[card]))
        for name, value in (("id", control), ("onup", up), ("ondown", down), ("onback", "SetFocus(9001)"),
                            ("header", "$ADDON[script.pneuma.helper {}]".format(label)),
                            ("content", "plugin://script.pneuma.helper/?row=home&amp;key={}".format(key)),
                            ("visible", shown(key)),
                            ("passed", "$EXP[PneumaHomePassed{}]".format(k)),
                            ("header_hidden", "$EXP[PneumaHomeKept{}]".format(k))):
            out.append('\t\t\t\t<param name="{}" value="{}" />'.format(name, value))
        out.append("\t\t\t</include>")
    out.append("\t\t</control>\n\t</include>\n</includes>\n")
    with open(OUT, "w") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()
