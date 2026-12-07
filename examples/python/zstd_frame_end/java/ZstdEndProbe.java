// Probe for Jetty issue 16212: does the zstd encoder sink end the frame? Author: Sandeep Belgavi.
import com.github.luben.zstd.ZstdInputStream;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.util.Random;
import org.eclipse.jetty.compression.zstandard.ZstandardCompression;
import org.eclipse.jetty.io.Content;
import org.eclipse.jetty.util.FutureCallback;

public class ZstdEndProbe {
    public static void main(String[] args) throws Exception {
        ZstandardCompression compression = new ZstandardCompression();
        compression.start();
        int[] sizes = {131071, 131072, 131073, 200000, 262144, 393216};
        for (int size : sizes) {
            for (String mode : new String[] {"one-write", "data-then-empty-last"}) {
                byte[] body = new byte[size];
                new Random(1).nextBytes(body);
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                Content.Sink capture = (last, buf, cb) -> {
                    byte[] b = new byte[buf.remaining()];
                    buf.get(b);
                    out.writeBytes(b);
                    cb.succeeded();
                };
                Content.Sink encoder = compression.newEncoderSink(capture);
                if (mode.equals("one-write")) {
                    FutureCallback cb = new FutureCallback();
                    encoder.write(true, ByteBuffer.wrap(body), cb);
                    cb.get();
                } else {
                    FutureCallback cb1 = new FutureCallback();
                    encoder.write(false, ByteBuffer.wrap(body), cb1);
                    cb1.get();
                    FutureCallback cb2 = new FutureCallback();
                    encoder.write(true, ByteBuffer.allocate(0), cb2);
                    cb2.get();
                }
                String result;
                try (ZstdInputStream in = new ZstdInputStream(new ByteArrayInputStream(out.toByteArray()))) {
                    byte[] back = in.readAllBytes();
                    result = java.util.Arrays.equals(back, body) ? "decoded OK" : "decoded MISMATCH";
                } catch (Exception e) {
                    result = e.getClass().getSimpleName() + ": " + e.getMessage();
                }
                System.out.printf("size=%d mode=%s compressed=%d -> %s%n", size, mode, out.size(), result);
            }
        }
        compression.stop();
    }
}
