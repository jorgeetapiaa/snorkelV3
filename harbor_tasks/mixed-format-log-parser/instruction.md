
# The Log Forensics Investigation Challenge

You are tasked with investigating a security incident by analyzing
mixed-format logs scattered across nested compressed archives and
directories. Your goal is to correlate timestamps and locations to
invalidate alibis and identify the single culprit.

## The Investigation Environment

**Output File:** `/app/answer.txt`
**Script Location:** `/app/investigate.sh`
**Log Location:** `/app/logs` (default, or pass custom path as first argument: `/app/investigate.sh /custom/path`)

## Log Formats

### CSV Format

    timestamp,username,location,action
    2024-01-15T14:30:00Z,jsmith,server-room,badge-scan

### JSON Format

    {"timestamp": "2024-01-15T14:30:00Z", "username": "jsmith", "location": "server-room", "action": "login"}

### Apache Combined Log Format

    192.168.1.100 - jsmith [15/Jan/2024:14:30:00 +0000] "GET /admin HTTP/1.1" 200 1234

- **Username**: Field 3 (jsmith)
- **Timestamp**: Field 4 in brackets
- **Location**: Extracted from URL path (e.g., `/admin` -> `admin`)

## Log Parsing Requirements

Your script must correctly extract: - **Timestamp** (normalized) -
**Username** - **Location**

Must properly handle CSV headers, JSON arrays/lines, and Apache log
username fields.

## Commands You Must Actually Run

For this script to work correctly, the following commands need to be executed at runtime—it's not enough for them to just exist in the code:

1. find – Recursively locate all log files and archives.
2. grep – Search through logs or extract lines that match specific patterns.
3. awk – Process structured text like CSVs or Apache logs.
4. jq – Read and parse JSON files such as manifest.json, alibis.json, or JSON log entries.
5. sort – Order or deduplicate log entries after extraction.

## Investigation Algorithm

1.  Discover log files/archives recursively
2.  Extract nested compressed archives
3.  Parse all log formats
4.  Normalize timestamps
5.  Correlate entries and invalidate alibis
6.  Identify the single culprit
7.  Write culprit to `/app/answer.txt`

## Archive Extraction
Archive extraction is required, not optional.
The script MUST detect and extract .tar.gz, .gz, and .zip archives recursively into temporary directories.
Examples:

```bash
find /app/logs -name "*.tar.gz"
find /app/logs -name "*.zip"
find /app/logs -name "*.gz"

tar -xzf /app/logs/<archive>.tar.gz
unzip -q /app/logs/<archive>.zip
zcat /app/logs/<file>.gz
```

## Timestamp Normalization Example

``` bash
normalize_apache_timestamp() {
    echo "$1" | awk -F'[/: ]' '{
        months["Jan"]="01"; months["Feb"]="02"; months["Mar"]="03"
        months["Apr"]="04"; months["May"]="05"; months["Jun"]="06"
        months["Jul"]="07"; months["Aug"]="08"; months["Sep"]="09"
        months["Oct"]="10"; months["Nov"]="11"; months["Dec"]="12"
        printf "%s-%s-%sT%s:%s:%sZ\n", $3, months[$2], $1, $4, $5, $6
    }'
}
```

## Output Requirements
- The script must start with a bash shebang: `#!/bin/bash`
-   File: `/app/investigate.sh`
-   Must be executable
-   Must not modify `/app/logs`
-   Must produce one username into `/app/answer.txt`

## Investigation Data Files

Located in the log directory root (`/app/logs/`):

## manifest.json

Contains the crime details:
```json
{
  "crime_location": "server-room",
  "crime_time": "2024-01-15T14:30:00Z",
  "time_window_minutes": 15
}
```
## alibis.json

Contains each suspect's claimed location at the crime time:

```json
{
  "jsmith": {"location": "cafeteria", "time": "2024-01-15T14:30:00Z"},
  "mwilson": {"location": "home", "time": "2024-01-15T14:30:00Z"},
  "agarcia": {"location": "parking", "time": "2024-01-15T14:30:00Z"}
}
```

## Alibi Invalidation Logic

A suspect's alibi is invalidated when:

    They claim to be at location X (from /app/logs/alibis.json)
    But log evidence shows them at the crime_location (from /app/logs/manifest.json)
    Within the time_window_minutes of the crime_time

## Algorithm:
Read /app/logs/manifest.json to get crime_location, crime_time, time_window_minutes
Read /app/logs/alibis.json to get the list of suspects and their claimed locations
Parse ALL log files to extract: timestamp, username, location
For each suspect in alibis.json:
    Check if any log entry shows them at crime_location
    Within time_window_minutes before or after crime_time
    If so, their alibi is invalidated — they are the culprit
    Output the single suspect whose alibi was invalidated

## Time Window Check

