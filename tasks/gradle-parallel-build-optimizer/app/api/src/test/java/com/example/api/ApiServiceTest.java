package com.example.api;

import org.junit.Test;
import static org.junit.Assert.*;

public class ApiServiceTest {
    @Test
    public void testProcessRequest() {
        ApiService service = new ApiService();
        assertEquals("Olleh", service.processRequest("hello"));
        assertEquals("", service.processRequest(""));
    }
    
    @Test
    public void testCalculate() {
        ApiService service = new ApiService();
        assertEquals(12, service.calculate(3, 4));
        assertEquals(0, service.calculate(0, 5));
    }
    
    @Test
    public void testGetCalculatorName() {
        ApiService service = new ApiService();
        assertEquals("Api-calculator", service.getCalculatorName());
    }
}

