package com.phishguard.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestTemplate;

/**
 * IMPROVEMENT: RestTemplate configuration as a reusable Spring Bean.
 *
 * Previously: new RestTemplate() was created inside every service call — wasteful.
 * Now: one shared instance with timeouts, injected via @Autowired wherever needed.
 *
 * NOTE: Using SimpleClientHttpRequestFactory for timeout config because
 * RestTemplateBuilder.connectTimeout() was removed in Spring Boot 3.2+
 */
@Configuration
public class RestTemplateConfig {

    // 3 seconds to establish a connection
    private static final int CONNECT_TIMEOUT_MS = 3000;

    // 10 seconds to wait for the Flask backend to respond
    private static final int READ_TIMEOUT_MS = 10000;

    @Bean
    @Primary
    public RestTemplate restTemplate() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(CONNECT_TIMEOUT_MS);
        factory.setReadTimeout(READ_TIMEOUT_MS);
        return new RestTemplate(factory);
    }

    @Bean(name = "openRouterRestTemplate")
    public RestTemplate openRouterRestTemplate() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5000);
        // 30 second timeout — free models should respond within this window.
        // Previously was 120s which caused the UI to appear frozen.
        factory.setReadTimeout(30000);
        return new RestTemplate(factory);
    }
}
