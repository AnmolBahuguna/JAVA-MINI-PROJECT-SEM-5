package com.phishguard;

import com.phishguard.dto.ChatMessage;
import com.phishguard.dto.ChatRequest;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class ChatService {
    private static final String OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions";
    private static final String SYSTEM_PROMPT = "You are the PhishGuard AI assistant. Help users understand phishing, suspicious links and messages, safe browsing, and how this educational PhishGuard project works. Be clear, practical, and calm. Reply in the language the user used. Explain that the app's ML result is only an estimate. Never claim you opened, scanned, or verified a URL unless a tool actually did so; this app does not provide URL browsing. Do not ask users to share passwords, authentication codes, or other secrets. If a message looks suspicious, recommend visiting the organization through its official app or a manually typed official address.";

    private final RestTemplate restTemplate;

    @Value("${openrouter.api.key:}")
    private String apiKey;

    @Value("${openrouter.model:openrouter/free}")
    private String model;

    public ChatService(@Qualifier("openRouterRestTemplate") RestTemplate restTemplate) {
        this.restTemplate = restTemplate;
    }

    public String reply(ChatRequest request) {
        if (apiKey == null || apiKey.isBlank()) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Chat is not configured. Set the OPENROUTER_API_KEY environment variable and restart the backend.");
        }

        List<Map<String, String>> messages = new ArrayList<>();
        messages.add(message("system", SYSTEM_PROMPT));
        List<ChatMessage> history = request.getHistory() == null ? List.of() : request.getHistory();
        for (ChatMessage item : history) {
            String role = item.getRole();
            if (!"user".equals(role) && !"assistant".equals(role)) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Chat history roles must be user or assistant.");
            }
            messages.add(message(role, item.getContent().trim()));
        }
        messages.add(message("user", request.getMessage().trim()));

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("model", model);
        body.put("messages", messages);
        body.put("temperature", 0.4);
        body.put("max_tokens", 700);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth(apiKey.trim());
        headers.set("HTTP-Referer", "http://localhost");
        headers.set("X-Title", "PhishGuard");

        try {
            Map<?, ?> response = restTemplate.postForObject(
                    OPENROUTER_URL, new HttpEntity<>(body, headers), Map.class);
            if (response == null || !(response.get("choices") instanceof List<?> choices) || choices.isEmpty()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "The AI provider returned an empty response. Please try again.");
            }
            Object choice = choices.get(0);
            if (!(choice instanceof Map<?, ?> choiceMap) || !(choiceMap.get("message") instanceof Map<?, ?> assistantMessage)) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "The AI provider returned an unreadable response. Please try again.");
            }
            Object content = assistantMessage.get("content");
            if (!(content instanceof String text) || text.isBlank()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "The AI provider returned an empty response. Please try again.");
            }
            return text.trim();
        } catch (HttpStatusCodeException ex) {
            int status = ex.getStatusCode().value();
            if (status == HttpStatus.UNAUTHORIZED.value() || status == HttpStatus.FORBIDDEN.value()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "OpenRouter rejected the API key. Check OPENROUTER_API_KEY.");
            }
            if (status == HttpStatus.PAYMENT_REQUIRED.value()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "OpenRouter could not fulfill the request. Check your account credits and model access.");
            }
            if (status == HttpStatus.TOO_MANY_REQUESTS.value()) {
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                        "The AI service is busy. Please wait a moment and try again.");
            }
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                    "OpenRouter request failed (HTTP " + ex.getStatusCode().value() + "). Check the model configuration and try again.");
        } catch (ResourceAccessException ex) {
            throw new ResponseStatusException(HttpStatus.GATEWAY_TIMEOUT,
                    "The AI service did not respond in time. Please try again.");
        }
    }

    private static Map<String, String> message(String role, String content) {
        Map<String, String> item = new LinkedHashMap<>();
        item.put("role", role);
        item.put("content", content);
        return item;
    }
}
