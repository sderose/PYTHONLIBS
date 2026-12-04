#!/usr/bin/env python3
#
# MarkdownParser: Factored out of BlockFormater.py.
# 2013-04-18; 2022-08-01: Written by Steven J. DeRose.
#
#pylint: disable=W0212
#
import sys
import re
#import os
import codecs
import argparse
from enum import Enum
from typing import Union, Tuple, Dict, Any, List

import logging
lg = logging.getLogger()

def unbackslash(s):
    return bytes(s, "utf-8").decode("unicode_escape") # python3

__metadata__ = {
    "title"        : "MarkdownParser",
    "description"  : "Simple parse/DOM-like class.",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.7",
    "created"      : "2013-04-18",
    "modified"     : "2021-11-12",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/",
}
__version__ = __metadata__["modified"]

descr = """
=Description=

Parse some variations of Markdown, to make a structure consisting of:

    document ::= div+
    div      ::= head blocks
    blocks   ::= (div | list | xmp | para | hr | table)*
    list     ::= item+
    item     ::= mark para         # Most Markdown has no multi-para items
    mark     ::= bullet | number | text
    table    ::= tr+
    tr       ::= td+
    td       ::= soup
    para     ::= soup
    soup     ::= (text | span)+
    span     ::= soup

Components can have a few properties:
    anything can have a type and/or ID
        span types include i b u s tt sup sub sc link
    blocks track how much whitespace was above them
    only xml is guaranteed to retain line-breaks
    divs and lists may have depth, but it can be implied.

==MODEL QUESTIONS==

* Do we always imply divs, even if implied? Who owns the level?
* Inconsistent table rows (? add colspan syntax)
* Factor out inline syntaxes (per prior code)
* Issue of grouping nested lists, tangent tables,....
* Are there any Markdown constructs that truly cross lines (other
than most blocks allowing continuation lines)

==On Component (SuperBlock, Block, and SubBlock) types==

Each incoming line is assigned a line-type, from:
    BLANK
    COMMENT
    HEAD
    LIST
    TABLE
    RULE
    INDENT
    TEXT
    MARKUP

As soon as one if found, a temporary

Blank Component gets created, but never pushed?

    CurLine
    -----      BLNK COM HEAD LIST TABL RULE INDE TEXT MARK
    BLANK      ++
    COMMENT
    HEAD
    LIST
    TABLE
    RULE
    INDENT
    TEXT
    MARKUP

    CurBlock??
    -----      BLNK COM HEAD LIST TABL RULE INDE TEXT MARK
    UNKNOWN
    -----      BLNK COM HEAD LIST TABL RULE INDE TEXT MARK
    DOCUMENT
    SEC
    TABLE
    LIST
    FORM
    MATH
    CHEM
    VECTOR
    #FIGURE
    -----      BLNK COM HEAD LIST TABL RULE INDE TEXT MARK
    HEAD       X
    ITEM       X
    ROW        X
    PARA       X
    CODE
    RULE
    COMMENT
    IMAGE
    -----      BLNK COM HEAD LIST TABL RULE INDE TEXT MARK
    TEXT
    CELL
    SPAN
    MARK


=Related commands=

markdown2Xml.py; BlockFormatter.py; pod2markdown.py, MRender.py.


=Known bugs and limitations=


=To Do=


=Rights=

This program is Copyright 2014 by Steven J. DeRose.
It is hereby licensed under the Creative Commons
Attribution-Share-Alike 3.0 unported license.
For more information on this license, see [here|"https://creativecommons.org"].

For the most recent version, see [http://www.derose.net/steve/utilities] or
[http://github/com/sderose].


=History=


=Options=
"""


