#!/usr/bin/env python3
#
# PowerStat.py: A Python clone+lib (more or less) of 'stat'.
# 2020-11-23: Written by Steven J. DeRose.
#
import sys
import os
import stat
import math
import time
from typing import Any, Dict, Union
import re
import pwd
import grp

PY3 = sys.version_info[0] == 3
if (PY3 and sys.version_info[1] < 7):
    def isascii(s):
        return all(ord(c) < 128 for c in s)

__metadata__ = {
    "title"        : "PowerStat",
    "description"  : "A Python clone+lib (more or less) of 'stat'.",
    "rightsHolder" : "Steven J. DeRose",
    "creator"      : "http://viaf.org/viaf/50334488",
    "type"         : "http://purl.org/dc/dcmitype/Software",
    "language"     : "Python 3.7",
    "created"      : "2020-11-23",
    "modified"     : "2026-12-04",
    "publisher"    : "http://github.com/sderose",
    "license"      : "https://creativecommons.org/licenses/by-sa/3.0/"
}
__version__ = __metadata__['modified']


descr = """
=Description=

[UNFINISHED]

Do pretty much what *nix `stat` does, but from and for Python. This also adds
access to a variety of other file information accessible via the Python `stat`
interface, using an extension of the usual `stat -f` %-string, to accept names
rather than just single letters to specify the datum desired.

==Usage as Command==

    PowerStat.py [file]

This will do the same thing as `stat [file]'. Except it isn't right yet.
It does have `-x` to display a more readable form.

Like `stat`, this reports on a symbolic link itself (via `lstat`) unless
`-L` is given, in which case it reports on the link's target.

The most visible change is that the -f (format) option can take names
instead of just single letters for what to show. See below under "Formats".

==Usage as Library==

    import PowerStat
    statFormat = "%Sp %2l %-8Su %-8Sg %8z %Sm %N"
    ps = PowerStat.PowerStat(statFormat)
    for f in myFiles:
        print(ps.format(f))

produces a display quite like `ls -ld`.

Several pre-defined formats are available via a mnemonic name in dict `statFormats`.

Items that don't have %-codes in normal `stats` can be gotten using similar
syntax, but replacing the final single-letter code (such as 'm' for modification
time), by `{name}`, where name is any of identifiers specified at
(for example) [https://docs.python.org/3/library/stat.html] (such as UF_HIDDEN
and many others). [not yet implemented]

==Additions==

This package also provide a few generally-useful methods, such as:

* PowerStat.StatItem.getFlag(s) -- given either a path or an os.stat_result,
return the flag character like "ls -F" appends to file names ("/" for directories, etc.).

==Formats==

For the most part, the format specifications here follow those of `stat`.
They can be placed into a format-definition string by prefixing
them with "%", but have a load of syntax, mostly optional:

The first several fields of a format item are very similar to those of `sprintf` or
Python `format()` [https://docs.python.org/3.9/library/string.html#formatspec].

* Optional flags: Any of all of [#+-0] for affect leading zeros, signs, left-alignment, etc.
    #  Prefixes octal with '0o', hex with '0x'
    +  Always show sign
    -  Left-align (vs. '<' in Python)
    0  Left-pad with 0 instead of space
       (space) -- Puts a space in the sign columns ('+' overrides ' ')

* (Python adds ',' and '_' to manage thousands-separator in integers.
May also want a modifier to magnitude suffixes, like `-H` for many commands.

* size (digits) for minimum field width

* precision ("." + digits). For strings (S), this truncates to that width.

* fmtCode
    D  decimal
    O  octal
    U  unsigned decimal
    X  hex
    F  float
    S  string

For some fields, like 'u' for user, the 'S' form is a name, and the D form is the id.
S for dates uses `strftime` formats (see --timeFormat); without S, dates are
epoch seconds (F with a precision gives fractional seconds).

Python also has 'b' for binary, 'c' for char conversion of an int, 'x' vs. 'X' to
control the case of [A-F], and 'n' to insert number separators. Also, they're
lower case except for 'X'. For floats, [eEfFgGn%] are added.

* sub [HML] only applies to p (permissions), d (device a file is on),
r (device number for specials), and T (file type like `ls -F`). `sub` selects the
"High", "Middle", or "Low" aspect:
    p  H: file type (as a char with S, e.g. '-' or 'd'; else mode >> 12)
       M: with S, user rwx; else the setuid/setgid/sticky bits
       L: with S, group and other rwx; else mode & 0o777
       (so "%SHp%SMp%SLp" gives the same as "%Sp", like `ls -l`)
    d, r  H: major device number; L: minor device number
    T  H: long descriptive name ("Directory"); otherwise the `ls -F` char

* datum -- the actual data item being rendered:
    d  device       device (for files)
    i  inode        inode
    p  perm         type and permissions
    l  nlinks       number of hard links
    u  user         user (use fmtCode to pick number vs. name)
    g  group        group (use fmtCode to pick number vs. name)
    r  device       number (for specials)
    a  atime        access time (times have special format controls)
    m  mtime        modification time
    c  ctime        inode status-change time (NOT creation time; see B)
    B  btime        inode birth time (not available on all platforms)
    z  bytes        size in bytes
    b  blocks       size in blocks
    k  pblock       preferred block size
    f  flags        flags, like `ls -lTdo`
    v  igen         inode generation
    N  name         full name
    R  path         absolute path
    T  type         type (as in `ls -F`)
    Y  target       symlink target (with explicit S, prefixed by ' -> ')
    Z  ???          ('major,minor' for character or block special files, otherwise size)

Added items:
    x  extension    file extension (not including the '.')  [not yet implemented]
                    base name without extension

??? The preceding fields also get synonyms? space sep inside the ()?


You can also use, for any of these, the mnemonic name shown above, instead of just
a single letter. [not yet implemented]

For example, instead of

    stat -f "%Sp %l %Su %Sg %z %Sm %N"

you could say something like:

    stat -f "%(S perm) %(nlinks) %(S user) %(S group) %(bytes) %(S mtime) %(name)"

==Examples==

* %Su gets the user name as a string.


=Related Commands=

*nix `stat`, `lstat`, `strftime`.

*nix `stat` has a "-r" ("raw") option, with output like:
    16777221 1152921500312764962 0120755 1 0 0 0 11 1577865600
        1577865600 1577865600 1577865600 4096 0 557056 [path]

This option is also available here. `man stat` (at least on MacOS) does not explain
the format. It is all decimal fields except for the third field, which is octal
(as usual for permissions bits). The fields in order are (per the BSD source,
`"%d %i %#p %l %u %g %r %z %a %m %c %B %k %b %f"`):

        st.st_dev
        st.st_ino
        st.st_mode
        st.st_nlink
        st.st_uid
        st.st_gid
        st.st_rdev
        st.st_size
        st.st_atime
        st.st_mtime
        st.st_ctime
        st.st_birthtime
        st.st_blksize
        st.st_blocks
        st.st_flags
        path

Other fields may exist on various OSes, for example:
        st.st_atime_ns
        st.st_mtime_ns
        st.st_ctime_ns
        st.st_gen
        st.st_fstype
        st.st_rsize
        st.st_creator
        st.st_type


=To Do=

* Get defailt output format into sync with `stat` command.
* Add `-l' to output like `ls -lT` (like stat).
* Sync up with rest of `stat` options: -F -q -r -s.
* Named datums, %{name}, and the 'x' extension datum.
* Birth time on Linux (would need statx(2), e.g. via ctypes).


=Known bugs and Limitations=

Unfinished.

Does not catch and report %-codes that violate the syntax rules. They're just
left in the output as literal text.

Birth time (B, and in -r and -x) is unavailable where Python's `os.stat_result`
lacks `st_birthtime` (notably Linux); it shows as '-' (or 0 in -r).

`%Sd` gives the device number, not the device name.

Finish `--oFormat`.


=History=

* 2020-11-23: Written by Steven J. DeRose.
* 2021-06-03: More work on parsing/mapping `stat`-style format specs.
* 2021-08-31: Add --namedStatFormats.
* 2021-09-15: Fix bug calculating format() %-strings when fmtCode omitted.
* 2021-12-13: Add -n, -x like `stat`, --human; placeholders for some more.
* 2026-12-04: Fixes by Claude (Anthropic), at SJD's request: time formatting
(strftime needs a struct_time; S on times now works); permission bits and
mode masks (the "high bits" were just S_IFMT); flag regex (accidental range)
and multi-digit widths; major/minor via os.major/os.minor; -r field order
(rdev, flags); st_birthtime fallback where missing; lstat by default, plus -L;
implement b k v f N R T Y Z; fix the predefined formats; usable as a library
without the command-line `args`; -x splits device number and adds Birth.
Drop dead munge().

==Rights=

Copyright 2020-11-23 by Steven J. DeRose. This work is licensed under a
Creative Commons Attribution-Share-alike 3.0 unported license.
See [http://creativecommons.org/licenses/by-sa/3.0/ for more information].

For the most recent version, see [http://www.derose.net/steve/utilities]
or [https://github.com/sderose].


=Options=
"""


