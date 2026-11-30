// Author: Sandeep Belgavi. Original probe: what the JDK's XML APIs do with an external entity.
// Run with: java src/XxeProbe.java   (single-file source launcher, JDK 17 or newer; no dependencies)
// It writes a synthetic "secret" file to a temporary directory, then parses a document whose DOCTYPE
// declares an external entity pointing at that file. LEAKED means the file content reached the result.

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import javax.xml.XMLConstants;
import javax.xml.parsers.*;
import javax.xml.stream.*;
import javax.xml.transform.*;
import javax.xml.transform.stream.*;
import org.w3c.dom.Document;
import org.xml.sax.InputSource;
import org.xml.sax.helpers.DefaultHandler;

public class XxeProbe {
    static String secretMarker = "SYNTHETIC-SECRET-CASE-1042";
    static String xml;

    interface Parse { String run() throws Exception; }

    static void report(String name, Parse p) {
        String outcome;
        try {
            String text = p.run();
            outcome = text.contains(secretMarker) ? "LEAKED" : "parsed, entity not expanded";
        } catch (Exception e) {
            String msg = String.valueOf(e.getMessage()).replaceAll("\\s+", " ");
            if (msg.length() > 90) msg = msg.substring(0, 90) + "...";
            outcome = "rejected: " + e.getClass().getSimpleName() + ": " + msg.replaceAll("file:[^ \"]*", "file:<tmp>");
        }
        System.out.println(name + " | " + outcome);
    }

    static String dom(DocumentBuilderFactory f) throws Exception {
        DocumentBuilder b = f.newDocumentBuilder();
        b.setErrorHandler(new DefaultHandler() {   // throw instead of printing "[Fatal Error]" to stderr
            @Override public void fatalError(org.xml.sax.SAXParseException e) throws org.xml.sax.SAXParseException { throw e; }
        });
        Document d = b.parse(new InputSource(new StringReader(xml)));
        return d.getDocumentElement().getTextContent();
    }

    static String sax(SAXParserFactory f) throws Exception {
        StringBuilder sb = new StringBuilder();
        f.newSAXParser().parse(new InputSource(new StringReader(xml)), new DefaultHandler() {
            @Override public void characters(char[] ch, int start, int length) { sb.append(ch, start, length); }
        });
        return sb.toString();
    }

    static String stax(XMLInputFactory f) throws Exception {
        XMLStreamReader r = f.createXMLStreamReader(new StringReader(xml));
        StringBuilder sb = new StringBuilder();
        while (r.hasNext()) { if (r.next() == XMLStreamConstants.CHARACTERS) sb.append(r.getText()); }
        return sb.toString();
    }

    static String transform(TransformerFactory f) throws Exception {
        StringWriter out = new StringWriter();
        f.setErrorListener(new ErrorListener() {   // keep stderr quiet; errors still throw
            public void warning(TransformerException e) {}
            public void error(TransformerException e) throws TransformerException { throw e; }
            public void fatalError(TransformerException e) throws TransformerException { throw e; }
        });
        f.newTransformer().transform(new StreamSource(new StringReader(xml)), new StreamResult(out));
        return out.toString();
    }

    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("xxe-probe");
        Path secret = dir.resolve("secret.txt");
        Files.writeString(secret, secretMarker, StandardCharsets.UTF_8);
        xml = "<?xml version=\"1.0\"?>\n<!DOCTYPE note [ <!ENTITY ext SYSTEM \"" + secret.toUri() + "\"> ]>\n<note>&ext;</note>";
        System.out.println("java.version | " + System.getProperty("java.version"));
        System.out.println("settings | jdk.xml.dtd.support=" + System.getProperty("jdk.xml.dtd.support", "(unset)")
                + ", java.xml.config.file=" + (System.getProperty("java.xml.config.file") == null ? "(unset)" : "jaxp-strict template"));

        report("DocumentBuilderFactory default", () -> dom(DocumentBuilderFactory.newInstance()));
        report("DocumentBuilderFactory FEATURE_SECURE_PROCESSING only", () -> {
            DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
            f.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
            return dom(f);
        });
        report("DocumentBuilderFactory ACCESS_EXTERNAL_DTD=\"\"", () -> {
            DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
            f.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
            return dom(f);
        });
        report("DocumentBuilderFactory disallow-doctype-decl", () -> {
            DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
            f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            return dom(f);
        });
        report("DocumentBuilderFactory external-general-entities=false", () -> {
            DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
            f.setFeature("http://xml.org/sax/features/external-general-entities", false);
            f.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
            return dom(f);
        });
        report("SAXParserFactory default", () -> sax(SAXParserFactory.newInstance()));
        report("SAXParserFactory disallow-doctype-decl", () -> {
            SAXParserFactory f = SAXParserFactory.newInstance();
            f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            return sax(f);
        });
        report("XMLInputFactory default", () -> stax(XMLInputFactory.newInstance()));
        report("XMLInputFactory SUPPORT_DTD=false", () -> {
            XMLInputFactory f = XMLInputFactory.newInstance();
            f.setProperty(XMLInputFactory.SUPPORT_DTD, false);
            return stax(f);
        });
        report("XMLInputFactory IS_SUPPORTING_EXTERNAL_ENTITIES=false", () -> {
            XMLInputFactory f = XMLInputFactory.newInstance();
            f.setProperty(XMLInputFactory.IS_SUPPORTING_EXTERNAL_ENTITIES, false);
            return stax(f);
        });
        report("TransformerFactory default", () -> transform(TransformerFactory.newInstance()));
        report("TransformerFactory ACCESS_EXTERNAL_DTD=\"\"", () -> {
            TransformerFactory f = TransformerFactory.newInstance();
            f.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
            f.setAttribute(XMLConstants.ACCESS_EXTERNAL_STYLESHEET, "");
            return transform(f);
        });
        Files.delete(secret);
        Files.delete(dir);
    }
}
