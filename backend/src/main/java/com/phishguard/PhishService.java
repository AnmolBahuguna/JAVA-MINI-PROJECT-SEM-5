package com.phishguard;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.Map;

/**
 * IMPROVEMENTS in this file:
 *  1. RestTemplate injected as a bean (not new-ed every call)
 *  2. Timeout is handled by the RestTemplateConfig bean
 *  3. Specific exception for "Flask is down" vs generic errors
 *  4. Removed dead code and cleaned up logic
 */
@Service
public class PhishService {

    // URL of the Python Flask ML backend
    @Value("${ml.backend.url:http://127.0.0.1:5000/predict}")
    private String pythonMlUrl;

    // IMPROVEMENT: Injected as a shared bean (configured in RestTemplateConfig.java)
    // Previously: new RestTemplate() was created inside every call — wasteful.
    @Autowired
    private RestTemplate restTemplate;

    /**
     * Sends the user's input to the Python ML backend and returns the prediction.
     *
     * @param userInput - the URL or text to analyze
     * @return Map with prediction, label, confidence, model info, etc.
     */
    public Map<String, Object> getPrediction(String userInput) {
        try {
            // Build JSON body: { "text": "<userInput>" }
            Map<String, String> requestBody = new HashMap<>();
            requestBody.put("text", userInput);

            // Set Content-Type header to application/json
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            HttpEntity<Map<String, String>> entity = new HttpEntity<>(requestBody, headers);

            // Send POST to Python Flask and get response
            ResponseEntity<Map> response = restTemplate.exchange(
                    pythonMlUrl,
                    HttpMethod.POST,
                    entity,
                    Map.class
            );

            return response.getBody();

        } catch (ResourceAccessException e) {
            // IMPROVEMENT: Specific error when Flask backend is unreachable or timed out
            System.err.println("Flask backend unreachable or timed out: " + e.getMessage());
            return buildErrorResponse("ML backend is unavailable. Please make sure the Python server is running.");

        } catch (Exception e) {
            // Catch-all for any other unexpected errors
            System.err.println("Unexpected error calling ML backend: " + e.getMessage());
            return buildErrorResponse("An unexpected error occurred while processing your request.");
        }
    }

    /**
     * Helper: builds a standard error response map.
     * This is returned to the controller when something goes wrong.
     */
    private Map<String, Object> buildErrorResponse(String message) {
        Map<String, Object> error = new HashMap<>();
        error.put("prediction", -1);
        error.put("label", "Error");
        error.put("message", message);
        return error;
    }
}
