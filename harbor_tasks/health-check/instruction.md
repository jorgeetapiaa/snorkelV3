Implement a health check system that processes backend server IP addresses from an input file and writes healthy server IPs to an output file. The system must validate and filter IPv4 addresses, perform simulated health checks with retry logic, and determine which servers are healthy based on success rates.

The system must implement the following functions:

- is_valid_ipv4: Validates IPv4 addresses
- read_inventory: Reads and parses the input file
- simulate_ping: Simulates a single ping operation
- write_output: Writes results to output file
- is_critical_ip: Determines if an IP is critical (starts with "192.168.")
- perform_health_check_with_retries: Performs health checks with retry logic and exponential backoff
- get_health_cache: Retrieves cached health status
- update_health_cache: Updates the health cache
- calculate_health_trend: Calculates health trend (improving/degrading/stable/unknown)
- run_health_check: Orchestrates the complete health check process

Module Export Requirements

The Python module must be exported to /app/health_check.py. This file must contain all functions listed above for the health check system. The module file must be written with complete Python source code containing all required functions, methods, and imports as specified in the requirements below.

TOOLS AND IMPLEMENTATION LANGUAGE:

Do not use Node.js or any JavaScript runtime. Python is the required language for this implementation, as all the class definitions, exception handling, and business logic must be written in Python. Node.js is not appropriate for this task and should not be used.

IPv4 Address Validation Requirements

The system must validate IPv4 addresses using the following rules:

An IPv4 address must consist of exactly four numeric parts separated by periods. Each part must be a decimal number between 0 and 255 inclusive. The address must match the pattern of four groups of one to three digits separated by periods, with no leading zeros in the numeric interpretation (though the string representation may contain leading zeros, they must represent valid numbers between 0 and 255).

The validation must check both the format pattern and the numeric range of each octet. Addresses that do not match the pattern or contain octets outside the 0-255 range must be considered invalid.

Examples of valid IPv4 addresses: 192.168.1.1, 10.0.0.1, 255.255.255.255, 0.0.0.0, 127.0.0.1, 192.168.001.1 (leading zeros in string representation are allowed if the numeric value is valid)

Examples of invalid IPv4 addresses: 256.1.1.1 (octet exceeds 255), 192.168.1 (too few octets), 192.168.1.1.1 (too many octets), 192.168.1.abc (non-numeric octet), empty string, blank lines

Inventory Reading Requirements

The read_inventory function must read the inventory file line by line. The function must strip leading and trailing whitespace from each line. The function must ignore empty lines and lines that contain only whitespace characters. The function must return a list of strings, where each string is a non-empty line from the input file after stripping whitespace.

If the inventory file does not exist (FileNotFoundError), the function must print an error message to standard output and return an empty list. The error message format must be: "[ERROR] Inventory file not found: {file_path}" where {file_path} is replaced with the actual file path.

If the file cannot be read for any other reason (e.g., permission errors, other OSErrors), the function must return an empty list without printing any error message. Only FileNotFoundError should trigger the error message output.

Duplicate Removal Requirements

The system must remove duplicate IP addresses from the inventory. When processing IP addresses, if the same IP address appears multiple times in the input file, only the first occurrence must be considered for health checking. All subsequent occurrences of the same IP address must be ignored. Duplicate detection must be performed after reading the inventory but before validation and health checking.

Health Check Simulation Requirements

The simulate_ping function must simulate a single ping operation to determine if a server responds. The function must accept an IP address as a parameter and return a tuple containing two values: a boolean indicating if the ping succeeded, and a float representing the simulated response time in seconds.

The function must simulate network conditions by generating response times between 0.1 and 3.0 seconds. The ping succeeds if the response time is less than 2.0 seconds (timeout threshold). If the response time is 2.0 seconds or greater, the ping fails due to timeout.

The function must return a tuple (success: bool, response_time: float) where success is True if response_time < 2.0, and False otherwise. The response_time must be the generated random value between 0.1 and 3.0.

For deterministic testing, the system must use a fixed random seed value of 42. The random seed must be set before any health check simulations are performed. This ensures that the same input file produces the same output file when processed multiple times.

Priority Classification Requirements

The is_critical_ip function must determine if an IP address is critical based on its network prefix. The function must accept an IP address string as a parameter and return a boolean value.

An IP address is considered critical if it starts with "192.168." (the string representation begins with exactly "192.168."). All other IP addresses are considered non-critical.

Critical IPs must be processed first (before non-critical IPs) and receive more retry attempts. Non-critical IPs are processed after all critical IPs have been checked.