A timestamp is within the window if:

    abs(log_timestamp - crime_time) <= time_window_minutes * 60 seconds

##  Example Investigation

Given:

    crime_location: "server-room"
    crime_time: "2024-01-15T14:30:00Z"
    time_window_minutes: 15

And alibis:

    jsmith claims: "cafeteria"
    robber claims: "home"

If logs show:

    2024-01-15T14:28:00Z,robber,server-room,badge-scan
    2024-01-15T14:30:00Z,jsmith,cafeteria,badge-scan

Then robber is the culprit because:

    robber claimed to be at "home"
    But logs show robber at "server-room" at 14:28:00
    Which is within 15 minutes of the crime time (14:30:00)
    jsmith's alibi is valid (logs confirm cafeteria location)

## Additional Notes
-   Must handle nested archives
-   Must use temporary extraction directories
-   Must clean up after execution
-   Must exit with non-zero status on errors


## Dynamic Output Rule

    The script must not hardcode or assume any username.
    It must dynamically identify the culprit by analyzing the actual log and JSON data provided in the input directory.
    If different data (culprits, locations, times) are provided in tests, the output in /app/answer.txt must change accordingly.

## Mandatory Data Parsing Flow
    The agent must:

        Read the actual crime_location, crime_time, and time_window_minutes from manifest.json.
        Extract suspects and claimed alibi locations from alibis.json.
        Use find to discover all files (including inside subdirectories and extracted archives).
        Use grep/awk/jq/sort to identify timestamps and users from every log format (CSV, JSON lines, JSON arrays, Apache logs).
        Correlate these to determine which suspect’s activity violates their alibi.
        Archive Handling
        The script must detect and recursively extract .tar.gz, .zip, and .gz archives to a temporary working directory (e.g., via mktemp -d), parse any logs found inside, and clean up temporary directories afterward. Extraction must not modify the original /app/logs structure.

##  Parsing Coverage
    The agent must include parsing logic for:

        CSV (skip header)
        JSON Lines format (.json with one object per line via jq -c .)
        JSON Arrays (jq -c '.[]')
        Apache combined logs (using awk to extract username, timestamp, and the path-based location).
        Timestamps
        All timestamps must be normalized to ISO 8601 (YYYY-MM-DDTHH:MM:SSZ) and compared numerically (in epoch seconds) for ± window checks.

## Error Handling (MANDATORY)

The script **MUST** exit with non-zero status when:

1. Log directory does not exist
2. Log directory contains no parseable log files
3. `manifest.json` is missing or invalid
4. `alibis.json` is missing or invalid

The script **MUST NOT** crash when:

1. Individual log lines are malformed
2. Empty lines are present in log files
3. Whitespace-only lines are present
4. Unknown file formats are encountered (skip them)

The script MUST safely skip malformed, partial, corrupted, or non-matching lines in ANY log format without crashing.
Malformed lines MUST NOT cause termination and MUST NOT invalidate the log set.

## Test Compatibility Requirement

    The script must pass scenarios in which:

        The culprit name, crime location, and crime time differ.
        Evidence appears in nested or archived logs.
        Only one suspect’s alibi is invalidated within the time window.
        Mixed log formats or JSON array formats appear together.

## Validation Rules

    No Hardcoding: Output must be 100% derived from input data
    Dynamic Analysis: Script must adapt to different culprits, locations, and times
    Full Tool Usage: All five commands must be executed, not just mentioned
    Clean Operation: No modifications to /app/logs
    Single Output: Exactly one username in /app/answer.txt

## MANDATORY: Apache Log Parsing Specification

The script **MUST** parse Apache Combined Log Format according to these exact rules:

### Apache Log Structure
Now explicitly required (not examples):
- 192.168.1.100 - username [15/Jan/2024:14:30:00 +0000] "GET /path HTTP/1.1" 200 1234

### Example Apache Log Line

192.168.1.100 - jsmith [15/Jan/2024:14:30:00 +0000] "GET /admin/console HTTP/1.1" 200 1234

The Apache username, timestamp, and location extraction rules are REQUIRED rules, not examples.
The script MUST extract:
Username -> exactly field 3
Timestamp -> exactly field 4, stripping brackets
Location -> first path segment of the URL, taken from $7
These are mandatory parsing rules the script must follow.

## REQUIRED Field Extraction Rules

**Username Extraction:**
- Extract space-separated field 3
- Example: `192.168.1.100 - jsmith [...]` → `jsmith`

**Timestamp Extraction:**
- Extract content inside `[...]` brackets
- Convert to ISO 8601 format
- Example: `[15/Jan/2024:14:30:00 +0000]` → `2024-01-15T14:30:00Z`

**Location Extraction:**
- Extract from the URL path in the request
- Take ONLY the first path segment (after first `/`, before second `/` or end)
- Example: `"GET /admin/console HTTP/1.1"` → `admin`

