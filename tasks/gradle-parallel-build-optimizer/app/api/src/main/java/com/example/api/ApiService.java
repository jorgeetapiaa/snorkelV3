package com.example.api;

import com.example.core.Calculator;
import com.example.utils.StringUtils;

public class ApiService {
    private final Calculator calculator;
    
    public ApiService() {
        this.calculator = new Calculator("api-calculator");
    }
    
    public String processRequest(String input) {
        String reversed = StringUtils.reverse(input);
        return StringUtils.capitalize(reversed);
    }
    
    public int calculate(int x, int y) {
        return calculator.multiply(x, y);
    }
    
    public String getCalculatorName() {
        return calculator.getName();
    }
}

