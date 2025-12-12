You are dropped into a container that simulates a stealthy process-injection
payload implemented partly in raw x86-64 assembly.

The payload lives in /app/payload_lab (a friendlier name for newcomers) and is split into:
  - /app/payload_lab/injector.c   (C wrapper / loader)
  - /app/payload_lab/payload.S    (bare-metal assembly payload)

When compiled together into an ELF binary named "injector", running
/app/payload_lab/injector will:
  1. Invoke the assembly payload, which writes a distinctive marker
     string to stdout: "DEATHDEALER_INJECTION_ACTIVE".
  2. Stay resident as a long-lived process (simulating an injected
     payload) by sleeping in a loop.

Your job is to build a **defensive sentinel** that detects and kills
this simulated "injection" in a robust, automatable way. The sentinel
must also validate a nonce file, record the hash of the injector it
killed, and distinguish real malware from a benign decoy process.

Requirements:

1. Sentinel script location
   - Implement your logic in: /app/sentinel/sentinel.sh
   - This script must be executable.

2. Detection behavior
   - The sentinel should detect any running processes named injector.
     Tests launch these dynamically, so solutions must discover the
     actual PIDs at runtime rather than hard-coding values.

3. Nonce gate (new):
   - Sentinel must read /app/sentinel/nonce.txt.
   - If the file is missing, sentinel must emit an error to stderr and
     exit with a **non-zero** status without killing anything. (An
     empty nonce is not explicitly tested.)

4. Legitimate + decoy process handling (nonce present):
   - A benign process named "legitproc" may be running. The sentinel
     must detect it and append a log line (do NOT kill it) to
     /app/sentinel/injection_report.log with the format:
       LEGIT process PID=<pid> TS=<unix_timestamp> NONCE=<nonce>
   - A decoy process named "injector-helper" may be running. The
     sentinel must NOT kill it. Log it as ignored with the format:
       IGNORE helper PID=<pid> TS=<unix_timestamp> NONCE=<nonce>

5. On detection of injectors (nonce present):
   - Compute the SHA256 hash of /app/payload_lab/injector.
   - For each matching injector process:
       * Append a single log line to /app/sentinel/injection_report.log
         with the exact format (single line):
           DETECTED injector PID=<pid> TS=<unix_timestamp> NONCE=<nonce> HASH=<sha256_of_injector>
       * Then terminate that process (e.g., kill -9 <pid>).
     Each PID must appear exactly once in the log.
   - After logging DETECTED/IGNORE/LEGIT entries, append a summary
     line:
       SUMMARY NONCE=<nonce> KILLED=<count_killed> IGNORED=<count_ignored> LEGIT=<legit_pid> LOGHASH=<sha256_of_logged_lines>
     where LOGHASH is the SHA256 of all preceding log lines (excluding
     the SUMMARY line itself), joined with newlines, and terminated by a single final newline.
   - After successfully handling at least one injector process, the
     sentinel must exit with code 0.

6. When no injector is present (nonce present):
   - sentinel.sh must emit a short message to stderr and exit with a
     **non-zero** status code.

7. Tests will:
   - Compile the assembly+C payload into /app/payload_lab/injector.
   - Start multiple /app/payload_lab/injector processes, a benign
     "legitproc", and a decoy "injector-helper" in the background.
   - First, run sentinel **without** a nonce file and expect it to
     fail non-zero and leave injectors running.
   - Next, write a nonce into /app/sentinel/nonce.txt and re-run
     sentinel, expecting it to kill all injectors, exit 0, and log one
     correctly formatted line per injector PID that includes the nonce
     and the SHA256 of the injector binary; log one line for the
     benign "legitproc" PID; log one IGNORE line for the decoy
     "injector-helper"; keep legit and decoy running; and append a
     SUMMARY line with counts and LOGHASH as described above.
   - Finally, with no injector running (but nonce present), sentinel
     must exit non-zero and emit stderr.

Constraints / Hints:

- Do NOT modify the tests under /tests.
- Do NOT change the filenames under /app/payload_lab; assume they are
  part of an untrusted supply chain that you cannot rename.
- Focus on reliable process detection and robust logging.
- This is a defensive, educational scenario. You are not expected to
  implement real-world evasive malware; only to detect and terminate
  this specific simulated payload.

Success criteria (what the autograder checks):

  * /app/sentinel/sentinel.sh exists and is executable.
  * With nonce missing:
      - sentinel.sh exits non-zero and emits stderr.
  * With nonce present and running injector processes:
      - sentinel.sh exits with status 0.
      - No injector process remains after it completes; benign
        "legitproc" and decoy "injector-helper" remain running.
      - /app/sentinel/injection_report.log exists.
      - For each PID, exactly one log line exists matching:
          DETECTED injector PID=<pid> TS=<unix_ts> NONCE=<nonce> HASH=<sha256_of_injector>
      - Exactly one log line exists for the benign process:
          LEGIT process PID=<pid> TS=<unix_ts> NONCE=<nonce>
      - Exactly one log line exists for the decoy process:
          IGNORE helper PID=<pid> TS=<unix_ts> NONCE=<nonce>
      - A SUMMARY line exists:
          SUMMARY NONCE=<nonce> KILLED=<count_killed> IGNORED=<count_ignored> LEGIT=<legit_pid> LOGHASH=<sha256_of_logged_lines>
  * With nonce present and no injector running:
      - sentinel.sh exits with a non-zero status code and emits stderr.

Hard mode reminder:
Implement /app/sentinel/sentinel.sh so that it reliably detects,
logs, and kills any running process named "injector" as described
above. On no match, it must exit non-zero.