###############################################################################
#
args = None

def log(lvl:int, msg:str) -> None:
    if (args): verbose = args.verbose
    else: verbose = 0
    if (verbose >= lvl): sys.stderr.write(msg + "\n")
def warning0(msg:str) -> None: log(0, msg)
def warning1(msg:str) -> None: log(1, msg)
def warning2(msg:str) -> None: log(2, msg)
def fatal(msg:str) -> None: log(0, msg); sys.exit()


###############################################################################
# Provide some useful pre-defined formats
#
# *** Where are these from? `ls'?
#
#    -@    Display extended attribute keys and sizes in long (-l) output.
#    -e    Print the Access Control List (ACL) associated with the file, if present.
#    -g    Display the group name in the long (-l) format output (no owner name).
#    -h    When used with the -l option, use unit suffixes
#    -i    For each file, print the file's file serial number (inode number).
#    -k    If the -s option is specified, print the file size allocation in kilobytes, not blocks.
#    -l    (``ell''.)  List in long format.
#    -n    Display user and group IDs numerically in a long (-l) output.
#    -O    Include the file flags in a long (-l) output.
#    -o    List in long format, but omit the group id.
#    -s    Display the number of 512-byte blocks used by each file.
#
# Times:
#    -c    Use time when file status was last changed for (-t) or (-l).
#    -T    With -l , display complete time information for the file,
#          including month, day, hour, minute, second, and year.
#    -u    Use time of last access, instead of last modification of the file.
#    -U    Use time of file creation, instead of last modification.
#
# Special chars:
#    -B    Force printing of non-printable characters in file names
#          as \\xxx, where xxx is the numeric value of the character in octal.
#    -b    As -B, but use C escape codes whenever possible.
#    -q    Print non-graphic characters in file names as `?'; default for tty.
#    -v    Raw print non-graphic characters; default when output for non-tty.
#    -w    Raw print non-printable characters. Default when output for non-tty.
#
# Flags:
#    -F    Display (`/') after each directory, (`*') for
#          executable, (`@') for symlink, (`=') for socket,
#          (`%') for whiteout, and (`|') for FIFO.
#    -p    Write a slash (`/') after each filename if that file is a directory.
#    -%    Distinguish dataless files and directories with a '%' character.
#
# ******* The mnemonics used below are based on `ls` options (q.v).
#
permBits = "%SHp%SMp%SLp"  # Same as "%Sp"
statFormats:Dict[str, str] = {
        # 0----+----1----+----2----+----3----+----4----+----5----+----6----+
    "ls_l":    permBits + " %2l %-8Su %-8Sg %8z %Sm %N%SY",
        # -rwxr-xr-x  1 sderose  staff     21K 2021-07-13T13:35:00 EDT BlockFormatter.py
    "ls_g":    permBits + " %2l %-8Sg %8z %Sm %N%SY",
        # -rwxr-xr-x  1 staff        21K 2021-07-13T13:35:00 EDT BlockFormatter.py
    "ls":      "%N",
        # BlockFormatter.py
    "ls_F":    "%N%T",
        # BlockFormatter.py*
}

