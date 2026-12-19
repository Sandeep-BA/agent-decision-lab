package lab;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** A gRPC server with one service. Author: Sandeep Belgavi. */
@SpringBootApplication
public class HelpDeskApp {
    public static void main(String[] args) {
        SpringApplication.run(HelpDeskApp.class, args);
    }
}
