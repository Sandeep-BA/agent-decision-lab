package lab;

import io.grpc.BindableService;
import io.grpc.MethodDescriptor;
import io.grpc.ServerServiceDefinition;
import io.grpc.stub.ServerCalls;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import org.springframework.stereotype.Service;

/** A hand-written gRPC service, so the example needs no protoc step. Author: Sandeep Belgavi. */
@Service
public class CaseService implements BindableService {
    static final MethodDescriptor.Marshaller<String> TEXT = new MethodDescriptor.Marshaller<>() {
        @Override public InputStream stream(String s) {
            return new ByteArrayInputStream(s.getBytes(StandardCharsets.UTF_8));
        }
        @Override public String parse(InputStream in) {
            try {
                return new String(in.readAllBytes(), StandardCharsets.UTF_8);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        }
    };
    public static final MethodDescriptor<String, String> STATUS = MethodDescriptor.<String, String>newBuilder()
        .setType(MethodDescriptor.MethodType.UNARY)
        .setFullMethodName("bookstore.CaseService/Status")
        .setRequestMarshaller(TEXT).setResponseMarshaller(TEXT).build();

    @Override public ServerServiceDefinition bindService() {
        return ServerServiceDefinition.builder("bookstore.CaseService")
            .addMethod(STATUS, ServerCalls.asyncUnaryCall((id, out) -> {
                out.onNext(id + " open");
                out.onCompleted();
            })).build();
    }
}