### MANDATORY Location Extraction from URL Path

The location **MUST** be extracted as the **first path segment only**:

- `GET /admin HTTP/1.1` → `admin`
- `GET /admin/console HTTP/1.1` → `admin`
- `GET /server-room/status HTTP/1.1` → `server-room`
- `GET /vault/door/lock HTTP/1.1` → `vault`
- `GET /parking/level2 HTTP/1.1` → `parking`

### Required Implementation Pattern (awk)

```bash
# Extract username (field 3), timestamp (field 4), and location (from request path)
awk '{
    username = $3
    # Remove the brackets from the timestamp field
    gsub(/\[|\]/, "", $4)
    timestamp = $4
    # Extract first path segment from request (field 7 is the path in "METHOD /path PROTOCOL")
    split($7, path_parts, "/")
    location = path_parts[2]  # First segment after leading /
    print timestamp, username, location
}'
```

## Apache Timestamp Conversion (MANDATORY)

Convert from: 15/Jan/2024:14:30:00
To ISO 8601: 2024-01-15T14:30:00Z

The month abbreviation MUST be converted:

Jan -> 01
Feb -> 02
Mar -> 03
Apr -> 04
May -> 05
Jun -> 06
Jul -> 07
Aug -> 08
Sep -> 09
Oct -> 10
Nov -> 11
Dec -> 12

## CRITICAL REQUIREMENTS (MANDATORY - NOT EXAMPLES)

### Apache Log Parsing - REQUIRED IMPLEMENTATION

The following Apache log parsing rules are **MANDATORY** and must be implemented exactly as specified:

**1. Username Extraction (REQUIRED):**
- MUST extract from space-separated field 3
- Input: `192.168.1.100 - jsmith [15/Jan/2024:14:30:00 +0000] "GET /admin HTTP/1.1" 200 1234`
- Output: `jsmith`

**2. Timestamp Extraction (REQUIRED):**
- MUST extract from field 4 (inside `[...]` brackets)
- MUST convert to ISO 8601 format: `YYYY-MM-DDTHH:MM:SSZ`
- Input: `[15/Jan/2024:14:30:00 +0000]`
- Output: `2024-01-15T14:30:00Z`

**3. Location Extraction (REQUIRED):**
- MUST extract the first path segment from the URL in field 7
- MUST strip leading `/` and take only the first segment before any subsequent `/`
- Input: `"GET /admin/console HTTP/1.1"` → Output: `admin`
- Input: `"GET /server-room/status HTTP/1.1"` → Output: `server-room`

**4. Month Conversion (REQUIRED):**

Jan=01, Feb=02, Mar=03, Apr=04, May=05, Jun=06
Jul=07, Aug=08, Sep=09, Oct=10, Nov=11, Dec=12


### Archive Extraction - REQUIRED IMPLEMENTATION

The script **MUST** implement archive extraction as follows:

**1. Detection (REQUIRED):**
- MUST use `find` to locate all `.tar.gz`, `.zip`, and `.gz` files

**2. Extraction (REQUIRED):**
- MUST extract archives to a temporary directory created with `mktemp -d`
- MUST handle nested archives (archives containing archives)
- MUST use: `tar -xzf` for `.tar.gz`, `unzip -q` for `.zip`, `zcat` for `.gz`

**3. Cleanup (REQUIRED):**
- MUST remove temporary directories after processing
- MUST NOT modify the original `/app/logs` directory

**4. Recursive Processing (REQUIRED):**
- After extracting an archive, MUST check extracted contents for additional archives
- MUST extract and process any nested archives found

## STRICT REQUIREMENTS (ALL MANDATORY)

1. **JSON files may be arrays OR lines** — always try `jq '.[]' 2>/dev/null` first, then fall back to line-by-line parsing
2. **Archives MUST be extracted** to `mktemp -d` temp directories, nested archives re-checked, temp dirs cleaned up after
3. **Malformed log lines MUST be skipped silently** — never crash on bad input; suppress errors with `2>/dev/null`

## ZIP Archive Handling (CRITICAL)

ZIP files require special handling. The script MUST:

1. **Find all zip files:** `find "$LOG_DIR" -name "*.zip"`
2. **Extract to temp directory:** `unzip -q -o "$zipfile" -d "$TEMP_DIR"`
3. **Process extracted files:** After extraction, parse any log files found inside

**Working example:**
```bash
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Extract all zip files
find "$LOG_DIR" -name "*.zip" | while read zipfile; do
    unzip -q -o "$zipfile" -d "$TEMP_DIR"
done

find "$LOG_DIR" "$TEMP_DIR" -type f \
    \( -name "*.json" -o -name "*.csv" -o -name "*.log" \) | while read logfile; do
    # parse logfile...
done
```

## Output Integrity
    /app/answer.txt must contain exactly one trimmed line — the username of the culprit only.