##############################################################################
# There are more Unicode chars that can go here....
# See my Charseets
#
quoteChars = {
    "lsquo":   chr(0x2018), "rsquo":   chr(0x2019),
    "ldquo":   chr(0x201C), "rdquo":   chr(0x201D),
    "lsaquo":  chr(0x2039), "rsaquo":  chr(0x203A),
    "ldaquo":  chr(0x00AB), "rdaquo":  chr(0x00BB),
}
dashChars = {
    "endash":  chr(0x2013), "emdash":  chr(0x2014),
    "shy":     chr(0x00AD), "hypoint": chr(0x2027),
    "hyminus": chr(0x002D),
}
spaceChars = {
    "ensp":    chr(0x2002), "emsp":    chr(0x2003),
    "thinsp":  chr(0x2009), "hairsp":  chr(0x200A),
    "zerosp":  chr(0x200B), "nbsp":    chr(0x00A0),
}
specialChars = {
    "lt":      "<",            "gt":      ">",
    "apos":    "'",            "quo":     '"',
    "amp":     "&",            "hellip":  chr(0x2026),
}

specialChars.update(quoteChars)
specialChars.update(dashChars)
specialChars.update(spaceChars)
breakableExpr = r"[-\s%s]" % (specialChars)

MPverbose = 0

def warning0(msg:str):
    if (msg.startswith("====")): sys.stderr.write("\n" + "="*79 + "\n")
    sys.stderr.write(msg+"\n")
def warning1(msg:str):
    if (MPverbose >= 1): warning0(msg)
def warning2(msg:str):
    if (MPverbose >= 2): warning0(msg)

def makeVis(s:str):
    """Turn control characters into Unicode Control Pictures.
    TODO: Make wrapping treat these as breakable?
    """
    return re.sub(r"([\x01-\x0F\x11-\x1F])",  # NOT NEWLINE!
        lambda mat: chr(0x2400 + ord(mat.group(1))), s)

def toPix(mat):
    """Make control chars and space visible.
    """
    return chr(0x2400 + ord(mat.group(1)))

def xescapes(s:str):
    """Replace \\x escapes (but doesn't notice if the \\ is itself escaped).
    """
    return re.sub(r"\\x([0-9a-f][0-9a-f])",
        lambda mat: chr(int(mat.group(1), 16)), s, re.I)

def uescapes(s:str):
    """Replace \\u escapes (but doesn't notice if the \\ is itself escaped).
    """
    return re.sub(r"\\u([0-9a-f][0-9a-f][0-9a-f][0-9a-f])",
        lambda mat: chr(int(mat.group(1), 16)), s, re.I)


##############################################################################
# See https://codereview.stackexchange.com/questions/253628/enum-union-in-python
#
class AllBTypes(Enum):
    """Kinds of input lines, distinguishable purely by their content
    in isolation. There is a corresponding Component type for each,
    which may be:
        * Just counted, and never become saved blocks (Blank)
        * Limited to one physical line (Comment, Rule, Image, Head, TRow)
        * continuable by Text lines (Item, IBlock, Para)
          (possible weirdness for continuing IBlocks)
        * A special-case for lines with (starting with?) markup.
    """
    UNKNOWN  = -1

    # RegularBlock
    BLANK    = 0       #
    COMMENT  = 1       # //...
    RULE     = 2       # =========
    HEAD     = 3       # ==Intro==
    TROW     = 4       # ||A|B|C
    IMAGE    = 5       # ???
    ITEM     = 6       # *#** Cup Of Suger
    IBLOCK   = 7       # Covers Verbatim, Code, Indented Stuff....
    PARA     = 8       # Four Score Years Ago
    MARKUP   = 9       # <Whatever...>  (Embedded Html, Xml, Etc.)

    # SuperBlock
    DOCUMENT = 100   #
    SECTION  = 101   # (block)      @level @number
    TABLE    = 102   # table
    LIST     = 103   #              @type (def, unord, ord)

    # SubBlock
    TEXT     = 10     # ???
    MARK     = 11     # list-marker
    SPAN     = 12     # inline
    CELL     = 13     # table-cell      # SuperBlock, except in Markdown....


##############################################################################
#
class RegularBlockTypes(Enum):
    UNKNOWN  = -999

    # thing  = code    # markdown example
    BLANK    = 0       #

    COMMENT  = 1       # //...
    RULE     = 2       # =========
    HEAD     = 3       # ==Intro==
    TROW     = 4       # ||A|B|C
    IMAGE    = 5       # ???
    ITEM     = 6       # *#** Cup Of Suger
    IBLOCK   = 7       # Covers Verbatim, Code, Indented Stuff....
    PARA     = 8       # Four Score Years Ago
    MARKUP   = 9       # <Whatever...>  (Embedded Html, Xml, Etc.)

    @staticmethod
    def continuationText(typ) -> bool:
        return (typ in
            [ AllBTypes.ITEM, AllBTypes.IBLOCK, AllBTypes.PARA, AllBTypes.MARKUP ])

