# Java XML Parsers and External Entities: What JDK 17 and JDK 23 Resolve by Default and the Settings That Stop It

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Java XML Parsers and External Entities: What JDK 17 and JDK 23 Resolve by Default and the Settings That Stop It* (https://aicassindra.com/blogs/security/java_xml_external_entities_jdk.html).

`src/XxeProbe.java` writes a synthetic secret file, then parses a document whose DOCTYPE declares an external entity pointing at it with DocumentBuilderFactory, SAXParserFactory, XMLInputFactory and TransformerFactory, each with default settings and with the hardening settings. `run.sh` runs it three times: defaults, `-Djdk.xml.dtd.support=deny`, and the JDK `jaxp-strict.properties.template` as `java.xml.config.file`.

## Prerequisites

JDK 17 or newer for the probe (single-file source launcher). The recording was made on JDK 23.0.2; the third configuration needs JDK 23 or newer because the template first ships in JDK 23. No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23.txt` (JDK 23.0.2): with defaults, all four APIs return the file content (LEAKED); FEATURE_SECURE_PROCESSING alone, ACCESS_EXTERNAL_DTD="" and disallow-doctype-decl make DocumentBuilderFactory fail; external-general-entities=false and IS_SUPPORTING_EXTERNAL_ENTITIES=false parse without expanding the entity; `jdk.xml.dtd.support=deny` rejects every DOCTYPE in every API; the strict template rejects the external entity through the JDK catalog in every API except where entity expansion was already switched off.

## Limitations

Recorded on one JDK build only (23.0.2 on Windows); other vendors and versions may differ, so run `run.sh` on yours. The probe uses a local file, never a network URL. All data is synthetic. Views are my own and do not represent any employer, past or present.