Adaptive Retry Strategy Requirements

The perform_health_check_with_retries function must perform health checks with automatic retry logic. The function must accept an IP address string as the first parameter and an optional boolean as the second parameter indicating if the IP is critical. If the second parameter is not provided, the function must automatically determine if the IP is critical using the is_critical_ip function.

The function must determine the maximum number of retry attempts based on the critical flag:

- Critical IPs: maximum of 5 ping attempts
- Non-critical IPs: maximum of 3 ping attempts

If a ping succeeds (returns True), no further attempts are needed and the function must immediately return the statistics. If a ping fails, the function must wait before retrying using exponential backoff.

The exponential backoff delay must be calculated as follows: for attempt number N (where N starts at 1), the delay before the next attempt must be 0.5 \* (2 \*\* (N - 1)) seconds. This means:

- After first attempt (N=1): delay = 0.5 \* (2 \*\* 0) = 0.5 seconds
- After second attempt (N=2): delay = 0.5 \* (2 \*\* 1) = 1.0 seconds
- After third attempt (N=3): delay = 0.5 \* (2 \*\* 2) = 2.0 seconds
- After fourth attempt (N=4): delay = 0.5 \* (2 \*\* 3) = 4.0 seconds (critical IPs only)
- After fifth attempt (N=5): no delay needed (max attempts reached)

The function must track statistics for each IP address. The statistics dictionary must contain the following keys:

- attempts: integer count of total ping attempts made (1 to 5 for critical, 1 to 3 for non-critical). This must be an integer value (whole number).
- successes: integer count of successful pings (0 or 1, since we stop on first success). This must be an integer value (whole number).
- failures: integer count of failed pings. This must be an integer value (whole number).
- total_response_time: float sum of all response times from all attempts
- success_rate: float representing the ratio of successes to attempts (0.0 to 1.0)
- is_critical: boolean indicating if the IP is critical

The function must simulate the exponential backoff delays to ensure deterministic behavior with the fixed seed.

Health State Caching Requirements

The system must implement a health state cache to avoid re-checking IPs that were recently checked. The cache must store the health status and timestamp for each IP address.

The get_health_cache function must accept an IP address string and return a tuple containing (cached_healthy: bool or None, cached_timestamp: float or None). If the IP is not in the cache or the cache entry has expired, the function must return (None, None). If the IP is in the cache and the entry is still valid, the function must return the cached health status and timestamp.

A cache entry is considered valid if the current simulated time minus the cached timestamp is less than 5.0 seconds. The simulated time must be tracked as a counter that starts at 0.0 and increments by exactly 1.0 for each call to random.random() made during health checks, retries, and exponential backoff delays. This ensures deterministic behavior with the fixed seed. The initial simulated time must be 0.0.

The update_health_cache function must accept four parameters: an IP address string, a boolean health status, a float success_rate, and a float timestamp. The function must store this information in the cache, overwriting any existing entry for the same IP. The cache must store both the health status (boolean) and the success_rate (float) for trend calculation. The cache structure must allow retrieval of both the health status and success_rate for each IP address.

The cache must persist across function calls within the same execution of run_health_check.

Health Trend Tracking Requirements

The calculate_health_trend function must analyze the health trend of an IP address by comparing its current success rate with its previous cached success rate. The function must accept an IP address string and the current statistics dictionary, and return a string indicating the trend.

The function must retrieve the cached health status for the IP. If no cache entry exists or the cache entry has expired, the function must return "unknown". If a cache entry exists and is valid, the function must compare the current success_rate with the previous success_rate (stored in cache).

The trend must be determined as follows:

- If current success_rate > previous success_rate: return "improving"
- If current success_rate < previous success_rate: return "degrading"
- If current success_rate == previous success_rate: return "stable"
- If no valid cache entry exists: return "unknown"

Health Status Determination

An IP address is considered healthy only if it achieves a success rate of at least 0.5 (50%) after all retry attempts. This means:

- For non-critical IPs (max 3 attempts): If any ping succeeds, success rate will be at least 1/attempts, which is >= 0.5 for 1 or 2 attempts, but only 0.33 for 3 attempts if the first two fail and the third succeeds.
- For critical IPs (max 5 attempts): If any ping succeeds, success rate will be at least 1/attempts, which is >= 0.5 for 1, 2, 3, or 4 attempts, but only 0.2 for 5 attempts if the first four fail and the fifth succeeds.
- If all attempts fail, the success rate is 0.0, and the IP is unhealthy.
- If the first attempt succeeds, success rate is 1.0, and the IP is healthy.
- For non-critical: If the first fails and second succeeds, success rate is 0.5, and the IP is healthy. If the first two fail and third succeeds, success rate is 0.33, and the IP is unhealthy.
- For critical: If attempts 1-3 fail and fourth succeeds, success rate is 0.25, and the IP is unhealthy. If attempts 1-4 fail and fifth succeeds, success rate is 0.2, and the IP is unhealthy.

