# Makefile for O(m log^(2/3) n) SSSP Algorithm

CC = gcc
CFLAGS = -O2 -std=c11 -Wall -Wextra -Iinclude -g
LDFLAGS = -lm

TARGET = sssp
SRC_DIR = src
INC_DIR = include
OBJ_DIR = obj

# Source files
SOURCES = $(wildcard $(SRC_DIR)/*.c)
OBJECTS = $(SOURCES:$(SRC_DIR)/%.c=$(OBJ_DIR)/%.o)

# Default target
all: $(TARGET)

# Create object directory
$(OBJ_DIR):
	mkdir -p $(OBJ_DIR)

# Link object files to create executable
$(TARGET): $(OBJECTS)
	$(CC) $(OBJECTS) -o $(TARGET) $(LDFLAGS)
	@echo "Build successful! Executable: $(TARGET)"

# Compile source files to object files
$(OBJ_DIR)/%.o: $(SRC_DIR)/%.c | $(OBJ_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

# Clean build artifacts
clean:
	rm -rf $(OBJ_DIR) $(TARGET)
	@echo "Clean complete."

# Run the program
run: $(TARGET)
	./$(TARGET)

# Dependencies (header files)
$(OBJ_DIR)/graph.o: $(INC_DIR)/graph.h
$(OBJ_DIR)/transform.o: $(INC_DIR)/transform.h $(INC_DIR)/graph.h
$(OBJ_DIR)/pivots.o: $(INC_DIR)/pivots.h $(INC_DIR)/graph.h $(INC_DIR)/util.h
$(OBJ_DIR)/frontier_ds.o: $(INC_DIR)/frontier_ds.h
$(OBJ_DIR)/bmssp.o: $(INC_DIR)/bmssp.h $(INC_DIR)/graph.h $(INC_DIR)/frontier_ds.h $(INC_DIR)/pivots.h $(INC_DIR)/util.h
$(OBJ_DIR)/util.o: $(INC_DIR)/util.h $(INC_DIR)/graph.h
$(OBJ_DIR)/main.o: $(INC_DIR)/graph.h $(INC_DIR)/transform.h $(INC_DIR)/bmssp.h $(INC_DIR)/util.h

.PHONY: all clean run