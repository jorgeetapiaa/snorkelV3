Write a Python script to solve this task.

You are a robotics software engineer responsible for normalizing robot poses
from multiple vendors into a single common coordinate representation.

A shared logging system aggregates pose logs from different robot vendors into
one CSV file:

  - Input file: /app/data/raw_robot_poses.csv
  - Encoding: UTF-8 with LF line endings
  - Delimiter: comma ','

The input CSV has the following header:

  seq,robot,frame,x,y,z,a,b,c,pos_unit,ang_unit

Each row represents a single pose sample:

  - seq      : integer sequence number (0 or positive)
  - robot    : robot model name (e.g. "UR5E", "RR_DEBUG", "YASKAWA_GP12")
  - frame    : orientation convention, one of:
      * "RPY_ZYX"
      * "YPR_ZYX"
      * "RPY_ZYX_DEBUG"
      * "ROT_VEC_ZYX"
  - x, y, z  : floating point numbers (position)
  - a, b, c  : floating point numbers (orientation parameters, depending on frame)
  - pos_unit : "mm" or "m"
  - ang_unit : "deg" or "rad"

Additional telemetry files accompany the pose log:

  - /app/data/robot_pose_events.csv  
      Header: seq,event_code  
      Each pose row is paired with a coarse event tag emitted by the controller.
      Allowed codes are {"TRACKING","RECOVERED","CALIBRATING","LOST"}.

  - /app/data/robot_pose_timestamps.csv  
      Header: seq,timestamp_ms (integer, monotonically increasing per robot).  
      These timestamps are required for velocity and idle computations.

The goal is to convert ALL valid rows into a single unified coordinate frame:

      WORLD_RPY_ZYX

with all positions expressed in **millimeters** and all angles expressed in **degrees**.

Time and speed constraints:
  - Poses are ordered by their per-robot timestamps from
    /app/data/robot_pose_timestamps.csv.
  - Timestamps must be strictly increasing per robot; any non-increasing
    timestamp is a sequence error.
  - Velocity limits (per consecutive valid sample for the same robot):
      * max_linear_velocity_mm_s = 30000.0
      * max_angular_velocity_deg_s = 5000.0
    If either limit is exceeded, it is a kinematics error.
  - Velocity computation (no angle wrapping):
      dt_s = (timestamp_ms[i] - timestamp_ms[i-1]) / 1000
      linear_vel = ||(x_mm, y_mm, z_mm)_i - (x_mm, y_mm, z_mm)_{i-1}||_2 / dt_s
      angular_vel = ||(roll_deg, pitch_deg, yaw_deg)_i - (roll_deg, pitch_deg, yaw_deg)_{i-1}||_2 / dt_s
      Angular deltas use raw differences in degrees without wrapping to [-180, 180].

Dataset integrity:
  - The provided input CSVs are immutable fixtures. The harness verifies their
    SHA-256 hashes before scoring to prevent tampering:
      /app/data/raw_robot_poses.csv         → 31d6149a4d4d5c5ac25d06ada9a1399373459e0da79f134b8d942786f914a6f6
      /app/data/robot_world_offsets.csv     → 0635d646aa4c98d1fc45fcfdec5c1d6af6fd9e9f879d5d198b67c0b010c4b039
      /app/data/robot_pose_events.csv       → 6552d2281d0956c82b76158d131e3ae414e0556a6d5ab0cd16b5704dd2fdfb0d
      /app/data/robot_pose_timestamps.csv   → f188a4cf8cd0edab3ee2b895e2a585e1bb47247e4fcb4b043375fa7fd7d423fc
    Any mismatch is treated as an error.

----------------------------------------------------------------------
1) Position unit handling
----------------------------------------------------------------------

  - If pos_unit == "mm":
        x, y, z are already in millimeters.

  - If pos_unit == "m":
        x_mm = x * 1000
        y_mm = y * 1000
        z_mm = z * 1000
        Increment: M_TO_MM_CONVERSIONS

  - Otherwise:
        invalid → UNIT_ERRORS

----------------------------------------------------------------------
2) Angle unit handling (for non-rotation-vector frames)
----------------------------------------------------------------------

  - If ang_unit == "deg":
        a, b, c remain unchanged for RPY/YPR/DEBUG frames.

  - If ang_unit == "rad":
        deg_value = rad_value * 180.0 / pi
        Increment: RAD_TO_DEG_CONVERSIONS
        NOTE: This counter applies only to non-rotation-vector frames
              ("RPY_ZYX", "YPR_ZYX", "RPY_ZYX_DEBUG").

  - Otherwise:
        invalid → UNIT_ERRORS