###############################################################################
# More semantically useful types for data
#
class Epoch(float):
    pass

class Unsigned(int):
    pass


###############################################################################
#
class StatItem:
    """Store the parsed fields of one %-spec, and format on request.
    @param mat: An entire regex match object, whose content is one %-code.
    The regex puts the various (mostly optional) parts in named captures.

    Also track where in the input string the field-spec was found, so we can
    replace them correctly later.
        flag    [-#+0 ]                # sign, padding, justify,...
        siz     \\d+                   # columns
        prc     \\.\\d+                # precision
        fmtCode [DOUXFS]               # dec, oct, udec, hex, float, str
        subCode [HLM]                  # which part for pdrT
        datum   [BNRTYZabcdfgiklmpruvz] # what actual data item
    There are also specials like %[nt%@].
    """

    # Map each datum (see `stat`) to its default fmtCode and the type of its value.
    defaultFmtCodes = {
        # The first few are not in struct stat:
        #code:  ( fmtCode, datumType )
        "N": ( "S", str ),       # The name of the file.
        "R": ( "S", str ),       # The absolute path of the file.
        "T": ( "S", str ),       # Flag as in ls -F, or more if 'H' given.
        "Y": ( "S", str ),       # The target of a symbolic link.
        "Z": ( "S", str ),       # ``major,minor'' from rdev for special else size
        "B": ( "D", Epoch ),     # inode birth time
        "a": ( "D", Epoch ),     # access time
        "b": ( "D", Unsigned ),  # Number of blocks allocated for file.
        "c": ( "D", Epoch ),     # inode status-change time (not creation!)
        "d": ( "D", Unsigned ),  # Device upon which file resides.
        "f": ( "D", Unsigned ),  # User defined flags for file.
        "g": ( "D", Unsigned ),  # Group ID of file's owner.
        "i": ( "D", Unsigned ),  # file's inode number.
        "k": ( "D", Unsigned ),  # Optimal file system I/O operation block size.
        "l": ( "D", Unsigned ),  # Number of hard links to file.
        "m": ( "D", Epoch ),     # mod time
        "p": ( "O", Unsigned ),  # File type and permissions.
        "r": ( "D", Unsigned ),  # Device number for special files.
        "u": ( "D", Unsigned ),  # User id of file's owner
        "v": ( "D", Unsigned ),  # Inode generation number.
        "z": ( "D", Unsigned ),  # The size of file in bytes.
    }

    # Map our fmtCodes to Python %-conversions
    pyConversions = { "D":"d", "O":"o", "U":"d", "X":"x", "F":"f", "S":"s" }

    escapes = { "n":"\n", "t":"\t", "%":"%", "@":"@" }

    warnedNoBirth = False  # Only warn once about missing st_birthtime

    @staticmethod
    def getItemRegex():
        """Set up regex to parse a single %... item spec from the format string.
        This captures all the parts into named capture buffers.
        """
        flag    = r'(?P<flag>[-#+0 ])?'         # sign, padding, justify,...
        siz     = r'(?P<siz>\d+)?'
        prc     = r'(?P<prc>\.\d+)?'
        fmtCode = r'(?P<fmtCode>[DOUXFS])?'     # dec, oct, udec, hex, float, str
        sub     = r'(?P<sub>[HLM])?'            # which part for pdrT
        datum   = r'(?P<datum>[BNRTYZabcdfgiklmpruvz])'

        # Consistency check
        datumsInTable = "".join(sorted(StatItem.defaultFmtCodes.keys()))
        if (not datum.endswith(datumsInTable+'])')):
            fatal("datum regex '%s'\n   does not match keys [%s]" %
                (datum, datumsInTable))

        # datum += r'|{<?P<datumName>\w+)'
        itemExpr = '%' + flag + siz + prc + fmtCode + sub + datum + "|%(?P<esc>[nt%@])"
        return re.compile(itemExpr)

    def __init__(self, mat:re.Match):
        assert isinstance(mat, re.Match)
        self.mat         = mat  # Should go away?
        self.pctString   = mat.group(0)
        self.startOffset = mat.start(0)
        self.endOffset   = mat.end(0)
        self.esc         = mat.group('esc') or ''
        self.flag        = mat.group('flag') or ''     # [-#+0 ]?
        self.siz         = self.intCap(mat, 'siz')     # min field width
        self.prc         = mat.group('prc') or ''      # .precision
        self.fmtCode     = mat.group('fmtCode') or ''  # [DOUXFS]?
        self.explicitFmt = bool(self.fmtCode)
        self.subCode     = mat.group('sub') or ''      # [HML]?
        self.datum       = mat.group('datum') or ''    # field specifier char
        self.typ         = None                        # per defaultFmtCodes
        self.sprintfCode = ''

        if (self.esc): return

        dft, self.typ = self.defaultFmtCodes[self.datum]
        if (not self.fmtCode): self.fmtCode = dft
        self.sprintfCode = ("%" + self.flag
            + (str(self.siz) if self.siz else '')
            + self.prc + self.pyConversions[self.fmtCode])
        warning2("Created format item: '%s'\n%s" % (self.sprintfCode, self.tostring()))

    def tostring(self) -> str:
        buf = "From '%s':\n" % (self.pctString or "-none-")
        for k in [ 'esc', 'flag', 'siz', 'prc', 'fmtCode', 'sub', 'datum' ]:
            buf += "      %-8s = '%s'\n" % (k, self.mat.group(k) or "-none-")
        buf += "    Derived format() code: '%s'." % (self.sprintfCode)
        return buf

    @staticmethod
    def intCap(mat:re.Match, captureName:str, default:int=0) -> int:
        """Retrieve the named capture group from the match object, but cast to int.
        If it's not there, return the default.
        """
        try:
            return int(mat.group(captureName))
        except ValueError:
            return int(default)
        except TypeError:
            return int(default)

    def padString(self, s:str) -> str:
        """Apply just the width and left-justification to a string, for cases
        where the value is a string but the format asked for a number.
        """
        code = ("%" + ("-" if "-" in self.flag else "")
            + (str(self.siz) if self.siz else "") + "s")
        return code % (s)

    def formatItem(self, st:os.stat_result, path:str='', theTimeFormat:str=None) -> str:
        """This gets the raw datum given its code and subcode, and then formats
        it as requested.
        This may raise ValueError, as for a bad sprintfCode.
        """
        if (self.esc): return self.escapes[self.esc]
        val = self.getDatumValue(st, path)
        if (val is None):                       # Not available on this platform
            return self.padString('-')
        if (self.fmtCode == 'S'):
            if (self.typ == Epoch): val = self.formatTime(val, theTimeFormat)
            elif (self.datum == 'u'): val = self.readableUserId(val)
            elif (self.datum == 'g'): val = self.readableGroupId(val)
            return self.sprintfCode % (str(val))
        if (isinstance(val, str)):              # e.g. %DT
            return self.padString(val)
        if (self.fmtCode != 'F'): val = int(val)
        return self.sprintfCode % (val)

    def getDatumValue(self, st:os.stat_result, path:str='') -> Any:
        """This gets the raw datum in raw form, given its code and subcode.
        Returns None if the datum is not available on this platform.
        """
        d = self.datum
        sub = self.subCode
        asStr = (self.fmtCode == 'S')
        if (sub and d not in 'pdrT'): raise ValueError(
            "Sub-field '%s' not allowed with datum '%s'." % (sub, d))

        # Cases that use 'sub' code
        if (d == 'p'):                          # type and perm
            return self.doPermissionBits(st.st_mode, sub, asStr)

        if (d in 'dr'):                         # device, or device # for specials
            # TODO: if (asStr) and d=='d': actual device name
            dev = st.st_dev if (d == 'd') else st.st_rdev
            if (sub == 'H'): return os.major(dev)
            if (sub == 'L'): return os.minor(dev)
            if (sub == ''):  return dev
            raise ValueError("Unrecognized %s subCode '%s'." % (d, sub))

        if (d == 'T'):                          # file type like ls -F
            return self.getFlag(st, shortName=(sub != 'H'))

        # Datetimes (returned as epoch times)
        if (d == 'a'): return st.st_atime
        if (d == 'm'): return st.st_mtime
        if (d == 'c'): return st.st_ctime       # status change, not creation
        if (d == 'B'):
            bt = getattr(st, 'st_birthtime', None)
            if (bt is None and not StatItem.warnedNoBirth):
                StatItem.warnedNoBirth = True
                warning0("Birth time (B) not available on this platform/Python; showing '-'.")
            return bt

        # Numerics
        if (d == 'i'): return st.st_ino
        if (d == 'l'): return st.st_nlink
        if (d == 'u'): return st.st_uid
        if (d == 'g'): return st.st_gid
        if (d == 'z'): return st.st_size
        if (d == 'b'): return getattr(st, 'st_blocks', None)
        if (d == 'k'): return getattr(st, 'st_blksize', None)
        if (d == 'v'): return getattr(st, 'st_gen', None)
        if (d == 'f'): return getattr(st, 'st_flags', None)

        # Not actually from 'stat' struct, but in stat(1)
        if (d == 'N'): return path
        if (d == 'R'): return os.path.realpath(path) if (path) else None
        if (d == 'Y'):
            if (not path or not stat.S_ISLNK(st.st_mode)): return ''
            tgt = os.readlink(path)
            return (' -> ' + tgt) if (self.explicitFmt and asStr) else tgt
        if (d == 'Z'):
            if (stat.S_ISBLK(st.st_mode) or stat.S_ISCHR(st.st_mode)):
                return "%d,%d" % (os.major(st.st_rdev), os.minor(st.st_rdev))
            return str(st.st_size)

        raise ValueError("Unrecognized datum code '%s'." % (d))

    @staticmethod
    def getFlag(st:Union[os.stat_result, str], shortName:bool=True) -> str:
        """Return the same single character file type flag that "ls -F" would,
        to append/suffix to this item. With shortName=False, return a
        descriptive name instead (as `stat %HT` does).
        A path is lstat'ed, so symlinks are reported as such.
        """
        if (isinstance(st, str)):
            st = os.lstat(st)
        mode = st.st_mode
        if (not shortName): return StatItem.readableFileType(mode)
        if (stat.S_ISDIR(mode)):  return "/"
        if (stat.S_ISLNK(mode)):  return "@"
        if (stat.S_ISSOCK(mode)): return "="
        if (stat.S_ISFIFO(mode)): return "|"
        if (stat.S_ISWHT(mode)):  return "%"
        if (stat.S_ISREG(mode) and (mode & 0o111)): return "*"  # any x bit, like ls
        return ""

    @staticmethod
    def doPermissionBits(mode:int, subCode:str, asStr:bool):
        """Return the requested part of the mode, following BSD `stat`:
            H: file type; M: user rwx (S) or setuid/setgid/sticky bits (numeric);
            L: group+other rwx (S) or mode & 0o777 (numeric); none: whole thing.
        """
        if (asStr):
            s = stat.filemode(mode)             # e.g. '-rwxr-xr-x'
            parts = { 'H': s[0], 'M': s[1:4], 'L': s[4:10], '': s }
        else:
            parts = { 'H': (mode >> 12) & 0o17, 'M': (mode >> 9) & 0o7,
                      'L': mode & 0o777, '': mode }
        if (subCode not in parts): raise ValueError(
            "Unrecognized p subCode '%s'." % (subCode))
        return parts[subCode]

    @staticmethod
    def readableFileSize(n:int) -> str:
        """Make a readable size like many -H options (or here, --human).
        """
        suffixes = " KMGTP"
        if (n < 1000): return "%d" % (n)
        rank = min(int(math.log(n, 1000)), len(suffixes) - 1)
        scaled = n/(1000**rank)
        return "%6.2f%s" % (scaled, suffixes[rank])

    @staticmethod
    def readableFileType(mode:int, st:os.stat_result=None) -> str:
        """Generate a keyword for the kind of thing.
        """
        if (stat.S_ISBLK(mode)):  return "Block special"
        if (stat.S_ISCHR(mode)):  return "Character special"
        if (stat.S_ISDIR(mode)):  return "Directory"
        if (stat.S_ISDOOR(mode)): return "Door"
        if (stat.S_ISFIFO(mode)): return "FIFO"
        if (stat.S_ISLNK(mode)):  return "Symlink"
        if (stat.S_ISPORT(mode)): return "Port"
        if (stat.S_ISSOCK(mode)): return "Socket"
        if (stat.S_ISWHT(mode)):  return "Whiteout"
        if (stat.S_ISREG(mode)):  return "Regular file"
        raise ValueError("Could not identify file type from mode 0o%o." % (mode))

    @staticmethod
    def readableUserId(uid:int) -> str:
        """Numeric to string user id (or the number, if there's no such user).
        """
        try:
            return pwd.getpwuid(uid).pw_name
        except KeyError:
            return str(uid)

    @staticmethod
    def readableGroupId(gid:int) -> str:
        """Numeric to string group id (or the number, if there's no such group).
        """
        try:
            return grp.getgrgid(gid).gr_name
        except KeyError:
            return str(gid)

    @staticmethod
    def formatTime(epochTime:float, f:str=None) -> str:
        if (f is None): f = "%a, %d %b %Y %H:%M:%S %Z"
        return time.strftime(f, time.localtime(epochTime))

    @staticmethod
    def epochTimeToAsctime(epochTime:float, local:bool=True) -> str:
        if (local): structTime = time.localtime(epochTime)
        else: structTime = time.gmtime(epochTime)
        return time.asctime(structTime)


