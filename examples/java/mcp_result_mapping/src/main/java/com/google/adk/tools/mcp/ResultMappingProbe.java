// Author: Sandeep Belgavi. Original probe; not part of ADK.
//
// This class sits in ADK's package only so that it can call the package-visible static helper
// AbstractMcpTool.wrapCallResult, which every ADK Java 1.14.0 MCP tool uses to turn a CallToolResult
// into the function response the model receives. Do not copy this package trick into application code.
//
// For each synthetic result it prints three lines:
//   default    what google-adk 1.14.0 sends the model (the real ADK helper, called directly)
//   full       the whole result as MCP JSON, computed with the same MCP SDK call that the
//              CallToolResultMapper.fullResult() mapper in google/adk-java commit 4dfe0b5 (8 November 2026,
//              unreleased in 1.14.0) uses; this line is a re-creation, not ADK code
//   reshaped   what an after-tool step that keeps structuredContent when present would pass on
package com.google.adk.tools.mcp;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.google.adk.JsonBaseModel;
import io.modelcontextprotocol.json.McpJsonDefaults;
import io.modelcontextprotocol.json.TypeRef;
import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.ImageContent;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public final class ResultMappingProbe {
  private static final String TOOL = "find_orders";
  // A 1x1 transparent PNG, base64. Synthetic.
  private static final String PNG =
      "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=";

  public static void main(String[] args) throws Exception {
    ObjectMapper adkMapper = JsonBaseModel.getMapper();
    ObjectMapper printer = new ObjectMapper().configure(SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS, true);
    Map<String, Object> orders =
        Map.of(
            "orders",
            List.of(
                Map.of("id", "ORD-1042", "status", "shipped", "items", 2),
                Map.of("id", "ORD-1043", "status", "packed", "items", 1)));
    String ordersJson = printer.writeValueAsString(orders);

    Map<String, CallToolResult> cases = new LinkedHashMap<>();
    cases.put("json_text_and_structured", CallToolResult.builder().addTextContent(ordersJson).structuredContent(orders).build());
    cases.put("summary_text_and_structured", CallToolResult.builder().addTextContent("Found 2 orders for Geetha.").structuredContent(orders).build());
    cases.put("structured_only", CallToolResult.builder().content(List.of()).structuredContent(orders).build());
    cases.put("json_array_text", CallToolResult.builder().addTextContent("[\"ORD-1042\",\"ORD-1043\"]").build());
    cases.put("image_and_text", CallToolResult.builder().addContent(new ImageContent(null, PNG, "image/png")).addTextContent("Cover of the book on order ORD-1042.").build());
    cases.put("image_only", CallToolResult.builder().addContent(new ImageContent(null, PNG, "image/png")).build());
    cases.put("error_two_texts", CallToolResult.builder().isError(true).addTextContent("Order ORD-9999 not found.").addTextContent("Known orders for this customer: ORD-1042, ORD-1043.").build());

    System.out.println("adk_version 1.14.0");
    for (Map.Entry<String, CallToolResult> e : cases.entrySet()) {
      CallToolResult result = e.getValue();
      Map<String, Object> standard = AbstractMcpTool.wrapCallResult(adkMapper, TOOL, result);
      Map<String, Object> full = McpJsonDefaults.getMapper().convertValue(result, new TypeRef<Map<String, Object>>() {});
      Map<String, Object> reshaped = full.containsKey("structuredContent")
          ? Map.of("result", full.get("structuredContent"))
          : full;
      System.out.println("case " + e.getKey());
      System.out.println("  default  " + printer.writeValueAsString(new TreeMap<>(standard)));
      System.out.println("  full     " + printer.writeValueAsString(new TreeMap<>(full)));
      System.out.println("  reshaped " + printer.writeValueAsString(reshaped));
      System.out.println("  chars    default=" + printer.writeValueAsString(standard).length()
          + " full=" + printer.writeValueAsString(full).length()
          + " reshaped=" + printer.writeValueAsString(reshaped).length());
    }
  }

  private ResultMappingProbe() {}
}
