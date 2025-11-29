package com.example.core;

import org.junit.Test;
import static org.junit.Assert.*;

public class CalculatorTest {
    @Test
    public void testAdd() {
        Calculator calc = new Calculator("test");
        assertEquals(5, calc.add(2, 3));
        assertEquals(0, calc.add(0, 0));
        assertEquals(-1, calc.add(-3, 2));
    }
    
    @Test
    public void testMultiply() {
        Calculator calc = new Calculator("test");
        assertEquals(6, calc.multiply(2, 3));
        assertEquals(0, calc.multiply(0, 5));
        assertEquals(-6, calc.multiply(-2, 3));
    }
    
    @Test
    public void testGetName() {
        Calculator calc = new Calculator("john");
        assertEquals("John", calc.getName());
    }
}