class SuperBlockTypes(Enum):
    """These are large-scale aggregates. They are never created during
    line-parsing, which produces just a sequence of regular line/block
    objects.

    Then, adjacent blocks of compatible types get grouped:
        blanks into n on following block?
        iblocks, subject to same level?
        trows into tables
        items into lists, subject to number of markers (*** vs **)
        large swaths into divs (subject to heading levels)
    """
    DOCUMENT = 100   #
    SECTION  = 101   # (block)      @level @number
    TABLE    = 102   # table
    LIST     = 103   #              @type (def, unord, ord)
    # FORM
    # MATH
    # CHEM
    # VECTOR
    # FIGURE (image + caption....)

class SubBlockTypes(Enum):
    """Going downward, inline mark(up/down) gets parsed, splitting
    a block into target runs (is it necessary/preferable to do the splitting
    on the lines individually vs as a group?)

    TODO: Is text directly in a block, still a 'span' object?
    One fewer type, the tree is homogeneous 'node' instead of node|str.
    """
    TEXT     = 10     # ???
    MARK     = 11     # list-marker
    SPAN     = 12     # inline
    CELL     = 13     # table-cell      # SuperBlock, except in Markdown....


##############################################################################
#
class Component:
    """Essentially DOM Node, but way simpler.
    The component types are roughly as granular as CSS 'display'.
    Text nodes are just strings interspersed among childNodes.
    Embedded HTML, MediaWiki macros, etc. should be supported a bit more.
    """
    def __init__(
        self,
        theBLBType=AllBTypes.UNKNOWN,
        blName:str="",
        text: str="",
        level:int=0,
        headSpace:int=0
        ):
        assert theBLBType in AllBTypes

        self.theBLBType = theBLBType      # kind of block, eNum
        self.blName = blName              # kind of block, specific
        self.level = level                # heading OR indentation level
        self.headSpace = headSpace        # num columns in a table row

        self.sourceMarker = None
        self.finalMarker = None           # ???
        self.childNodes:Union(Component, str) = []
        self.attributes = None
        self.parent = None
        self.childNum = None
        # sibs, etc.

    def appendSubBlock(self, sub):
        sub.parent = self
        sub.childNum = len(self.childNodes)
        self.childNodes.append(sub)

    def appendText(self, text:str):
        """For the moment, text nodes are just strings.
        At some point they'll need more.
        """
        self.childNodes.append(text)


class SuperBlock(Component):
    def __init__(self, **kwargs):
        assert kwargs["theBLBTypes"] >= 100
        super(SuperBlock, self).__init__(**kwargs)


class RegularBlock(Component):
    """A single block (para, listitem, headings, table row, etc).
    """
    def __init__(self, **kwargs):
        assert kwargs["theBLBTypes"] >= 10 and kwargs["theBLBTypes"] < 100
        super(RegularBlock, self).__init__(**kwargs)


class RowBlock(Component):
    """Table-row is a special block type, because it can only
    consist of a homogeneous series of cells, which are essentially
    SuperBlocks (they can contain multiple regular blocks -- in principle,
    though not in typical MarkDowns)
    """
    def __init__(self, **kwargs):
        assert kwargs["theBLBTypes"] >= 10 and kwargs["theBLBTypes"] < 100
        super(RowBlock, self).__init__(**kwargs)


class SubBlock(Component):
    """A text-run, roughly equivalent to an HTML/XML text mode
    or "inline" element.
    """
    def __init__(self, **kwargs):
        assert kwargs["theBLBTypes"] >= 1 and kwargs["theBLBTypes"] < 10
        super(SubBlock, self).__init__(**kwargs)


