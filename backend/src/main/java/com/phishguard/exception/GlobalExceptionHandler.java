package com.phishguard.exception;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.HashMap;
import java.util.Map;

/**
 * IMPROVEMENT: Global Exception Handler
 *
 * Catches exceptions thrown anywhere in the application and returns
 * clean, user-friendly JSON error responses instead of Spring's
 * default HTML error page or stack trace dump.
 *
 * @RestControllerAdvice = applies to all @RestController classes
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, Object>> handleServiceErrors(ResponseStatusException ex) {
        Map<String, Object> response = new HashMap<>();
        response.put("error", ex.getReason() == null ? "The request could not be completed." : ex.getReason());
        response.put("prediction", -1);
        return ResponseEntity.status(ex.getStatusCode()).body(response);
    }

    /**
     * Handles validation errors from @Valid on request DTOs.
     * Example: user sends empty input → returns 400 with a clear message.
     */
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> handleValidationErrors(
            MethodArgumentNotValidException ex) {

        // Collect all validation error messages into a readable string
        StringBuilder errors = new StringBuilder();
        ex.getBindingResult().getFieldErrors().forEach(err ->
            errors.append(err.getField())
                  .append(": ")
                  .append(err.getDefaultMessage())
                  .append("; ")
        );

        Map<String, Object> response = new HashMap<>();
        response.put("error", "Validation failed");
        response.put("details", errors.toString().trim());
        response.put("prediction", -1);

        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(response);
    }

    /**
     * Handles all other unexpected exceptions.
     * Returns a 500 with a friendly message (no stack trace exposed to user).
     */
    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, Object>> handleGenericException(Exception ex) {
        // Log it server-side for debugging
        System.err.println("Unexpected error: " + ex.getMessage());

        Map<String, Object> response = new HashMap<>();
        response.put("error", "Something went wrong. Please try again.");
        response.put("prediction", -1);

        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(response);
    }
}