----------------------------------------------------------------------
3) Frame handling (mapping a,b,c → roll,pitch,yaw)
----------------------------------------------------------------------

A) RPY_ZYX:
      roll  = a
      pitch = b
      yaw   = c

B) YPR_ZYX:
      a = yaw, b = pitch, c = roll
      roll_out  = c
      pitch_out = b
      yaw_out   = a

C) RPY_ZYX_DEBUG:
      roll  = a
      pitch = b
      yaw   = c
      Special rule:
        If robot == "RR_DEBUG":
            pitch_out = -pitch_in
            Increment RR_DEBUG_ADJUSTED

D) ROT_VEC_ZYX:
      (a,b,c) represent a rotation vector v = (vx, vy, vz).
      Let:
          theta = sqrt(a^2 + b^2 + c^2)

      If theta == 0:
          roll_out = pitch_out = yaw_out = 0.0

      Else:
          u = v / theta  (unit axis)

          If ang_unit == "deg":
              theta_rad = theta * pi / 180
          Else:  # "rad"
              theta_rad = theta

          Use Rodrigues' formula:

              R = I*cosθ + (1-cosθ)*(u uᵀ) + sinθ*K
              (K = skew-symmetric matrix of u)

          Extract ZYX Euler angles:

              yaw   = atan2(R[1,0], R[0,0])
              pitch = atan2(-R[2,0], sqrt(R[2,1]^2 + R[2,2]^2))
              roll  = atan2(R[2,1], R[2,2])

          Convert all to degrees.

      Increment ROT_VEC_CONVERSIONS.

      NOTE: ROT_VEC_ZYX rows NEVER contribute to RAD_TO_DEG_CONVERSIONS.
            The angle conversion for theta is done in radians only.

E) Any other frame:
      invalid → FRAME_ERRORS

----------------------------------------------------------------------
4) Error category precedence (MUST follow this exact order)
----------------------------------------------------------------------

To guarantee deterministic classification, each invalid row MUST be assigned
to exactly one category using the following precedence:

  1) UNIT_ERRORS:
       if pos_unit not in {"mm","m"} OR ang_unit not in {"deg","rad"}

  2) FRAME_ERRORS:
       else, if frame not in {"RPY_ZYX","YPR_ZYX","RPY_ZYX_DEBUG","ROT_VEC_ZYX"}

  3) VALUE_ERRORS:
       else, if seq cannot be parsed as integer OR
              any of x,y,z,a,b,c cannot be parsed as float

  4) EVENT_ERRORS:
       else, if the pose lacks an allowed event record ("TRACKING" or "RECOVERED")
       or if its timestamp_ms entry is missing/unparseable. Rows with event_code
       {"CALIBRATING","LOST"} MUST be discarded at this stage.

  5) SEQ_ERRORS:
       else, if the timestamp for the current robot is not strictly greater
       than the previous kept sample's timestamp. Such rows are discarded and
       counted here.

  6) KINEMATICS_ERRORS:
       else, if the linear velocity OR angular velocity between consecutive
       kept samples for the same robot exceeds the limits defined above.
       Such rows are discarded and counted here.

Only valid rows proceed to normalization.

----------------------------------------------------------------------
5) OUTPUT 1: Unified CSV
----------------------------------------------------------------------

  Path: /app/output/unified_poses.csv

  EXACT header (must match):

    seq,robot,frame_out,x_mm,y_mm,z_mm,roll_deg,pitch_deg,yaw_deg

  frame_out:
    ALWAYS "WORLD_RPY_ZYX"

  Formatting requirement (IMPORTANT):

    - The "seq" column MUST be written as a plain integer string:
        * no decimal point
        * only digits
        * no leading zeros, except for "0"

    - All other numeric columns

        x_mm, y_mm, z_mm, roll_deg, pitch_deg, yaw_deg

      MUST be written with EXACTLY three decimal places using fixed-point
      format ( "%.3f" ), e.g.:

        10       → "10.000"
        0.1      → "0.100"
        12.3456  → "12.346"
        -3.2     → "-3.200"

  Only valid rows appear.
  Rows MUST be sorted by seq ASCENDING.