###############################################################################
#
class SourceLine:
    # Maybe capture as \1, the part to remove?
    lineStartExprs = [
        ( r"(\s*</?[.\w][-.:\w]+[^>]*>)", AllBTypes.MARKUP ),

        ( r"(\s*)$",                   AllBTypes.BLANK ),
        ( r"(//)",                     AllBTypes.COMMENT ), # TODO: Make optional
        ( r"(#+)[^#].*(#+\s*)$",       AllBTypes.HEAD ),    # Add =...= style?
        ( r"([*#\d]+([.):])?\s)",      AllBTypes.ITEM ),
        ( r"(:\w+:)",                  AllBTypes.ITEM ),  # Deflist
        # TODO Def lists!
        ( r"(\|\|)",                   AllBTypes.TROW ),
        ( r"(==+)",                    AllBTypes.RULE ),
        ( r"(\s+)",                    AllBTypes.IBLOCK ),
        ( r"[\w\\()[]{}$]",            AllBTypes.TEXT ),
    ]

    def __init__(self, raw:str, options:Dict=None):
        self.raw = raw
        self.clean = raw
        self.level = 0
        self.indent = 0
        self.cols = None
        self.listLevels = None
        self.theBLBType = self.categorize(self.raw)
        self.options = options if options else {}

        if (self.theBLBType in [ AllBTypes.BLANK, AllBTypes.COMMENT ]):
            pass
        elif (self.theBLBType == AllBTypes.HEAD):
            self.clean = self.raw.lstrip("#")
            self.level = len(self.clean)
        elif (self.theBLBType == AllBTypes.ITEM):
            self.listLevels, self.clean = self.stripLists(raw)
        elif (self.theBLBType == AllBTypes.TROW):
            self.cols = self.parseColumns(raw)
            self.clean = ""
        elif (self.theBLBType == AllBTypes.RULE):
            pass
        elif (self.theBLBType == AllBTypes.IBLOCK):
            self.indentSize, self.clean = self.unIndent(
                self.raw, tabStops=options['tabStops'])
        elif (self.theBLBType == AllBTypes.TEXT):
            pass
        else:
            assert False

    @staticmethod
    def categorize(s:str):
        """What the heck kind of input line is it, anyway?
        TODO: Add way to disable HTML/MARKUP recognition.
        """
        for expr, typ in SourceLine.lineStartExprs:
            if (re.match(expr, s)): return typ
        lg.warning("Unexpected line-start in: %s", (s))
        return AllBTypes.TEXT

    def unIndent(self, s:str, tabStops:int) -> (int, str):
        """Strip of leading whitespace, and figure its width.
        """
        col = 1  # People counts lines and columns from 1. Deal.
        i = 0
        for c in s:
            i += 1
            if (c == " "):
                col += 1
            elif (c == "\t"):
                col = int(col/tabStops) + tabStops
            else:
                break
        return col, s[col:]

    def stripLists(self, s:str):
        """Figure out what sequence of list types, from flags:
            * for unordered, # for ordered, nnn for explicit ordered (?)
        """
        mat = re.search(r"^[*#\d]+", s)
        listTypes = []
        for lc in mat.group(0):
            if (lc == "*"): listTypes.append("U")
            elif (lc == "#"): listTypes.append("O")
            else:
                if (not listTypes or listTypes[-1] in "UO"):
                    listTypes.append(lc)
                else:
                    listTypes[-1] += lc

        return listTypes, s[len(mat.group(1)):]

    def parseColumns(self, s:str):
        """Break into simple columns.
        TODO: Add a way to escape "|"? or just have &vbar;?
        """
        return s[2:].split(separator="|")