###############################################################################
#
class PowerStat:
    """Extract and format info much like 'stat'.
    A format item is like:
        % flag? space? size? prec? fmtCode? sub? datum

    There's a lot in stat that still isn't accessible this way. Perhaps
    Add datum field like {statName}', to just use any name python stat knows?
    (see https://docs.python.org/3/library/stat.html)
    """

    def __init__(self, statFormat:str=None, timeFormat:str=None,
        followLinks:bool=False):
        """Parse a `stat -f` argument into an array of literals and %-items.
        @param followLinks: If True, use stat() (like `stat -L`), not lstat().
        """
        if (statFormat is None): statFormat = statFormats["ls_l"]
        self.itemExpr = StatItem.getItemRegex()
        self.statFormat = statFormat
        self.followLinks = followLinks
        self.theItems = []  # A mix of StatItems and literal strs
        lastEnd = 0
        for mat in re.finditer(self.itemExpr, statFormat):
            if (not mat.group('datum') and not mat.group('esc')):
                fatal("Could not parse format item '%s' after column %d." %
                    (statFormat, lastEnd))
            if (mat.start() > lastEnd):  # Save inter-item literal text
                self.theItems.append(statFormat[lastEnd:mat.start()])
            # We save the entire match object, with named captures:
            self.theItems.append(StatItem(mat))
            lastEnd = mat.end()
        if (len(statFormat) > lastEnd):
            self.theItems.append(statFormat[lastEnd:])

        if (timeFormat is None):
            self.timeFormat ="%a %b %d %H:%M:%S %Z %Y"   # asctime
        elif (timeFormat == 'ISO8601'):
            self.timeFormat ="%Y-%m-%dT%H:%M:%S%z"       # ISO 8601
        else:
            self.timeFormat = timeFormat

    def format(self, path:str) -> str:
        st = os.stat(path) if (self.followLinks) else os.lstat(path)
        return self.formatStat(st, path)

    def formatStat(self, st:os.stat_result, path:str='') -> str:
        """Format an already-obtained stat result. `path` is needed for
        N, R, and Y.
        """
        buf = ''
        for i, thisItem in enumerate(self.theItems):
            if (isinstance(thisItem, str)):
                buf += thisItem
            elif (isinstance(thisItem, StatItem)):
                try:
                    buf += thisItem.formatItem(st, path, theTimeFormat=self.timeFormat)
                except ValueError as e:
                    fatal("format error, derived sprintf code '%s':\n    %s\n%s" %
                        (thisItem.sprintfCode, thisItem.tostring(), e))
            else:
                assert False, "theItems[%d] is of type %s." % (i, type(thisItem))
        return buf

    @staticmethod
    def getDatumValueByName(st:os.stat_result, datumName:str):
        return getattr(st, datumName, None)


