# ADK Java Can Now Keep MCP structuredContent: The Opt-In CallToolResultMapper and What the Model Receives

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Java Can Now Keep MCP structuredContent: The Opt-In CallToolResultMapper and What the Model Receives* (https://aicassindra.com/blogs/adk_java/adk_java_mcp_call_tool_result_mapper.html).

`ResultMappingProbe.java` calls the real ADK Java 1.14.0 helper `AbstractMcpTool.wrapCallResult` on seven synthetic `CallToolResult` values and prints what an MCP tool would send the model. It also prints the whole result in MCP wire format, computed with the same MCP SDK call that `CallToolResultMapper.fullResult()` in google/adk-java commit 4dfe0b5 (8 November 2026, unreleased in 1.14.0) uses, and a reshaped version that keeps only `structuredContent`. The probe sits in ADK's package only to reach that package-visible helper; do not copy that into application code. No agent runs and no model is called.

## Prerequisites

JDK 17 or newer and Maven 3.9 or newer. Maven downloads google-adk 1.14.0 (2 November 2026) and its dependencies, including the MCP Java SDK 2.0.0.

## Commands

From this directory:

```text
mvn -q -B compile exec:java
sh run.sh   # compiles, runs and compares with recorded-adk-1.14.0.txt
```

## Expected output

`recorded-adk-1.14.0.txt` (JDK 23.0.2, Windows 11): JSON text is parsed under `text_output`; a summary sentence plus `structuredContent` sends only the sentence; `structuredContent` alone sends `{}`; a JSON array stays an unparsed string; an image next to text is dropped; an image alone becomes an error carrying the base64 data; an error with two text blocks keeps only the first. The full result of the first case is 308 characters against 123 for the default and 116 reshaped.

## Limitations

The full-result lines re-create the commit's mapper; once a release contains `CallToolResultMapper`, call it directly and compare. All data is synthetic. Views are my own and do not represent any employer, past or present.