###############################################################################
#
class MarkDownLoader():
    """Create a DOM-like structure from Markdown source.
    Roughly:
        Bread the input into block-level units (p, item, xmp, tr, head, hr ...)
        Imply superblocks (list, table, div)
        Parse line-internals
        Record escaped chars
    """
    _options:Dict[str, Any] = {
        "verbose":     0,         # Extra messages?
        "showInvis":   False,     # Replace invisible chars
        "tabStops":    4,         # Expand tabs per this interval
        "hangIndent":  2,         # Add to non-first lines of list items etc.
        "xescapes":    False,     # Recognize \xFF codes, \n, etc.
        "uescapes":    False,     # Recognize \uFFFF codes
        "entities":    False,     # Recognize &#65; &#x41; &bull; etc.
        "breakLong":   False,     # Can split inside long tokens (like URLs)
        "altFill":     None,      # Replacement for _fill_text().
        "comment":     "$",       # Comment indicator
        "externalParser": None,
    }

    def __init__(self, options:Dict=None):
        self.options = options.copy()

    def load(self, path:str) -> List:
        ifh = codecs.open(path, "r", encoding="utf-8")
        blocks = [ SuperBlock(theBLBType="document") ]
        curBlock = None
        for i, rec in enumerate(ifh.readlines()):
            lg.log(logging.INFO-2, "LINE %3d: <<%s>>" % (i, rec))
            lineObj = SourceLine(rec)
            lineType = lineObj.theBLBType

            if   (lineType == AllBTypes.BLANK):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.UNKNOWN)  # TODO ???
                curBlock.headSpace = 1
            elif (lineType == AllBTypes.COMMENT):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.HEAD):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.ITEM):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.TROW):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.RULE):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.IBLOCK):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.TEXT):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            elif (lineType == AllBTypes.MARKUP):
                blocks.append(curBlock)
                curBlock = RegularBlock(theBLBTypes=AllBTypes.TEXT)
            else:
                assert False

        return(blocks)

    def makeBlocks(self, text:str) -> List:
        """Parse the input line by line and divide into blocks.
        Blocks are groups of non-blank lines that:
            end at any blank line
            end before any line starting with markdown punctuation,
                such as [\\d#*=#|]
            end after any line representing a heading, rule, tr
        TODO: Group constant indent, or all indent?

        Explicit blank lines are recorded on the following block.
        The returned blocks do NOT have final \n.
        """
        blocks = [ "" ]
        breakAfter = False
        for t in re.split(r"\n", text, flags=re.MULTILINE | re.UNICODE):
            blockType = "???"
            if (self._options["comment"]!="" and
                t.startswith(self._options["comment"])):
                blockType = "COMMENT"
            elif (t.strip() == ""):                 # blank line
                blocks.append("")
                breakAfter = True
                blockType = "BLANK"
            elif (t[0] == "="):                     # heading
                blocks.append(t)
                breakAfter = True
                blockType = "HEAD"
            elif (re.match(r"-{3,}|={3,}\s*$", t)): # rule
                blocks.append("=" * 79)
                breakAfter = True
                blockType = "RULE"
            elif (t[0] == "|"):                     # table row
                blocks.append(t)
                breakAfter = True
                blockType = "TROW"
            elif (t[0] in "*#:0123456789 \t"):      # keep line break
                blocks.append(t)
                blockType = "ITEM"
            else:                                   # continued text
                if (breakAfter):
                    blocks.append(t)
                    breakAfter = False
                    blockType = "PARA"

                else:
                    if (blocks[-1] != ""): blocks[-1] += " "
                    blocks[-1] += t
                    blockType = "PARA"
            #print("+%s: %s" % (blockType, blocks[-1]))
            assert blockType in AllBTypes
        return blocks

    def doSpecialChars(self, item: str) -> Tuple[str, str]:
        """Expand tabs, escapes, entities, etc.
        Return the expanded text, but with leading indent separate
        TODO: Switch to markdown2Xml.InlineMapper class.
        """
        indentString = ""
        mat = re.match(r"^([ \t]+)", item)
        if (mat):
            indentString = mat.group(1).expandtabs(
                self._options["tabStops"])
            item = item[len(mat.group(1)):]
        if (self._options["xescapes"]):
            item = xescapes(item)
        if (self._options["uescapes"]):
            item = uescapes(item)
        if (self._options["entities"]):
            assert False, "entities not yet implemented"
        if (self._options["showInvis"]):
            item = makeVis(item)
        return item, indentString

    @staticmethod
    def _alt_fill(item:str, width:int, indentString: str) -> str:
        """In case _fill_text changes or goes away....
        The splitting regex forces a break at the longest non-space token
        smaller than line width (minus indent).
        Python \\s does not include U+200b, ZERO WIDTH SPACE and some other.
        TODO: factor out our substitution for \\s, and add more variant spaces.
        """
        lines = []
        tokenExpr = r"%s*(\S.{,%d}(?=%s))" % (
            breakableExpr, width-len(indentString)-2, breakableExpr)
        for x in re.finditer(tokenExpr, item, re.MULTILINE):
            #print("Wrap trial: '%s'" % (x.group(1)))
            lines.append(indentString + x.group(1))
        return "\n".join(lines)


