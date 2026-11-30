# A HashMap Entry You Can See but Cannot Get: Mutating a Key After Insertion

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A HashMap Entry You Can See but Cannot Get: Mutating a Key After Insertion* (https://aicassindra.com/blogs/java/java_hashmap_mutable_key_lost_entry.html).

`src/MutableKeyProbe.java` changes a key after inserting it into a `HashMap`, a `HashSet` and a `TreeMap`, uses a record with a mutable list component and one with `List.copyOf`, and shows the remove-mutate-put fix. It counts entries that iteration shows but a lookup with their own key does not return. `run.sh` compiles it with `--release 17`, runs it and compares the output with the recording.

## Prerequisites

JDK 17 or newer (javac and java on the PATH) and a POSIX shell. The recording was made on JDK 23.0.2 on Windows 11 (Git Bash). No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23.txt`: after the mutation `get` and `containsKey` fail for the same instance and for new keys with old or new values, the map still has size 1 and `remove` does nothing; a second `put` makes two entries with the same key object; a `HashSet` holds two equal elements; a `TreeMap` iterates out of order and loses order 30; the record with a mutable list loses its entry; the copied record and remove-mutate-put leave nothing unreachable.

## Limitations

Which lookups fail depends on hash values and tree shape; this is one set of synthetic keys. The behaviour does not depend on the operating system. All data is synthetic. Views are my own and do not represent any employer, past or present.
