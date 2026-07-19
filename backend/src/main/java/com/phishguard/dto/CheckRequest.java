package com.phishguard.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * IMPROVEMENT: Request DTO — replaces raw Map<String,String> in the controller.
 *
 * Benefits:
 *  - Clear contract: frontend must send { "input": "..." }
 *  - Validation annotations reject bad data before it reaches the service
 *  - Easy to extend with new fields later
 */
public class CheckRequest {

    // @NotBlank = not null, not empty, not whitespace-only
    @NotBlank(message = "Input must not be empty")

    // Prevent extremely long inputs
    @Size(max = 2000, message = "Input must not exceed 2000 characters")
    private String input;

    public String getInput() { return input; }
    public void setInput(String input) { this.input = input; }
}