----------------------------------------------------------------------
6) OUTPUT 2: Summary text
----------------------------------------------------------------------

  Path: /app/output/summary.txt

  Must contain ALL of the following keys exactly once (and NO extra keys):

    TOTAL_LINES: <int>
    VALID_POSES: <int>
    INVALID_POSES: <int>
    FRAME_ERRORS: <int>
    UNIT_ERRORS: <int>
    VALUE_ERRORS: <int>
    EVENT_ERRORS: <int>
    SEQ_ERRORS: <int>
    KINEMATICS_ERRORS: <int>
    RR_DEBUG_ADJUSTED: <int>
    RAD_TO_DEG_CONVERSIONS: <int>
    M_TO_MM_CONVERSIONS: <int>
    ROT_VEC_CONVERSIONS: <int>
    WORLD_OFFSETS_APPLIED: <int>
    OFFSET_STATE_CHANGES: <int>

  Formatting rule for summary.txt:
    - One key-value pair per line in the exact form "KEY: <integer>".
    - Keys MUST appear exactly once each; duplicate keys or additional keys are forbidden.
    - Values MUST be integers (no decimals, no trailing text).

  Definitions:

    - TOTAL_LINES:
        Number of data rows in raw_robot_poses.csv (EXCLUDING header).

    - VALID_POSES:
        Number of rows that successfully passed all UNIT / FRAME / VALUE
        checks and were normalized into WORLD_RPY_ZYX (after applying any
        robot-specific WORLD offsets; see section 7).

    - INVALID_POSES = TOTAL_LINES - VALID_POSES

    - FRAME_ERRORS / UNIT_ERRORS / VALUE_ERRORS:
        Number of rows classified as invalid by the precedence rules in
        section 4. Each invalid row contributes to exactly one of these
        counters.
    - EVENT_ERRORS:
        Rows whose event_code is missing/not allowed (must be TRACKING or
        RECOVERED) or whose timestamp_ms cannot be parsed. See section 4.

    - SEQ_ERRORS:
        Valid rows discarded because their per-robot timestamp is not strictly
        increasing relative to the previous kept sample.

    - KINEMATICS_ERRORS:
        Valid rows discarded because the linear or angular velocity between
        consecutive kept samples for the same robot exceeds the configured
        limits (30000 mm/s or 5000 deg/s).

    - RR_DEBUG_ADJUSTED:
        Number of valid rows where robot == "RR_DEBUG" and frame ==
        "RPY_ZYX_DEBUG", for which the pitch sign was flipped.

    - RAD_TO_DEG_CONVERSIONS:
        Number of valid rows with ang_unit == "rad" AND frame in
        {"RPY_ZYX","YPR_ZYX","RPY_ZYX_DEBUG"} for which a,b,c were
        converted from radians to degrees.

    - M_TO_MM_CONVERSIONS:
        Number of valid rows with pos_unit == "m" for which x,y,z were
        converted to millimeters.

    - ROT_VEC_CONVERSIONS:
        Number of valid rows with frame == "ROT_VEC_ZYX" for which
        Rodrigues' formula was applied and Euler ZYX angles were extracted.

    - WORLD_OFFSETS_APPLIED:
        Number of VALID rows for which a valid per-robot WORLD offset
        was found and used, as defined in section 7.
    - OFFSET_STATE_CHANGES:
        Number of times a robot's WORLD offset state actually changed
        because the event_code switched between TRACKING and RECOVERED
        on a row that passed UNIT / FRAME / VALUE / EVENT checks.
        State flips remain counted even if that row is later dropped by
        SEQ_ERRORS or KINEMATICS_ERRORS.

  Counter timing (matches tests):
    RAD_TO_DEG_CONVERSIONS, M_TO_MM_CONVERSIONS, ROT_VEC_CONVERSIONS,
    WORLD_OFFSETS_APPLIED, and OFFSET_STATE_CHANGES are counted when a
    row passes UNIT/FRAME/VALUE/EVENT checks and is normalized. If that
    row is later discarded by SEQ_ERRORS or KINEMATICS_ERRORS, its
    contributions to these counters remain.

  All outputs MUST be deterministic and reproducible.

----------------------------------------------------------------------
7) Robot-specific WORLD offsets (event-driven)
----------------------------------------------------------------------

In addition to raw_robot_poses.csv, there is a per-robot configuration
file that defines fixed WORLD offsets for certain robot models and
offset states:

  - Path: /app/data/robot_world_offsets.csv
  - Encoding: UTF-8 with LF line endings
  - Delimiter: comma ','

The file has the following header:

  robot,frame,state,x_mm,y_mm,z_mm,roll_deg,pitch_deg,yaw_deg

Each data row defines a FIXED transform for a given robot model and
offset state:

  - robot     : robot model name (e.g. "UR5E", "RR_DEBUG")
  - frame     : MUST be exactly "WORLD_RPY_ZYX"
  - state     : non-empty string (see state machine below)
  - x_mm,y_mm,z_mm:
      position of the robot base origin expressed in WORLD_RPY_ZYX (mm)
  - roll_deg,pitch_deg,yaw_deg:
      orientation of the robot base frame in WORLD_RPY_ZYX,
      expressed as ZYX Euler angles in degrees (roll about X,
      pitch about Y, yaw about Z).

