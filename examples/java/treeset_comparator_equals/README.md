# treeset_comparator_equals

**Author: Sandeep Belgavi**

Companion to the guide *Java TreeSet With a Comparator Inconsistent With equals* on aicassindra.com
(https://aicassindra.com/blogs/java/java_treeset_comparator_inconsistent_with_equals.html).

`TreeSetDemo.java` puts five synthetic books, two with the same page count, into sorted collections with a page-count comparator and records what happens: the lost element, `contains` and `remove` matching a different book, `TreeMap.merge`, collectors, asymmetric `Set.equals`, the tie-break fix and an audit that finds comparator and equals disagreements.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: TreeSetDemo.java, TreeSetDemoCheck.java, expected_output.txt, .env.example.

## Prerequisites

JDK 22 or newer (the check uses the multi-file source launcher); recorded with JDK 23.0.2. No build tool and no dependencies.

## Run

```
java TreeSetDemo.java
java TreeSetDemoCheck.java
```

## Expected output

```
hashSetSize = 5
treeSetByPages = [978-0-0002, 978-0-0001, 978-0-0005, 978-0-0004]
containsUnrelatedBookAt320 = true
removeKitchenScience = true
afterRemove = [978-0-0002, 978-0-0005, 978-0-0004]
treeMapStock = [978-0-0002=1, 978-0-0001=2, 978-0-0005=1, 978-0-0004=1]
groupingByKeys = 4
toCollectionSize = 4
hashEqualsTree = false
treeEqualsHash = true
treeSetFixed = [978-0-0002, 978-0-0001, 978-0-0003, 978-0-0005, 978-0-0004]
fixedContainsUnrelated = false
inconsistentPairsByPages = [[978-0-0001, 978-0-0003]]
inconsistentPairsFixed = 0
caseInsensitiveNames = [Geetha, Jenya]
javaVersion = 23.0.2
```

## Tests

Fifteen checks, one per measured behaviour, including the fix and the audit.

## Limitations

- One record type and five books; the audit only finds problems that the sample exercises, so include equal sort keys in it.
- Concurrent sorted collections (ConcurrentSkipListSet) follow the same rule but are not run here.
