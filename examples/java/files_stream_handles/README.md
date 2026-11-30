# Files.lines, list and walk Keep the File Open Until You Close the Stream

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Files.lines, list and walk Keep the File Open Until You Close the Stream* (https://aicassindra.com/blogs/java/java_files_lines_stream_open_handle.html).

`src/FilesHandleProbe.java` reads and lists synthetic files with `Files.lines`, `Files.list`, `Files.walk` and `Files.readAllLines`, with and without try-with-resources and with an exception in the pipeline, and tries to delete each file or directory afterwards. `src/HandleCountProbe.java` counts this process's Windows handles while 2,000 streams are closed, left unclosed and unreachable, or left unclosed and referenced.

## Prerequisites

JDK 17 or newer (javac and java on the PATH) and a POSIX shell. Recorded on JDK 23.0.2 on Windows 11 (Git Bash). The handle probe asks PowerShell for the handle count, so it runs on Windows only. No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23-windows11.txt`: on Windows every delete succeeded, including those with an unclosed stream, so deletion is not a reliable symptom. Handle counts: closed streams +5, 2,000 unclosed unreachable `Files.lines` +422, 2,000 unclosed referenced `Files.list` +1,998, `System.gc()` -417, closing the `Files.list` streams -1,997. The probe checks the pattern, not exact counts.

## Limitations

Deletion behaviour depends on the operating system and file system. Handle counts vary run to run and with GC timing. All data is synthetic. Views are my own and do not represent any employer, past or present.