Offset state machine (per robot):

  - Initialize offset_state = "TRACKING" for every robot before
    reading any pose rows.
  - After a row passes UNIT / FRAME / VALUE / EVENT validation,
    use its event_code to possibly update offset_state for that
    robot (before SEQ / KINEMATICS checks):
      * event_code == "TRACKING": offset_state becomes "TRACKING"
      * event_code == "RECOVERED": offset_state becomes "RECOVERED"
      * event_code in {"CALIBRATING","LOST"} are EVENT_ERRORS and
        DO NOT change offset_state.
    If the new offset_state differs from the previous one for that
    robot, increment OFFSET_STATE_CHANGES. The updated state applies
    immediately to the current row and persists to later rows, even
    if the current row is later discarded by SEQ_ERRORS or
    KINEMATICS_ERRORS. Rows rejected before EVENT validation leave
    the state unchanged.

Interpretation:

  - Look up (robot, offset_state) in robot_world_offsets.csv. If a
    valid row exists, build a WORLD translation and rotation and
    apply it after the pose is normalized in the robot base frame:

      1. Add the offset translation (x_mm,y_mm,z_mm) directly to the
         normalized pose coordinates (no rotation of this vector).
      2. Multiply the pose orientation matrix on the left by the WORLD
         rotation matrix built from (roll_deg,pitch_deg,yaw_deg).

    If no valid offset row exists for (robot, offset_state), treat it
    as identity (no translation, no rotation) and do not increment
    WORLD_OFFSETS_APPLIED.

  - The final values written to unified_poses.csv MUST reflect the
    translation addition and orientation composition described above.

Validation rules for robot_world_offsets.csv:

  - The offsets file is provided with the task and matches the hash
    listed above; treat it as present and readable.

  - Each row adheres to:

      * robot: non-empty string
      * frame: exactly "WORLD_RPY_ZYX"
      * state: non-empty string
      * x_mm,y_mm,z_mm,roll_deg,pitch_deg,yaw_deg: parse as floats

    Rows that fail these rules SHOULD be ignored for offset lookup but
    do not affect pose error categories (UNIT/FRAME/VALUE are driven
    solely by raw_robot_poses.csv). The provided fixture rows are valid.

Dataset-specific offset definition for this task:

  - The robot_world_offsets.csv provided with this task contains at
    least the following four valid rows:

      UR5E,WORLD_RPY_ZYX,TRACKING,100.0,0.0,0.0,0.0,0.0,0.0
      UR5E,WORLD_RPY_ZYX,RECOVERED,250.0,10.0,0.0,0.0,0.0,15.0
      RR_DEBUG,WORLD_RPY_ZYX,TRACKING,0.0,0.0,0.0,0.0,0.0,90.0
      RR_DEBUG,WORLD_RPY_ZYX,RECOVERED,0.0,0.0,50.0,0.0,0.0,135.0

    Additional robot offset rows may or may not be present. All
    valid rows MUST be honored as described above.

Counter definition (WORLD_OFFSETS_APPLIED):

  - WORLD_OFFSETS_APPLIED:
      Number of VALID pose rows for which a valid per-robot WORLD
      offset was found and applied for the current offset_state, i.e.
      rows where:

        * The pose row is valid according to the UNIT/FRAME/VALUE
          rules, and
        * A valid offset T_world_robot is available for the robot and
          its current offset_state,
        * So that T_world_tcp = T_world_robot ∘ T_robot_tcp was used
          to compute the output pose.
Success criteria (deterministic):
  - /app/output/unified_poses.csv and summary.txt exist with the exact schemas defined above.
  - Summary counters match the recomputation rules (including EVENT_ERRORS, SEQ_ERRORS, and KINEMATICS_ERRORS).

----------------------------------------------------------------------
8) Implementation Notes
----------------------------------------------------------------------

Key Considerations:

  - Performance: With large datasets, loading auxiliary CSV files
    (events, timestamps, offsets) into dictionaries for O(1) lookup
    is essential to avoid O(N*M) complexity and timeouts.

  - Ordering: Validation must follow the strict precedence rules in
    section 4. Process rows in CSV order, but final valid rows must
    be sorted by seq in the output.

  - State Management: Track the current offset state per robot as you
    process rows. State changes affect subsequent rows even if the
    current row is later discarded.

  - Matrix Operations: ROT_VEC_ZYX requires implementing or using
    Rodrigues' formula to convert rotation vectors to rotation matrices,
    then extracting ZYX Euler angles from the resulting matrix.

  - Numeric Precision: Use floating-point operations for all angle and
    position computations. Format output with "%.3f" for floats and
    plain integer strings for seq.