The success_rate must be calculated as successes divided by attempts, as a float value.

Cache Usage in Health Determination

Before performing a health check, the system must first check the cache. If a valid cache entry exists (not expired), the system must use the cached health status instead of performing a new health check. The cached health status must be used directly, and the system must skip the actual ping attempts for that IP.

If a cache entry exists but has expired, or if no cache entry exists, the system must perform a full health check with retries and then update the cache with the new results.

Output Writing Requirements

The write_output function must write the list of healthy IP addresses to the output file. Each IP address must be written on a separate line. The function must always create or overwrite the output file, even if the list of healthy IPs is empty. The output file must be created in the same directory as specified in the file path, and the system must ensure the directory exists before writing.

If the output file cannot be written for any reason (e.g., permission errors, disk full), the function must print an error message to standard output. The error message format must be: "[ERROR] Failed to write output file: {error_message}" where {error_message} is replaced with the actual error message from the exception.

The output file must contain one IP address per line, with no additional formatting or empty lines between IP addresses. If there are no healthy servers, the output file must be empty but still created.

Health Check Orchestration Requirements

The run_health_check function must orchestrate the complete health check process. The function must accept two parameters: inventory_file (the path to the input inventory file) and output_file (the path to the output file where healthy IPs will be written).

The function must:

- Read the inventory from the inventory_file
- Remove duplicate IP addresses (only process the first occurrence of each IP)
- Filter out invalid IPv4 addresses
- Set the random seed to 42 before performing any health check simulations to ensure deterministic behavior
- Process critical IPs (starting with "192.168.") before non-critical IPs
- For each valid, unique IP address:
- Check the health cache first; if a valid cache entry exists, use the cached health status
- If no valid cache entry exists, perform a health check with retries
- Determine if the IP is healthy based on success rate (>= 0.5)
- Update the health cache with the current results
- Write all healthy IP addresses to the output_file

The random seed must be set exactly once before processing any IP addresses and must not be reset during processing. The simulated time must be tracked as a counter that increments by exactly 1.0 for each call to random.random() made during health checks, retries, and exponential backoff delays to ensure deterministic behavior.

Input and Output File Requirements

The system must process an input file located at /app/data/input.txt and generate an output file at /app/data/output.txt. The system must ensure the /app/data directory exists before processing.

The input file contains a list of server IP addresses, one per line. Each line may contain leading or trailing whitespace, which must be stripped before processing. Empty lines must be ignored and must not produce any output or affect the processing of other lines.

The input file may contain:

- Valid IPv4 addresses (which will be validated and checked)
- Invalid IPv4 addresses (which will be filtered out)
- Duplicate IP addresses (only the first occurrence will be processed)
- Empty lines (which will be ignored)
- Lines with only whitespace (which will be treated as empty and ignored)

The output file at /app/data/output.txt must contain one healthy IP address per line, in the order they were processed (first occurrence of each valid, unique IP that passed the health check). The output file must always be created, even if it is empty (no healthy servers found).

Example Input

The input file at /app/data/input.txt will contain lines like:

```
192.168.1.1
10.0.0.1
192.168.1.1
256.1.1.1
10.0.0.2

172.16.0.1
invalid-ip
192.168.1.2
127.0.0.1
0.0.0.0
255.255.255.255
192.168.1.3
10.0.0.1

```

Example Output

With a fixed random seed of 42, the output file at /app/data/output.txt will contain the healthy IP addresses. The exact output depends on which IPs achieve a success rate of at least 0.5 after retry attempts, but the output will be deterministic for the same input file.

Note that:

- 192.168.1.1 appears twice in input but only once in output (duplicate removed)
- 256.1.1.1 is invalid and filtered out
- invalid-ip is invalid and filtered out
- Empty lines are ignored
- Only IPs that achieve success rate >= 0.5 after retries are included
- Each IP is checked with up to 3 attempts with exponential backoff
- Response times are simulated between 0.1 and 3.0 seconds
- Pings timeout if response time >= 2.0 seconds

The system must process all valid, unique IP addresses and write only those that achieve a success rate of at least 0.5 to the output file. The output must be deterministic when using the fixed random seed of 42.
