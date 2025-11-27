#ifndef DATA_PROCESSOR_H
#define DATA_PROCESSOR_H

#include <vector>
#include <string>
#include <map>
#include <set>

struct Record {
    std::string category;
    std::string data;
    int value;
};

class DataProcessor {
private:
    std::vector<Record> records;
    std::map<std::string, int> category_counts;
    std::set<std::string> unique_categories;
    std::vector<std::string> processing_errors;

    void processFile(const std::string& filepath);
    void analyzeData();
    void cleanupDuplicates();

public:
    DataProcessor();
    void run();
    void generateOutput(const std::string& output_path);
};

#endif