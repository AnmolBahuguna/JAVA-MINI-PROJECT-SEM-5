package com.phishguard.dto;

/**
 * IMPROVEMENT: Response DTO — wraps data returned to the frontend.
 *
 * Previously the controller returned a raw Map<String,Object> from Python.
 * Now we pass it through cleanly. This also allows adding Java-side fields
 * (like validation errors) in the future without changing the service.
 */
public class CheckResponse {

    // From Python ML backend
    private int    prediction;   // 0 = Safe, 1 = Phishing, -1 = Cannot Determine
    private String label;
    private double confidence;
    private double accuracy;
    private double f1Score;
    private String inputType;
    private String modelName;
    private String message;      // Only present for special cases (e.g. email address)

    // ----- Getters & Setters -----
    public int    getPrediction()  { return prediction; }
    public void   setPrediction(int p) { this.prediction = p; }

    public String getLabel()       { return label; }
    public void   setLabel(String l) { this.label = l; }

    public double getConfidence()  { return confidence; }
    public void   setConfidence(double c) { this.confidence = c; }

    public double getAccuracy()    { return accuracy; }
    public void   setAccuracy(double a) { this.accuracy = a; }

    public double getF1Score()     { return f1Score; }
    public void   setF1Score(double f) { this.f1Score = f; }

    public String getInputType()   { return inputType; }
    public void   setInputType(String t) { this.inputType = t; }

    public String getModelName()   { return modelName; }
    public void   setModelName(String m) { this.modelName = m; }

    public String getMessage()     { return message; }
    public void   setMessage(String msg) { this.message = msg; }
}
