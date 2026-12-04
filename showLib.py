#!/usr/bin/env python3
#
# showLib.py: Display the API of a given Python library.
# 2024-12-21: Written by Steven J. DeRose.
#
import sys
#import os
#import codecs
import logging
import importlib
import inspect
from collections import namedtuple

lg = logging.getLogger("showLib.py")

__metadata__ = {
    "title"        : "showLib.py",
    "description"  : "Display the API of a given Python library.",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.9",
    "created"      : "2024-12-21",
    "modified"     : "2024-12-21",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__["modified"]

descr = """
=Name=

showLib.py

=Description=

==Usage==

    showLib.py [options] [files]


=See also=


=Known bugs and Limitations=


=To do=


=History=

* 2024-12-21: Written by Steven J. DeRose.


=Rights=

Copyright 2024-12-21 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/] for more information.

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=
"""

###############################################################################
# Main
#
keyProps = {}

def keyFnName(x):
    return keyProps[x]
def keyFnBasename(x):
    return theProps[x].nam.strip("_")
def keyFnType(x):
    return theProps[x].typ

if __name__ == "__main__":
    import argparse

    def processOptions() -> argparse.Namespace:
        try:
            from BlockFormatter import BlockFormatter
            parser = argparse.ArgumentParser(
                description=descr, formatter_class=BlockFormatter)
        except ImportError:
            parser = argparse.ArgumentParser(description=descr)

        parser.add_argument(
            "--nunder", action="store_true",
            help="Discard names starting with underscore(s).")
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help="Suppress most messages.")
        parser.add_argument(
            "--sort", type=str, default="name",
            choices=[ "name", "basename", "type" ],
            help="How to sort the list.")
        parser.add_argument(
            "--verbose", "-v", action="count", default=0,
            help="Add more messages (repeatable).")
        parser.add_argument(
            "--version", action="version", version=__version__,
            help="Display version information, then exit.")

        parser.add_argument(
            "libs", type=str, nargs=argparse.REMAINDER,
            help="The library(s) to show.")

        args0 = parser.parse_args()
        if (lg and args0.verbose):
            logging.basicConfig(level=logging.INFO - args0.verbose)

        return(args0)


    ###########################################################################
    #
    args = processOptions()

    if (len(args.libs) == 0):
        lg.warning("No library(s) specified.")
        sys.exit()

    Props = namedtuple("Props",
        [ "nam", "obj", "typ", "sig" ])

    theProps = {}
    for lib in args.libs:
        print(f"\n{lib}")
        theProps.clear()
        pNames = []
        try:
            module = importlib.import_module(lib)
        except ImportError:
            lg.error("Unable to import '%s'.", lib)
            continue

        for nam in dir(module):
            if args.nunder and nam.startswith("_"): continue
            pNames.append(nam)
            sig = ""
            obj = getattr(module, nam)
            if callable(obj):
                try:
                    sig = str(inspect.signature(obj))
                except ValueError:
                    pass
            theProps[nam] = Props(nam, obj, type(obj).__name__, sig)

        if args.sort == "name":
            keyFunc = keyFnName
        elif args.sort == "basename":
            keyFunc = keyFnBasename
        elif args.sort == "type":
            keyFunc = keyFnType
        sKeys = sorted(pNames, key=keyFunc)

        for k in sKeys:
            print("    %-20s %s" % (k, theProps[k].typ))