###############################################################################
# Main
#
if __name__ == "__main__":
    from BlockFormatter import BlockFormatter

    def processOptions():
        parser = argparse.ArgumentParser(
            description=descr, formatter_class=BlockFormatter)

        parser.add_argument(
            "--altFill", action="store_true",
            help="Use an alternate method to fill lines.")
        parser.add_argument(
            "--breakLong", action="store_true",
            help="Allow breaking long tokens (like URLs) at non-spaces.")
        parser.add_argument(
            "--comment", type=str, metavar="C", default="//",
            help="Treat lines starting with this, as comment lines.")
        parser.add_argument(
            "--entities", action="store_true",
            help="Recognize HTML/XML special characters.")
        parser.add_argument(
            "--externalParser", action="store_true",
            help="Use markdown2Xml.py for parsing, instead of local code.")
        parser.add_argument(
            "--hangIndent", type=int, default=2,
            help="Apply hanging indents of this many spaces.")
        parser.add_argument(
            "--iencoding", "--input-encoding", type=str, metavar="E", default="utf-8",
            help="Assume this character set for input files. Default: utf-8.")
        parser.add_argument(
            "--oencoding", "--output-encoding", type=str, metavar="E",
            help="Use this character set for output files.")
        parser.add_argument(
            "--page", "--less", "--more", action="store_true",
            help="Send the output to `less` instead of just stdout.")
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help="Suppress most messages.")
        parser.add_argument(
            "--showInvis", action="store_true",
            help="Turn control characters etc. to visible forms.")
        parser.add_argument(
            "--split", action="store_true",
            help="Just split lines.")
        parser.add_argument(
            "--tabStops", type=int, default=4,
            help="Assume tabstops every n columns.")
        parser.add_argument(
            "--uescapes", action="store_true",
            help="Recognize \\uFFFF-style special characters.")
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
            "--xescapes", action="store_true",
            help="Recognize \\xFF-style special characters.")

        parser.add_argument(
            "files", type=str,
            nargs=argparse.REMAINDER,
            help="Path(s) to input file(s)")

        args0 = parser.parse_args()
        return(args0)

    ###########################################################################
    #

    args = processOptions()
    BlockFormatter._options["verbose"] = args.verbose
    BlockFormatter._options["externalParser"] = args.externalParser
    if (args.altFill):
        BlockFormatter._options["altFill"] = BlockFormatter._alt_fill

    print("*** Testing BlockFormatter.py (level 1) ***\n")

    if (len(args.files) == 0):
        tfile = "/tmp/BlockFormatter.md"
        warning0("No files specified, copying own help text to %s" % (tfile))
        fh = codecs.open(tfile, "wb", encoding=args.iencoding)
        fh.write(descr)
        fh.close()
        args.files.append(tfile)

    for path0 in args.files:
        warning0("\n******* Starting test file '%s'" % (path0))
        fh0 = codecs.open(path0, "r", encoding=args.iencoding)
        testText = fh0.read()
        if (args.split):
            print("*** Just splitting")
            lenSoFar = 0
            for i0, t0 in enumerate(
                re.split(r"\n", testText, flags=re.MULTILINE | re.UNICODE)):

                print("%04d (%6d)==>%s<==\n" % (i0, lenSoFar, t0))
                lenSoFar += len(t0)
            sys.exit()

        hf = BlockFormatter(None)
        if (args.page):
            from subprocess import check_output
            tmpfile = "/tmp/BlockFormatter.txt"
            with codecs.open(tmpfile, "wb", encoding="utf-8") as ofh:
                ofh.write(testText)
            check_output([ "less", tmpfile])
        else:
            print(hf._format_text(testText))
