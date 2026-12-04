#!/usr/bin/env python3
#
# numericSort.py: Handle numeric sorting more flexibly than usual.
# 2024-05-02: Written by Steven J. DeRose.
#
import sys
import os
import codecs
import logging

lg = logging.getLogger("numericSort")

__metadata__ = {
    "title"        : "numericSort",
    "description"  : "Handle numeric sorting more flexibly than usual.",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.9",
    "created"      : "2024-05-02",
    "modified"     : "2024-05-02",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__["modified"]

descr = """
=Name=
numericSort: Handle numeric sorting more flexibly than usual.


=Description=

Handle numeric sorting more flexibly than usual...

* scientific notation
* (bbedit sort lines seems not to even do negatives)
* commas
* UK-style command/period swap
* -h magnitude suffixes
* percent and permille
* spelled-out numbers?
* numeric ranges, maybe?
* complexes (even though they're not sortable)
* leading ~
* fractions, mixed, Unicode
* hex, octal, binary
* ordinals like 5th?
* dollar/currency signs, dollars/cents (eww, conversion rates?
* $12 million

Separate unit support?
* 4'2"
* english/metric
* datetime
* letter grades w/ +/-
* lumber sizes

==Usage==

    numericSort.py [options] [files]


=See also=


=Known bugs and Limitations=


=To do=


=History=

* 2024-05-02: Written by Steven J. DeRose.


=Rights=

Copyright 2024-05-02 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/] for more information.

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=
"""


###############################################################################
#
def doOneFile(path:str) -> int:
    """Read and deal with one individual file.
    """
    if (not path):
        if (sys.stdin.isatty() and not args.quiet): print("Waiting on STDIN...")
        fh = sys.stdin
    else:
        try:
            fh = codecs.open(path, "r", encoding=args.iencoding)
        except IOError as e:
            lg.info("Cannot open '%s':\n    %s", path, e)
            return 0

    recnum = 0
    for rec in fh.readlines():
        recnum += 1
        if (args.tickInterval and (recnum % args.tickInterval == 0)):
            lg.info("Processing record %s.", recnum)
        if (rec == ""): continue  # Blank record
        rec = rec.rstrip()
        print(rec)
    if  (fh != sys.stdin): fh.close()
    return recnum

def doOneXmlFile(path):
    """Parse and load
    """
    from xml.dom import minidom
    from domextensions import DomExtensions
    DomExtensions.patchDom(minidom)
    xdoc = minidom.parse(path)
    docEl = xdoc.documentElement
    paras = docEl.getElementsByTagName("P")
    for para in paras:
        print(para.textValue)
    return 0


###############################################################################
# Main
#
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
            "--color",  # Don't default. See below.
            help="Colorize the output.")
        parser.add_argument(
            "--iencoding", "--input-encoding", type=str, metavar="E", default="utf-8",
            help="Assume this character coding for input. Default: utf-8.")
        parser.add_argument(
            "--ignoreCase", "--ignore-case", "-i", action="store_true",
            help="Disregard case distinctions.")
        parser.add_argument(
            "--oencoding", "--output-encoding", type=str, metavar="E", default="utf-8",
            help="Use this character coding for output. Default: iencoding.")
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help="Suppress most messages.")
        #parser.add_argument(
        #    "--recursive", action="store_true",
        #    help="Descend into subdirectories.")
        parser.add_argument(
            "--unicode", action="store_const", dest="iencoding",
            const="utf8", help="Assume utf-8 for input files.")
        parser.add_argument(
            "--verbose", "-v", action="count", default=0,
            help="Add more messages (repeatable).")
        parser.add_argument(
            "--version", action="version", version=__version__,
            help="Display version information, then exit.")

        parser.add_argument(
            "files", type=str, nargs=argparse.REMAINDER,
            help="Path(s) to input file(s)")

        args0 = parser.parse_args()
        if (lg and args0.verbose):
            logging.basicConfig(level=logging.INFO - args0.verbose)

        if (args0.color is None):
            args0.color = ("CLI_COLOR" in os.environ and sys.stderr.isatty())
        #lg.setColors(args0.color)
        return(args0)


    ###########################################################################
    #
    args = processOptions()
    if (args.iencoding and not args.oencoding):
        args.oencoding = args.iencoding
    if (args.oencoding):
        # https://stackoverflow.com/questions/4374455/
        # sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
        sys.stdout.reconfigure(encoding="utf-8")

    if (len(args.files) == 0):
        lg.warning("numericSort.py: No files specified....")
        doOneFile(None)
    else:
        for path0 in args.files:
            if (path0.endswith(".xml")): doOneXmlFile(path0)
            else: doOneFile(path0)

        if (not args.quiet):
            lg.info("numericSort.py: Done, %d files.\n", len(args.files))
