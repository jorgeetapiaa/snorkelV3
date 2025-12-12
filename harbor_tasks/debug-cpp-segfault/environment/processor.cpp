// Data processor CLI tool for CSV transformation and analysis
// Processes numerical data with various statistical transformations

#include <iostream>
#include <vector>
#include <string>
#include <sstream>
#include <fstream>
#include <algorithm>
#include <numeric>
#include <cmath>
#include <map>
#include <memory>

class DataProcessor {
private:
    std::vector<std::vector<double>> data;
    std::vector<std::string> labels;
    std::map<int, double> cache;

    // Statistical helper functions
    double calculateMedian(std::vector<double> values) {
        if (values.empty()) return 0.0;
        std::sort(values.begin(), values.end());
        size_t n = values.size();
        if (n % 2 == 0) {
            return (values[n/2 - 1] + values[n/2]) / 2.0;
        }
        return values[n/2];
    }

    double calculateStdDev(const std::vector<double>& values, double mean) {
        if (values.size() <= 1) return 0.0;
        double sum = 0.0;
        for (double val : values) {
            sum += (val - mean) * (val - mean);
        }
        return std::sqrt(sum / (values.size() - 1));
    }

public:
    bool loadFromFile(const std::string& filename) {
        std::ifstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Error: Cannot open file " << filename << std::endl;
            return false;
        }

        std::string line;
        int lineNum = 0;
        while (std::getline(file, line)) {
            std::vector<double> row;
            std::stringstream ss(line);
            std::string value;

            while (std::getline(ss, value, ',')) {
                try {
                    double val = std::stod(value);
                    row.push_back(val);
                } catch (...) {
                    // Skip non-numeric values
                }
            }

            if (!row.empty()) {
                data.push_back(row);
                labels.push_back("Row_" + std::to_string(lineNum++));
            }
        }

        file.close();
        return true;
    }

    void expandAndNormalize() {
        // Complex processing with multiple conditions
        for (auto it = data.begin(); it != data.end(); ++it) {
            std::vector<double>& row = *it;

            // Pre-processing validation
            if (row.empty()) continue;

            // Calculate row statistics
            double sum = std::accumulate(row.begin(), row.end(), 0.0);
            double mean = sum / row.size();
            double median = calculateMedian(row);
            double stddev = calculateStdDev(row, mean);

            // Complex transformation logic
            if (mean > 50.0) {
                std::vector<double> newRow;
                for (double val : row) {
                    newRow.push_back(val / mean);
                }

                // Dynamic expansion based on statistical properties
                data.push_back(newRow);

                // Add interpolated rows for smoothing
                if (row.size() > 10) {
                    std::vector<double> interpolated;
                    for (size_t i = 0; i < row.size() - 1; ++i) {
                        interpolated.push_back((row[i] + row[i+1]) / 2.0);
                    }
                    data.push_back(interpolated);
                }
            }

            // Apply outlier detection and expansion
            if (stddev > 15.0) {
                std::vector<double> outlierAdjusted;
                for (double val : row) {
                    if (std::abs(val - mean) > 2 * stddev) {
                        outlierAdjusted.push_back(median);
                    } else {
                        outlierAdjusted.push_back(val);
                    }
                }
                data.push_back(outlierAdjusted);
            }

            // Normalize the current row
            if (sum != 0) {
                for (double& val : row) {
                    val = val / sum * 100.0;
                }
            }
        }
    }

    void applyTransformations() {
        // Additional transformations on the data
        std::vector<std::vector<double>> transformed;

        for (size_t i = 0; i < data.size(); ++i) {
            if (data[i].size() > 5) {
                std::vector<double> smooth;
                for (size_t j = 2; j < data[i].size() - 2; ++j) {
                    double avg = (data[i][j-2] + data[i][j-1] + data[i][j] +
                                 data[i][j+1] + data[i][j+2]) / 5.0;
                    smooth.push_back(avg);
                }
                if (!smooth.empty()) {
                    transformed.push_back(smooth);
                }
            }
        }

        // Merge transformed data
        for (const auto& row : transformed) {
            data.push_back(row);
        }
    }

    void processData() {
        std::cout << "Processing " << data.size() << " rows..." << std::endl;

        // Apply main transformation
        expandAndNormalize();

        // Apply secondary transformations
        applyTransformations();

        // Additional processing
        for (size_t i = 0; i < data.size(); ++i) {
            if (data[i].size() > 0) {
                double rowMax = *std::max_element(data[i].begin(), data[i].end());
                double rowMin = *std::min_element(data[i].begin(), data[i].end());

                if (rowMax > 100.0) {
                    for (double& val : data[i]) {
                        val = val * 0.9;
                    }
                }

                // Cache computation results
                cache[i] = rowMax - rowMin;
            }
        }

        std::cout << "Processed " << data.size() << " rows." << std::endl;
    }

    bool saveToFile(const std::string& filename) {
        std::ofstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Error: Cannot create output file " << filename << std::endl;
            return false;
        }

        file << "# Processed data output" << std::endl;
        file << "# Total rows: " << data.size() << std::endl;

        for (size_t i = 0; i < data.size(); ++i) {
            if (!data[i].empty()) {
                for (size_t j = 0; j < data[i].size(); ++j) {
                    file << data[i][j];
                    if (j < data[i].size() - 1) file << ",";
                }
                file << std::endl;
            }
        }

        file.close();
        return true;
    }

    void analyzeData() {
        std::cout << "Analyzing data patterns..." << std::endl;

        // Pattern analysis
        int anomalies = 0;
        for (size_t i = 0; i < data.size(); ++i) {
            if (data[i].size() > 0) {
                double mean = std::accumulate(data[i].begin(), data[i].end(), 0.0) / data[i].size();
                if (mean < 0.001 || mean > 1000.0) {
                    anomalies++;
                }
            }
        }

        if (anomalies > 0) {
            std::cout << "Found " << anomalies << " anomalous patterns" << std::endl;
        }
    }

    // Red herring function that looks similar but doesn't have the bug
    void alternativeExpansion() {
        size_t originalSize = data.size();
        for (size_t i = 0; i < originalSize; ++i) {
            if (data[i].size() > 20) {
                std::vector<double> expanded = data[i];
                std::reverse(expanded.begin(), expanded.end());
                data.push_back(expanded);
            }
        }
    }
};

int main(int argc, char* argv[]) {
    if (argc != 3) {
        std::cerr << "Usage: " << argv[0] << " <input_file> <output_file>" << std::endl;
        return 1;
    }

    DataProcessor processor;

    if (!processor.loadFromFile(argv[1])) {
        return 1;
    }

    processor.processData();
    processor.analyzeData();

    if (!processor.saveToFile(argv[2])) {
        return 1;
    }

    std::cout << "Processing complete. Output saved to " << argv[2] << std::endl;
    return 0;
}