// Compare Micronaut UriTemplateMatcher on encoded separators. Author: Sandeep Belgavi.
import io.micronaut.http.uri.UriMatchInfo;
import io.micronaut.http.uri.UriTemplateMatcher;
import java.util.Optional;

public class MatcherProbe {
    public static void main(String[] args) {
        String[][] cases = {
            {"/files/{name}", "/files/report.pdf"},
            {"/files/{name}", "/files/a%2Fb"},
            {"/files/{name}", "/files/a%2fb"},
            {"/files/{name}", "/files/a%25b"},
            {"/files/{name}/meta", "/files/a%2Fb/meta"},
            {"/files/{name:[^/]+}", "/files/a%2Fb"},
            {"/files/{path:.+}", "/files/a%2Fb"},
            {"/files/{path:.+}", "/files/a/b"},
            {"/files/{name}", "/files/..%2F..%2Fadmin"},
            {"/files/{name}", "/files/%2e%2e"},
            {"/stores/{store}/cases/{id}", "/stores/geetha%2Fcases%2FCASE-1601/cases/x"},
        };
        System.out.println("java " + System.getProperty("java.version"));
        for (String[] c : cases) {
            Optional<UriMatchInfo> m = UriTemplateMatcher.of(c[0]).match(c[1]);
            System.out.printf("%-28s %-44s -> %s%n", c[0], c[1], m.map(i -> "MATCH " + i.getVariableValues()).orElse("no match"));
        }
    }
}
