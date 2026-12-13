// Probe: what happens to application code and to the second span processor when the first throws?
// Author: Sandeep Belgavi. Synthetic spans only; nothing is exported over the network.
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.context.Context;
import io.opentelemetry.sdk.trace.ReadWriteSpan;
import io.opentelemetry.sdk.trace.ReadableSpan;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.SpanProcessor;
import java.util.concurrent.atomic.AtomicInteger;

public class SpanProcessorProbe {
    static final AtomicInteger thrown = new AtomicInteger();

    // Stands in for an enrichment processor with a bug: it fails on spans missing an attribute.
    static final class FailingEnricher implements SpanProcessor {
        final String mode;
        FailingEnricher(String mode) { this.mode = mode; }
        public void onStart(Context parent, ReadWriteSpan span) {
            if (mode.equals("start")) { thrown.incrementAndGet(); throw new IllegalStateException("enricher: no case.id"); }
        }
        public boolean isStartRequired() { return true; }
        public void onEnd(ReadableSpan span) {
            if (mode.equals("end")) { thrown.incrementAndGet(); throw new IllegalStateException("enricher: no case.id"); }
        }
        public boolean isEndRequired() { return true; }
    }

    // Stands in for the exporting processor that should see every ended span.
    static final class CountingExporter implements SpanProcessor {
        final AtomicInteger started = new AtomicInteger(), ended = new AtomicInteger();
        public void onStart(Context parent, ReadWriteSpan span) { started.incrementAndGet(); }
        public boolean isStartRequired() { return true; }
        public void onEnd(ReadableSpan span) { ended.incrementAndGet(); }
        public boolean isEndRequired() { return true; }
    }

    public static void main(String[] args) {
        String mode = args.length > 0 ? args[0] : "end";
        CountingExporter exporter = new CountingExporter();
        SdkTracerProvider provider = SdkTracerProvider.builder()
            .addSpanProcessor(new FailingEnricher(mode))
            .addSpanProcessor(exporter)
            .build();
        Tracer tracer = provider.get("probe");
        int appOk = 0, appFailed = 0;
        for (int i = 0; i < 5; i++) {
            try {
                Span span = tracer.spanBuilder("handle CASE-" + (4100 + i)).startSpan();
                span.end();
                appOk++;
            } catch (RuntimeException e) {
                appFailed++;
            }
        }
        provider.close();
        System.out.printf("mode=%s requests_ok=%d requests_failed=%d enricher_throws=%d exporter_started=%d exporter_ended=%d%n",
            mode, appOk, appFailed, thrown.get(), exporter.started.get(), exporter.ended.get());
    }
}
