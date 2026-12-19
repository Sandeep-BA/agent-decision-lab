package lab;

import io.grpc.CallOptions;
import io.grpc.Grpc;
import io.grpc.InsecureChannelCredentials;
import io.grpc.ManagedChannel;
import io.grpc.Status;
import io.grpc.reflection.v1.ServerReflectionGrpc;
import io.grpc.reflection.v1.ServerReflectionRequest;
import io.grpc.reflection.v1.ServerReflectionResponse;
import io.grpc.reflection.v1.ServiceResponse;
import io.grpc.stub.ClientCalls;
import io.grpc.stub.StreamObserver;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/** Asks a gRPC server what it serves, the way grpcurl's list command does. Author: Sandeep Belgavi. */
public final class ReflectionProbe {
    private ReflectionProbe() {}

    /** Returns the service names, or the gRPC status code name when the call fails. */
    public static String services(int port) throws Exception {
        ManagedChannel ch = Grpc.newChannelBuilder("127.0.0.1:" + port, InsecureChannelCredentials.create()).build();
        try {
            CompletableFuture<String> answer = new CompletableFuture<>();
            StreamObserver<ServerReflectionRequest> out = ServerReflectionGrpc.newStub(ch)
                .serverReflectionInfo(new StreamObserver<>() {
                    @Override public void onNext(ServerReflectionResponse r) {
                        List<String> names = r.getListServicesResponse().getServiceList().stream()
                            .map(ServiceResponse::getName).sorted().toList();
                        answer.complete(names.toString());
                    }
                    @Override public void onError(Throwable t) {
                        answer.complete(Status.fromThrowable(t).getCode().name());
                    }
                    @Override public void onCompleted() {}
                });
            out.onNext(ServerReflectionRequest.newBuilder().setListServices("").build());
            return answer.get(10, TimeUnit.SECONDS);
        } finally {
            ch.shutdownNow();
        }
    }

    /** An ordinary call through a known method descriptor, which needs no reflection. */
    public static String status(int port, String caseId) {
        ManagedChannel ch = Grpc.newChannelBuilder("127.0.0.1:" + port, InsecureChannelCredentials.create()).build();
        try {
            return ClientCalls.blockingUnaryCall(ch, CaseService.STATUS,
                CallOptions.DEFAULT.withDeadlineAfter(10, TimeUnit.SECONDS), caseId);
        } finally {
            ch.shutdownNow();
        }
    }
}
