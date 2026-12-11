"""Writes skin.pneuma/xml/Includes_DetailsRows.xml, the rows under a page's buttons, and
Includes_SearchRows.xml, the Search tab's rows of results.

A page shows whichever of its rows have something to list, so Up and Down can't name a fixed
neighbor. Each row gets two variables, the nearest row above and below that lists something, and
moves focus by them. The rows sit in one grouplist that scrolls itself to the focused row.

Run it after changing ROWS:  python3 dev/gen_details_rows.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "skin.pneuma", "xml", "Includes_DetailsRows.xml")

PROP = "Window(Home).Property(Pneuma.Details.{})"
ID = "$INFO[" + PROP.format("Id") + "]"
PLUGIN = "plugin://script.pneuma.helper/?row="
IS = "String.IsEqual(" + PROP.format("Type") + ",{})"
BACK = "RunScript(script.pneuma.helper,action=pageback)"
BACK_IF = "!String.IsEmpty(" + PROP.format("Stack") + ")"
OPEN = "RunScript(script.pneuma.helper,action=open,id=$INFO[ListItem.Property(pneuma.id)],type=$INFO[ListItem.Property(pneuma.type)])"

# id, include, header, content, extra condition (beyond having something to list), onclick
ROWS = [
    (211, "PneumaLandscapeRow", "$LOCALIZE[31908]",
     PLUGIN + "episodes&amp;id=$INFO[" + PROP.format("SeriesId") + "]&amp;season=$VAR[PneumaDetailsSeason]",
     "[" + IS.format("Series") + " | $EXP[PneumaDetailsInSeason]]", OPEN),
    (265, "PneumaPosterRow", "$LOCALIZE[31964]", PLUGIN + "collection&amp;id=$VAR[PneumaDetailsBoxSet]", "", OPEN),
    (240, "PneumaLandscapeRow", "$LOCALIZE[31962]", PLUGIN + "chapters&amp;id=" + ID, "",
     "RunScript(script.pneuma.helper,action=chapter,id=$INFO[ListItem.Property(pneuma.id)],ticks=$INFO[ListItem.Property(pneuma.ticks)])"),
    (250, "PneumaLandscapeRow", "$LOCALIZE[31963]", PLUGIN + "extras&amp;id=" + ID, "",
     "RunScript(script.pneuma.helper,action=play,id=$INFO[ListItem.Property(pneuma.id)],resume=true)"),
    (220, "PneumaCastRow", "$LOCALIZE[31909]", PLUGIN + "cast&amp;id=" + ID, "", None),
    (225, "PneumaCastRow", "$LOCALIZE[31980]", PLUGIN + "cast&amp;part=guests&amp;id=" + ID, "", None),
    (270, "PneumaPosterRow", "$LOCALIZE[31964]", PLUGIN + "person&amp;type=Movie&amp;id=$VAR[PneumaDetailsPerson]", "", OPEN),
    (271, "PneumaPosterRow", "$LOCALIZE[31965]", PLUGIN + "person&amp;type=Series&amp;id=$VAR[PneumaDetailsPerson]", "", OPEN),
    (260, "PneumaPosterRow", "$INFO[" + PROP.format("Collection") + ",$LOCALIZE[31966] ,]",
     PLUGIN + "collection&amp;id=$INFO[" + PROP.format("CollectionId") + "]", "", OPEN),
    (230, "PneumaPosterRow", "$LOCALIZE[31910]", PLUGIN + "similar&amp;id=$VAR[PneumaDetailsTitle]",
     "!$EXP[PneumaDetailsInSeason]", OPEN),
    (290, "PneumaTagRow", "$LOCALIZE[31981]", PLUGIN + "tags&amp;id=$VAR[PneumaDetailsTitle]", "", OPEN),
    (280, "PneumaInfoRow", "$LOCALIZE[31967]",
     PLUGIN + "media&amp;id=$VAR[PneumaDetailsMedia]&amp;version=$INFO[" + PROP.format("Version") + "]", "",
     "RunScript(script.pneuma.helper,action=version,id=$INFO[ListItem.Property(pneuma.id)],version=$INFO[ListItem.Property(pneuma.version)])"),
]
LOADING = "!String.IsEmpty(" + PROP.format("Loading") + ")"
SEASONS = 210
ORDER = [SEASONS] + [row[0] for row in ROWS]
EXTRA = {SEASONS: IS.format("Series")}
EXTRA.update({row[0]: row[4] for row in ROWS})


def listed(control):
    """Whether a row has something to list, which is what shows it."""
    parts = ["Integer.IsGreater(Container({}).NumItems,0)".format(control)]
    if EXTRA.get(control):
        parts.append(EXTRA[control])
    return " + ".join(parts)


def neighbor(name, control, candidates, fallback):
    lines = ['\t<variable name="{}{}">'.format(name, control)]
    for other in candidates:
        lines.append('\t\t<value condition="{}">{}</value>'.format(listed(other), other))
    lines.append("\t\t<value>{}</value>".format(fallback))
    lines.append("\t</variable>")
    return lines


# The Search tab's rows, one per kind of result: id, include, header, kind.
SEARCH_FIELD = 4010
SEARCH = [
    (4101, "PneumaPosterRow", "$LOCALIZE[31964]", "movies"),
    (4102, "PneumaPosterRow", "$LOCALIZE[31965]", "shows"),
    (4103, "PneumaLandscapeRow", "$LOCALIZE[31908]", "episodes"),
    (4105, "PneumaPosterRow", "$LOCALIZE[31973]", "collections"),
    (4106, "PneumaCastRow", "$LOCALIZE[31974]", "people"),
    (4107, "PneumaSquareRow", "$LOCALIZE[31975]", "albums"),
    (4108, "PneumaSquareRow", "$LOCALIZE[31976]", "artists"),
    (4109, "PneumaSquareRow", "$LOCALIZE[31977]", "tracks"),
    (4110, "PneumaSquareRow", "$LOCALIZE[31978]", "channels"),
]
SEARCH_OUT = os.path.join(HERE, "..", "skin.pneuma", "xml", "Includes_SearchRows.xml")
QUERY = "Window(Home).Property(Pneuma.Search.Query)"
SEARCHING = "!String.IsEmpty(Window(Home).Property(Pneuma.Search.Loading))"


def has(control):
    return "Integer.IsGreater(Container({}).NumItems,0)".format(control)


def search():
    """Writes the Search tab's rows. They work as a page's rows do: only rows with results show,
    and each moves focus to the nearest row above and below that has some."""
    ids = [row[0] for row in SEARCH]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           "<!-- Written by dev/gen_details_rows.py. Change that, not this. -->",
           "<includes>"]

    def nearest(name, control, candidates, fallback):
        lines = ['\t<variable name="{}{}">'.format(name, control)]
        lines += ['\t\t<value condition="{}">{}</value>'.format(has(other), other) for other in candidates]
        return lines + ["\t\t<value>{}</value>".format(fallback), "\t</variable>"]

    out += nearest("PneumaSearchBelow", SEARCH_FIELD, ids, SEARCH_FIELD)
    for index, control in enumerate(ids):
        out += nearest("PneumaSearchAbove", control, reversed(ids[:index]), SEARCH_FIELD)
        out += nearest("PneumaSearchBelow", control, ids[index + 1:], control)
    # A search that has finished and found nothing, in any row.
    nothing = ["!String.IsEmpty({})".format(QUERY), "!" + SEARCHING]
    nothing += ["!Container({0}).IsUpdating + !{1}".format(control, has(control)) for control in ids]
    out.append('\t<expression name="PneumaSearchNothing">{}</expression>'.format(" + ".join(nothing)))
    out.append('\t<include name="PneumaSearchRows">')
    for control, include, header, kind in SEARCH:
        visible = "!String.IsEmpty({}) + [{} | Container({}).IsUpdating | {}]".format(QUERY, has(control), control, SEARCHING)
        out.append('\t\t<include content="{}">'.format(include))
        for name, value in [("id", control), ("header", header),
                            ("content", PLUGIN + "search&amp;type={}&amp;q=$INFO[{}]".format(kind, QUERY)),
                            ("visible", visible),
                            ("passed", " | ".join(["!" + has(control)] + ["Control.HasFocus({})".format(other)
                                                                         for other in ids[ids.index(control) + 1:]])),
                            ("onup", "SetFocus($VAR[PneumaSearchAbove{}])".format(control)),
                            ("ondown", "SetFocus($VAR[PneumaSearchBelow{}])".format(control)),
                            ("onback", "SetFocus({})".format(SEARCH_FIELD))]:
            out.append('\t\t\t<param name="{}" value="{}" />'.format(name, value))
        out.append("\t\t</include>")
    out += ["\t</include>", "</includes>", ""]
    with open(SEARCH_OUT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))
    print("wrote", os.path.relpath(SEARCH_OUT, os.path.join(HERE, "..")))


def main():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           "<!-- Written by dev/gen_details_rows.py. Change that, not this. -->",
           "<includes>"]
    # Down from the buttons lands on the first row that lists something.
    out += neighbor("PneumaRowBelow", 90, ORDER, 90)
    for index, control in enumerate(ORDER):
        out += neighbor("PneumaRowAbove", control, reversed(ORDER[:index]), 90)
        out += neighbor("PneumaRowBelow", control, ORDER[index + 1:], control)
    out.append('\t<include name="PneumaDetailsRows">')
    for control, include, header, content, extra, onclick in ROWS:
        # A row shows while it has something to list or is listing. While the page loads, every row
        # shows, unseen, as Kodi only lists a row again while it shows.
        visible = "[{}] | [Container({}).IsUpdating{}] | {}".format(
            listed(control), control, " + " + extra if extra else "", LOADING)
        unseen = "!Integer.IsGreater(Container({}).NumItems,0)".format(control)
        # The list scrolls only as far as it must, which leaves the row above the focused one cut
        # off at the top. A row fades once focus is on a row below it.
        below = [row[0] for row in ROWS[[row[0] for row in ROWS].index(control) + 1:]]
        if below:
            unseen += " | " + " | ".join("Control.HasFocus({})".format(other) for other in below)
        out.append('\t\t<include content="{}">'.format(include))
        params = [("id", control), ("header", header), ("content", content), ("visible", visible),
                  ("onup", "SetFocus($VAR[PneumaRowAbove{}])".format(control)),
                  ("ondown", "SetFocus($VAR[PneumaRowBelow{}])".format(control)),
                  ("onback", BACK), ("onback_condition", BACK_IF), ("passed", unseen)]
        if onclick:
            params.append(("onclick", onclick))
        for name, value in params:
            out.append('\t\t\t<param name="{}" value="{}" />'.format(name, value))
        out.append("\t\t</include>")
    out += ["\t</include>", "</includes>", ""]
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))
    print("wrote", os.path.relpath(OUT, os.path.join(HERE, "..")))


if __name__ == "__main__":
    main()
    search()
