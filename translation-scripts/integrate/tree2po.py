#!/usr/bin/env python3
################################################################
#
#  Licensed to the Apache Software Foundation (ASF) under one
#  or more contributor license agreements.  See the NOTICE file
#  distributed with this work for additional information
#  regarding copyright ownership.  The ASF licenses this file
#  to you under the Apache License, Version 2.0 (the
#  "License"); you may not use this file except in compliance
#  with the License.  You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing,
#  software distributed under the License is distributed on an
#  "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
#  KIND, either express or implied.  See the License for the
#  specific language governing permissions and limitations
#  under the License.
#
################################################################
"""Make PO files for translators from a tree localize.sdf.

The tree file is the reference: a unit takes its text from the tree when the
tree has a translation for it. Units the tree has no translation for keep what
the base PO files hold (Pootle's, already merged to the templates); a
translated one is marked fuzzy, since the tree does not hold it.

Text equal to the English counts as untranslated, as in sdf_integrate.py.

Without --tree, the base PO files only get the templates' files and locations.

usage: tree2po.py --template en-US.sdf [--tree localize.sdf] --lang de
                  --pot POTDIR [--base PODIR] --output OUTDIR
"""

import argparse
import collections
import io
import os
import subprocess
import sys
import tempfile

from translate.storage import po

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf_integrate as si  # noqa: E402


def combined_sdf(template, tree, lang, out):
    """en-US lines of the template, each followed by its tree line, if any."""
    en, tr = si.load(template, "en-US"), si.load(tree, lang)
    with open(out, "w", encoding="utf-8", newline="") as f:
        for k, cols in en.items():
            f.write("\t".join(cols) + "\n")
            t = tr.get(k)
            if t is None:
                continue
            t = list(t)
            for i in si.TEXT_COLUMNS:
                if not si.is_translation(t[i], cols[i]):
                    t[i] = ""
            if any(t[i] for i in si.TEXT_COLUMNS):
                f.write("\t".join(t) + "\n")


def locations(unit):
    return [loc.replace("%23", "#") for loc in unit.getlocations()]


def translations(path):
    """(location, English) -> translation. Not keyed by msgctxt: for some
    repeated English, oo2po repeats the context once per duplicate."""
    found = {}
    if os.path.exists(path):
        for u in po.pofile.parsefile(path).units:
            if not u.isheader() and not u.isobsolete() and u.target:
                for loc in locations(u):
                    found[(loc, u.source)] = u.target
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--template", required=True, help="en-US.sdf the tree is keyed to")
    ap.add_argument("--tree", help="the language's localize.sdf; without it, only merge --base to --pot")
    ap.add_argument("--lang", required=True, help="tree language code (pt-BR)")
    ap.add_argument("--pot", required=True, help="templates made from --template with oo2po --pot")
    ap.add_argument("--base", help="PO files merged to --pot; without it, units the tree lacks are empty")
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    stats = collections.Counter()
    with tempfile.TemporaryDirectory() as tmp:
        treepo = os.path.join(tmp, "po")
        if a.tree:
            sdf = os.path.join(tmp, "combined.sdf")
            combined_sdf(a.template, a.tree, a.lang, sdf)
            subprocess.run([sys.executable, "-m", "translate.convert.oo2po", "--progress=none",
                            "--language=" + a.lang, sdf, treepo], check=True)
        for root, _dirs, files in os.walk(a.pot):
            for name in sorted(files):
                if not name.endswith(".pot"):
                    continue
                rel = os.path.relpath(os.path.join(root, name), a.pot)[:-1]
                tree = translations(os.path.join(treepo, rel))
                pot = po.pofile.parsefile(os.path.join(root, name))
                where = {(u.getcontext(), u.source): u.getlocations() for u in pot.units if not u.isheader()}
                base = os.path.join(a.base, rel) if a.base else None
                if base and os.path.exists(base):
                    store = po.pofile.parsefile(base)
                else:
                    stats["files without base"] += 1
                    store = pot
                    base = None
                # pomerge drops the Language header, which PO editors use
                store.updateheader(add=True, Language=a.lang.replace("-", "_"))
                for u in store.units:
                    if u.isheader() or u.isobsolete():
                        continue
                    stats["units"] += 1
                    locs = where.get((u.getcontext(), u.source))
                    if locs is None:
                        sys.exit("%s: unit %s is not in the template" % (rel, u.getcontext()))
                    # po2oo writes a unit's text to every location it lists, and
                    # Pootle's files keep some locations the template dropped
                    if u.getlocations() != locs:
                        stats["locations reset"] += 1
                        u.sourcecomments = []
                        for loc in locs:
                            u.addlocation(loc)
                    found = {tree.pop((loc, u.source), None) for loc in locations(u)} - {None}
                    if len(found) > 1:
                        sys.exit("%s: unit %s has %d tree translations" % (rel, u.getcontext(), len(found)))
                    text = found.pop() if found else None
                    if text:
                        stats["from tree"] += 1
                        if u.target != text or u.isfuzzy():
                            stats["changed by tree"] += 1
                        u.target = text
                        u.markfuzzy(False)
                    elif a.tree and base and u.target and u.target != u.source and not u.isfuzzy():
                        stats["marked fuzzy"] += 1
                        u.markfuzzy(True)
                    elif base and u.target and u.isfuzzy():
                        stats["fuzzy kept"] += 1
                if tree:
                    sys.exit("%s: %d tree units have no unit in the base file" % (rel, len(tree)))
                dst = os.path.join(a.output, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with io.open(dst, "wb") as out:
                    store.serialize(out)
                stats["files"] += 1
    for k in sorted(stats):
        print("%s: %d" % (k, stats[k]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
