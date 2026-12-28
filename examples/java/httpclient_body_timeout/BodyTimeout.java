// Which HttpClient calls does the request timeout end when the body is slow? Author: Sandeep Belgavi.
// Run with: java BodyTimeout.java            (one local server, no external host)
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

public class BodyTimeout {
    static final int CHUNKS = 30, GAP_MS = 100, TIMEOUT_MS = 1000;
    static final byte[] CHUNK = new byte[64 * 1024];
    /** Milliseconds after the request at which the server's write failed, or -1 if the whole body was sent. */
    static volatile CompletableFuture<Long> serverEnd = new CompletableFuture<>();
    static final AtomicLong start = new AtomicLong();

    interface Call { String run(HttpClient client, HttpRequest request) throws Exception; }

    public static void main(String[] args) throws Exception {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.setExecutor(Executors.newCachedThreadPool(r -> { Thread t = new Thread(r); t.setDaemon(true); return t; }));
        server.createContext("/slow-body", x -> {
            CompletableFuture<Long> end = serverEnd;
            x.sendResponseHeaders(200, 0);
            try (var out = x.getResponseBody()) {
                for (int i = 0; i < CHUNKS; i++) { out.write(CHUNK); out.flush(); sleep(GAP_MS); }
                end.complete(-1L);
            } catch (IOException e) { end.complete((System.nanoTime() - start.get()) / 1_000_000); }
        });
        server.createContext("/slow-headers", x -> { sleep(CHUNKS * GAP_MS); x.sendResponseHeaders(204, -1); x.close(); });
        server.start();
        String base = "http://127.0.0.1:" + server.getAddress().getPort();
        System.out.println("java " + Runtime.version() + ", request timeout " + TIMEOUT_MS + " ms, body takes about " + CHUNKS * GAP_MS + " ms");
        Path file = Files.createTempFile("body", ".bin");
        show("headers late, ofString", base + "/slow-headers", (c, r) -> "" + c.send(r, BodyHandlers.ofString()).statusCode());
        show("ofString", base + "/slow-body", (c, r) -> c.send(r, BodyHandlers.ofString()).body().length() + " chars");
        show("ofByteArray", base + "/slow-body", (c, r) -> c.send(r, BodyHandlers.ofByteArray()).body().length + " bytes");
        show("ofFile", base + "/slow-body", (c, r) -> Files.size(c.send(r, BodyHandlers.ofFile(file)).body()) + " bytes");
        show("discarding", base + "/slow-body", (c, r) -> "" + c.send(r, BodyHandlers.discarding()).statusCode());
        show("ofInputStream", base + "/slow-body", (c, r) -> {
            HttpResponse<InputStream> resp = c.send(r, BodyHandlers.ofInputStream());
            long headers = (System.nanoTime() - start.get()) / 1_000_000;
            try (InputStream in = resp.body()) { return "headers after " + round(headers) + " ms, then " + in.readAllBytes().length + " bytes"; }
        });
        show("sendAsync + orTimeout", base + "/slow-body", (c, r) -> c.sendAsync(r, BodyHandlers.ofString()).orTimeout(TIMEOUT_MS, TimeUnit.MILLISECONDS).get().body().length() + " chars");
        show("sendAsync, get(timeout), cancel", base + "/slow-body", (c, r) -> {
            CompletableFuture<HttpResponse<String>> f = c.sendAsync(r, BodyHandlers.ofString());
            try { return f.get(TIMEOUT_MS, TimeUnit.MILLISECONDS).body().length() + " chars"; }
            catch (java.util.concurrent.TimeoutException e) { return "cancel returned " + f.cancel(true); }
        });
        Files.deleteIfExists(file);
        System.exit(0);
    }

    static void show(String name, String url, Call call) throws Exception {
        serverEnd = new CompletableFuture<>();
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create(url));
        if (!name.startsWith("sendAsync")) b.timeout(Duration.ofMillis(TIMEOUT_MS));
        HttpClient client = HttpClient.newHttpClient();
        start.set(System.nanoTime());
        String result;
        try { result = call.run(client, b.build()); }
        catch (ExecutionException e) { result = e.getCause().getClass().getSimpleName(); }
        catch (Exception e) { result = e.getClass().getSimpleName(); }
        long ms = (System.nanoTime() - start.get()) / 1_000_000;
        String seen = "";
        if (url.endsWith("body")) {
            long end = serverEnd.get(10, TimeUnit.SECONDS);
            seen = end < 0 ? "server sent the whole body" : "server write failed after " + round(end) + " ms";
        }
        System.out.printf("%-34s %5d ms  %-44s %s%n", name, round(ms), result, seen);
    }

    static long round(long ms) { return Math.round(ms / 100.0) * 100; }
    static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
}
