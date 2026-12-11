# sealed_switch_matchexception

**Author: Sandeep Belgavi**

Companion to the guide *Sealed Switches and Separate Compilation: Where Java Throws MatchException* on aicassindra.com
(https://aicassindra.com/blogs/java/java_sealed_switch_matchexception.html).

A refund policy is compiled against version 1 of a sealed ReturnReason hierarchy and an enum, then run against version 2, which adds a subtype and a constant. `run.sh` shows what an exhaustive switch, a switch with default and an old-style statement do, and what recompiling reports.

Files: v1/, v2/, enum1/, enum2/, app/, run.sh, test.sh, expected_output.txt.

## Prerequisites

JDK 21 or newer (tested with JDK 23.0.2) and a POSIX shell (Git Bash works on Windows).

## Run

```
sh run.sh
sh test.sh
```

## Expected results

See expected_output.txt: the switch with default sends the new reason to the review queue, the exhaustive switch throws java.lang.MatchException, the enum switch expression throws MatchException (IncompatibleClassChangeError when compiled with --release 17), the old-style statement returns unrouted, and recompiling against version 2 fails with "the switch expression does not cover all possible input values".

## Tests

test.sh checks those four outcomes and prints PASS.

## Limitations

- The app creates the new subtype reflectively so it can stay compiled against version 1.
- Measured on one JDK build only.