linuxFormat = """  File: "%s"
  Size: %-12s         FileType: %s
  Mode: (%04o/%10s)         Uid: (%5d/ %s)  Gid: (%5d/ %s)
Device: %s   Inode: %-10d Links: %d
Access: %s
Modify: %s
Change: %s"""

def getLinuxFormat(path:str, st:os.stat_result, human:bool=False) -> str:
    md = st.st_mode
    if (human): sizeStr = StatItem.readableFileSize(st.st_size)
    else: sizeStr = "%s" % (st.st_size)

    buf = linuxFormat % (
        path,
        sizeStr, StatItem.readableFileType(md),
        stat.S_IMODE(md), stat.filemode(md),
        st.st_uid, StatItem.readableUserId(st.st_uid),
        st.st_gid, StatItem.readableGroupId(st.st_gid),
        "%d,%d" % (os.major(st.st_dev), os.minor(st.st_dev)),
        st.st_ino, st.st_nlink,
        StatItem.epochTimeToAsctime(st.st_atime),
        StatItem.epochTimeToAsctime(st.st_mtime),
        StatItem.epochTimeToAsctime(st.st_ctime)
    )
    birth = getattr(st, 'st_birthtime', None)
    if (birth is not None):
        buf += "\n Birth: %s" % (StatItem.epochTimeToAsctime(birth))
    return buf

