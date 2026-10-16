package com.phishguard.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.ArrayList;
import java.util.List;

public class ChatRequest {
    @NotBlank(message = "Message must not be empty")
    @Size(max = 2000, message = "Message must not exceed 2,000 characters")
    private String message;

    @Size(max = 12, message = "At most 12 conversation messages may be sent")
    @Valid
    private List<ChatMessage> history = new ArrayList<>();

    public String getMessage() { return message; }
    public void setMessage(String message) { this.message = message; }
    public List<ChatMessage> getHistory() { return history; }
    public void setHistory(List<ChatMessage> history) { this.history = history; }
}
