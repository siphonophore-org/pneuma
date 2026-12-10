"""Writes the slide and fade rules for a stack of rows in a grouplist.

The focused row moves up to the top of the stack, so rows above it slide away and fade.
The last row is the exception: the row above it stays, so the stack never scrolls past its end.

Usage: python3 tools/rowslides.py skin.pneuma/xml/Home.xml 2001 [--first-offset 420 --first-exp PneumaHomePastFirst]
The grouplist's rows are the PneumaLandscapeRow/PneumaPosterRow includes inside it, each with
id, visible and passed params. Their heights come from the row kind.
"""
import re
import sys

HEIGHTS = {"PneumaLandscapeRow": 410, "PneumaPosterRow": 470}
SLIDE = '{ind}<animation effect="slide" end="0,-{h}" time="300" tween="cubic" easing="out" condition="{c}">Conditional</animation>'


def any_of(conds):
    return " | ".join("[{}]".format(c) for c in conds)


def rules(rows):
    """For each row, the condition under which it slides away: a later row has focus, and that
    row isn't the last shown row sitting right below this one."""
    out = []
    for i, row in enumerate(rows):
        parts = []
        for j in range(i + 1, len(rows)):
            between = [r["visible"] for r in rows[i + 1:j]]
            after = [r["visible"] for r in rows[j + 1:]]
            keep = between + after
            if not keep:
                continue
            parts.append("[Control.HasFocus({}) + [{}]]".format(rows[j]["id"], any_of(keep)))
        out.append("[{}] + [{}]".format(row["visible"], " | ".join(parts)) if parts else "false")
    return out


def main(path, group_id, first_offset, first_exp=None):
    s = open(path).read()
    start = s.index('<control type="grouplist" id="{}">'.format(group_id))
    end = s.index("\t\t\t</control>", start)
    block = s[start:end]
    rows = []
    for m in re.finditer(r'<include content="(Pneuma\w+Row)">(.*?)</include>', block, re.S):
        params = dict(re.findall(r'<param name="(\w+)" value="([^"]*)" />', m.group(2)))
        rows.append({"kind": m.group(1), "id": params["id"], "visible": params["visible"],
                     "h": HEIGHTS[m.group(1)], "span": m.span()})
    conds = rules(rows)
    # Rows fade with the same rule they slide by.
    new = block
    for row, cond in reversed(list(zip(rows, conds))):
        a, b = row["span"]
        inc = new[a:b]
        inc = re.sub(r'<param name="passed" value="[^"]*" />', '<param name="passed" value="{}" />'.format(cond), inc)
        new = new[:a] + inc + new[b:]
    ind = re.search(r"\n(\t+)<itemgap>", new).group(1)
    new = re.sub(r"\n\t+<animation effect=\"slide\"[^\n]*Conditional</animation>", "", new)
    anim = []
    if first_offset:
        # The hero gives its space once focus is on any row after the first one shown.
        later = ["[Control.HasFocus({}) + [{}]]".format(r["id"], any_of([x["visible"] for x in rows[:k]]))
                 for k, r in enumerate(rows) if k]
        anim.append(SLIDE.format(ind=ind, h=first_offset, c="$EXP[{}]".format(first_exp) if first_exp else " | ".join(later)))
    for row, cond in zip(rows, conds):
        if cond != "false":
            anim.append(SLIDE.format(ind=ind, h=row["h"], c=cond))
    new = new.replace("\n{}<itemgap>".format(ind), "\n{}<itemgap>".format(ind), 1)
    gap_end = new.index("\n", new.index("<itemgap>")) 
    # Put the animations right after the grouplist's onup line when there is one, else after itemgap.
    anchor = new.find("<onup>")
    anchor = new.index("\n", anchor) if anchor != -1 else gap_end
    new = new[:anchor] + "\n" + "\n".join(anim) + new[anchor:]
    s = s[:start] + new + s[end:]
    open(path, "w").write(s)
    print("{} rows, {} slide rules".format(len(rows), len(anim)))


if __name__ == "__main__":
    args = sys.argv[1:]
    offset = 0
    if "--first-offset" in args:
        k = args.index("--first-offset")
        offset = int(args[k + 1])
        del args[k:k + 2]
    exp = None
    if "--first-exp" in args:
        k = args.index("--first-exp")
        exp = args[k + 1]
        del args[k:k + 2]
    main(args[0], args[1], offset, exp)