def getRawFormat(path:str, st:os.stat_result) -> str:
    """Like BSD `stat -r`: space-separated decimal fields, but octal mode.
    """
    fields = [
        st.st_dev,
        st.st_ino,
        "0%o" % (st.st_mode),
        st.st_nlink,
        st.st_uid,
        st.st_gid,
        st.st_rdev,
        st.st_size,
        int(st.st_atime),     # Also st_atime_ns, etc?
        int(st.st_mtime),
        int(st.st_ctime),
        int(getattr(st, 'st_birthtime', 0)),  # FreeBSD, Mac, Windows; not Linux
        st.st_blksize,
        st.st_blocks,
        getattr(st, 'st_flags', 0),           # BSD/Mac
        #st.st_gen,           # FreeBSD?
        #st.st_fstype,        # Solaris
        #st.st_rsize,         # Mac
        #st.st_creator,       # Mac
        #st.st_type,          # Mac
        path
    ]
    return " ".join(str(x) for x in fields)

###############################################################################
# Main
#
if __name__ == "__main__":
    # Default formats
    statFormat0 = statFormats["ls_l"]
    timeFormat0 = "%Y-%m-%dT%H:%M:%S %Z"
    import argparse
    def processOptions():
        try:
            from BlockFormatter import BlockFormatter
            parser = argparse.ArgumentParser(
                description=descr, formatter_class=BlockFormatter)
        except ImportError:
            parser = argparse.ArgumentParser(description=descr)

        parser.add_argument(
            "--color",  # Don't default. See below.
            help='Colorize the output.')
        # "flags", "-f", action="store_true",
        parser.add_argument(
            "--dereference", "-L", action="store_true",
            help='For symlinks, report on the target (stat), not the link (lstat).')
        parser.add_argument(
            "--oformat", "--output-format", type=str,
            choices = [ "plain", "html", "xsv", "csv", "tsv" ],
            default="plain",
            help='Record/field syntax for output.')
        parser.add_argument(
            "--human", "-H", action="store_true",
            help='Show file size in human-readable form (KMGTP suffixes).')
        # "ls-format", "-l", action="store_true",
        parser.add_argument(
            "--namedStatFormat", "--named-stat-format", type=str, default=None,
            choices=statFormats.keys(),
            help='Use a predefined stat formats, instead of --statFormat.')
        parser.add_argument(
            "--no-newline", "-n", action="store_true",
            help='No newline to appear at the end of each piece of output.')
        parser.add_argument(
            "--quiet", "-q", action="store_true",
            help='Suppress most messages.')
        parser.add_argument(
            "--raw", "-r", action="store_true",
            help="Display raw information, as decimal int fields.")
        parser.add_argument(
            "--statFormat", "--stat-format", "-s", type=str, default=statFormat0,
            help='stat-like percent-codes to determine output format.')
        # "", "-s", action="store_true",
        parser.add_argument(
            "--timeFormat", "--time-format", "-t", type=str, default=timeFormat0,
            help='strftime-like percent-codes to determine time output format.')
        parser.add_argument(
            "--verbose", "-v", action="count", default=0,
            help='Add more messages (repeatable).')
        parser.add_argument(
            "--version", action="version", version=__version__,
            help='Display version information, then exit.')
        parser.add_argument(
            "-x", action="store_true",
            help="Output a more readable, but old, Linux-y format.")

        parser.add_argument(
            'files', type=str,
            nargs=argparse.REMAINDER,
            help='Path(s) to input file(s)')

        args0 = parser.parse_args()
        if (args0.color is None):
            args0.color = ("CLI_COLOR" in os.environ and sys.stderr.isatty())
        #lg.setColors(args0.color)
        #if (args0.verbose): lg.setVerbose(args0.verbose)
        if (args0.namedStatFormat):
            args0.statFormat = statFormats[args0.namedStatFormat]

        return(args0)

    ###########################################################################
    #
    args = processOptions()
    ender = "" if (args.no_newline) else "\n"

    warning1("Stat format spec is: '%s'" % (args.statFormat))
    ps = PowerStat(args.statFormat, args.timeFormat, followLinks=args.dereference)

    if (len(args.files) == 0):
        warning0("stat.py: No files specified....")
        sys.exit()
    for f0 in args.files:
        try:
            st0 = os.stat(f0) if (args.dereference) else os.lstat(f0)
        except OSError as e0:
            sys.stderr.write("Error statting '%s':\n    %s\n" % (f0, e0))
            continue

        if (args.x):
            buf0 = getLinuxFormat(f0, st0, human=args.human)
        elif (args.raw):
            buf0 = getRawFormat(f0, st0)
        else:
            buf0 = ps.formatStat(st0, f0)
        print(buf0, end=ender)
        # Bits above S_IFMT|07777 would be truly unexpected:
        if (st0.st_mode & ~0o177777 and not args.quiet):
            warning0("    *** mode has unexpected high bit(s): 0o%o ***" % (st0.st_mode))
