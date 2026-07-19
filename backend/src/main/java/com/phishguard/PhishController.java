package com.phishguard;

import com.phishguard.dto.CheckRequest;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * IMPROVEMENTS in this file:
 *  1. Accepts CheckRequest DTO instead of raw Map<String,String>
 *  2. @Valid triggers automatic bean validation (NotBlank, Size)
 *  3. Returns ResponseEntity for proper HTTP status codes
 *  4. Removed unused HttpServletResponse import and dead code
 *  5. Clean and readable — easy for students to follow
 */
@RestController
public class PhishController {

    @Autowired
    private PhishService phishService;

    /**
     * POST /check
     *
     * Receives: { "input": "http://suspicious-site.com" }
     * Returns:  prediction result from ML backend
     *
     * @Valid automatically validates the DTO fields.
     * If validation fails, GlobalExceptionHandler catches it.
     */
    @PostMapping("/check")
    public ResponseEntity<Map<String, Object>> checkUrl(
            @Valid @RequestBody CheckRequest request) {

        // Log the incoming input (useful for debugging during development)
        System.out.println("Received input: " + request.getInput());

        // Delegate to service layer (no business logic in the controller)
        Map<String, Object> result = phishService.getPrediction(request.getInput());

        return ResponseEntity.ok(result);
    }
}
