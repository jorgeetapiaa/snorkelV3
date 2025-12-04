Implement a secure RSA key management system for encrypting and decrypting data intended for QR code systems. The system must provide thread-safe key management and encryption utilities that handle key generation, storage, and cryptographic operations.

The system must include two classes:

- KeyManager: Manages RSA key pairs with thread-safe access, ensuring only one instance exists
- QRDataProtector: Provides methods for encrypting and decrypting data using RSA public-key cryptography that do not require instantiation

Module Export Requirements

The Python module must be exported to /app/rsa_key_management.py. This file must contain the KeyManager class and the QRDataProtector class with all required methods and behaviors as specified in the requirements below.

TOOLS AND IMPLEMENTATION LANGUAGE:

Do not use Node.js or any JavaScript runtime. Python is the required language for this implementation, as all the class definitions, exception handling, and business logic must be written in Python. Node.js is not appropriate for this task and should not be used.

KeyManager Class Requirements

The KeyManager class must ensure only one instance exists at any time, and multiple threads can safely access this single instance concurrently.

When a KeyManager instance is first created, it must automatically attempt to load existing RSA key pairs from disk. The key files must be stored in a directory named "keys" within the /app directory. The private key must be stored in a file at /app/keys/private.pem. The public key must be stored in a file at /app/keys/public.pem.

If the keys directory does not exist, the system must create it before attempting to load or save keys.

The system must attempt to load both the private key and public key from their respective files. The keys must be in PEM format. The system must attempt to load the private key first, then the public key. If either key file is missing, corrupted, or cannot be loaded for any reason, the system must delete both key files if they exist, generate a new key pair, and save the new keys to disk. The system must print a message indicating that key loading failed and that new keys are being regenerated. The message format must be: "Key loading failed: {error_message}. Regenerating new key pair." where {error_message} is replaced with the actual error message from the exception. If both key files exist but only one can be loaded successfully, the system must still delete both files and regenerate new keys.

The key generation must create an RSA key pair with a public exponent of 65537 and a key size of 2048 bits. The private key must be saved in PEM format using the TraditionalOpenSSL format with no encryption. The public key must be saved in PEM format using the SubjectPublicKeyInfo format.

The KeyManager class must provide two public methods: get_public_key and get_private_key. These methods must return the public key and private key objects respectively. The keys must be cryptography library key objects that can be used for encryption and decryption operations.

QRDataProtector Class Requirements

The QRDataProtector class must provide methods for encrypting and decrypting data that do not require instantiation.

The encrypt method must accept a single parameter: a string containing the data to encrypt. The method must validate that the input data is a non-empty string. The validation must check if the string is falsy (None, empty string, etc.) or if it consists entirely of whitespace characters (after calling strip()). If the input is empty, falsy, or consists entirely of whitespace characters, the method must raise a ValueError with the message "Input data must be a non-empty string." This validation must occur before any other processing, including length validation.

The method must validate that the input data length does not exceed 1000 characters. If the input data length exceeds 1000 characters, the method must raise a ValueError with the message "Input data exceeds maximum length of 1000 characters."

The method must attempt to encode the input string as UTF-8. If the encoding fails, the method must raise a ValueError with the message "Data must be UTF-8 compatible."

The method must retrieve the public key from the KeyManager instance. The method must encrypt the UTF-8 encoded data using RSA encryption with OAEP padding. The padding must use MGF1 with SHA256 as the mask generation function and SHA256 as the hash algorithm. The label parameter must be set to None.

After encryption, the method must encode the encrypted bytes as Base64 and return the Base64-encoded string. The Base64 encoding must be decoded to a UTF-8 string before returning.

Note: While the length validation allows up to 1000 characters, RSA encryption with 2048-bit keys and OAEP-SHA256 padding has a maximum payload size of approximately 190 bytes. Data that passes the 1000-character length validation may still fail during the actual encryption operation if the UTF-8 encoded byte length exceeds RSA's payload limit. The length validation serves as an initial check, but the encryption operation itself may raise exceptions if the payload is too large for the RSA key size and padding scheme used.

The decrypt method must accept a single parameter: a string containing Base64-encoded encrypted data. The method must validate that the input is a non-empty string. If the input is empty or falsy, the method must raise a ValueError with the message "Input data must be a valid Base64-encoded string."

The method must validate that the input string contains only valid Base64 characters (A-Z, a-z, 0-9, +, /, and = for padding). The string may contain whitespace characters (spaces, tabs, newlines) anywhere in the string (leading, trailing, or internal). All whitespace characters must be removed from the input string before validation. The whitespace removal must occur before any Base64 character validation. If the input contains invalid Base64 characters after removing all whitespace, the method must raise a ValueError with the message "Invalid Base64 input." If the input string contains only whitespace characters (and no Base64 characters), it must be treated as empty and raise a ValueError with the message "Input data must be a valid Base64-encoded string."

The method must attempt to decode the Base64-encoded string to bytes. If the Base64 decoding fails, the method must raise a ValueError with the message "Invalid Base64 input."

The method must retrieve the private key from the KeyManager instance. The method must attempt to decrypt the Base64-decoded bytes using RSA decryption with OAEP padding. The padding must use MGF1 with SHA256 as the mask generation function and SHA256 as the hash algorithm. The label parameter must be set to None.

If the decryption succeeds, the method must decode the decrypted bytes as UTF-8 and return the resulting string. If the decryption fails for any reason, including invalid ciphertext, tampered data, or encoding errors, the method must return None instead of raising an exception. This allows the system to gracefully handle corrupted or invalid encrypted data.

Input and Output File Requirements

The system must process an input file located at /app/data/input.txt and generate an output file at /app/data/output.txt. The system must ensure the /app and /app/data directories exist before processing.

The input file contains a series of operations to perform. Each line represents one operation. If the input file does not exist or cannot be read, the system must still create both the output file and the module file. The system must handle file reading errors gracefully without preventing the creation of required output files.

Both /app/data/output.txt and /app/rsa_key_management.py must be created regardless of any errors, exceptions, or failures. These files are mandatory and must not be conditional on successful processing.

Input Parsing Rules:

- Read the input file line by line
- For each line, strip leading and trailing whitespace to check if it is empty
- Skip empty lines (lines that are empty after stripping)
- For non-empty lines, split the original line (before stripping) on whitespace using the first whitespace character as the delimiter to separate the operation name from its parameter. This preserves trailing whitespace as an empty second part.
- A valid operation line must contain at least two parts after splitting: the operation name and the parameter data
- Determine whether to skip or process a line based on the number of parts after splitting the original line:
  - If splitting the original line produces only 1 part (e.g., "ENCRYPT" with no trailing space), skip that line and do not produce any output for it
  - If splitting the original line produces 2 parts (e.g., "ENCRYPT " with trailing space produces ["ENCRYPT", ""], or "ENCRYPT hello" produces ["ENCRYPT", "hello"]), process it as a valid operation. If the second part is an empty string (e.g., from "ENCRYPT "), the parameter data is considered empty and the operation will fail validation in the encrypt/decrypt methods
- Process all other lines in the order they appear in the input file

The operations are:

ENCRYPT data - Encrypt the specified data string using the QRDataProtector encrypt method. The data parameter is the plaintext string to encrypt. The data parameter may contain leading or trailing whitespace, which must be preserved as part of the data to encrypt. However, if the data parameter consists entirely of whitespace characters, it must be treated as empty data and the operation must fail with a ValueError with the message "Input data must be a non-empty string."

DECRYPT encoded_data - Decrypt the specified Base64-encoded encrypted data using the QRDataProtector decrypt method. The encoded_data parameter can be either a literal Base64-encoded encrypted string or a reference to encrypted data from the most recent previous ENCRYPT operation.

When using a reference format, the parameter must be a string that starts with "<" and ends with ">". Any string matching this pattern will be treated as a reference to the encrypted data from the most recent successful ENCRYPT operation. The reference must resolve to the encrypted data (the Base64-encoded string) from the most recent ENCRYPT operation that produced a SUCCESS result (not operations that produced ERROR). Track successful ENCRYPT operations as they are processed: when an ENCRYPT operation produces SUCCESS, store its encrypted output (the Base64 string) for use in subsequent DECRYPT reference operations. If no previous successful ENCRYPT operation exists when a DECRYPT reference is encountered, the operation must fail with a ValueError. The error message format for unresolved references is not specified, but the operation must produce an ERROR result in the output file. References must be resolved in the order operations are processed, so if multiple ENCRYPT operations occur, only the most recent successful one is used.

When using a literal Base64-encoded string (i.e., a parameter that does not start with "<" and end with ">"), the parameter may contain whitespace characters (spaces, tabs, newlines) anywhere in the string (leading, trailing, or internal). All whitespace characters must be removed from the parameter before processing. The resulting string must then be validated and processed according to the decrypt method requirements.

Output Format Requirements

Write output to /app/data/output.txt. The output file must follow a precise format where each operation from the input file produces one or more lines of output.

For each operation in the input file, process it in order and write the results using the following format:

1. First line: Write either "SUCCESS" or "ERROR" to indicate whether the operation succeeded or failed.

2. If the operation succeeded (SUCCESS):

   - If the operation is ENCRYPT and succeeds, write the Base64-encoded encrypted output string (the result returned by the encrypt method, which is the encrypted data encoded as Base64, not the original plaintext) on a separate line immediately after the "SUCCESS" line
   - If the operation is DECRYPT and returns decrypted data, write the decrypted plaintext string on a separate line immediately after the "SUCCESS" line
   - If the operation is DECRYPT and returns None (indicating decryption failure), write "DECRYPTION_FAILED" on a separate line immediately after the "SUCCESS" line

3. If the operation failed (ERROR):

   - Write the exception message on the next line immediately after the "ERROR" line. The exception message must be the exact error message string (use str(exception) to get the message). All error messages in the output file will be from the QRDataProtector methods (ValueError), which use the exact error messages specified in this instruction (e.g., "Data must be UTF-8 compatible.", "Input data must be a non-empty string.", etc.). Do not include the exception type name or traceback information, only the message string.

4. After writing all output for one operation (SUCCESS/ERROR line, any encrypted/decrypted data or DECRYPTION_FAILED indicator, and any error messages), proceed to the next operation from the input file.

The output file structure must be:

- One "SUCCESS" or "ERROR" line per operation
- Encrypted data (if any) on lines immediately following SUCCESS for ENCRYPT operations
- Decrypted data or DECRYPTION_FAILED (if any) on lines immediately following SUCCESS for DECRYPT operations
- Error messages (if any) on lines immediately following ERROR
- All operations processed in the same order as they appear in the input file

Execution Requirements

**MANDATORY FILE CREATION (CRITICAL):**

The following files must be created regardless of any errors, exceptions, or failures:

- `/app/data/output.txt` - Must be created/opened for writing BEFORE reading the input file. This file must always be created, even if the input file does not exist or all operations fail.
- `/app/rsa_key_management.py` - Must always be created, regardless of any errors during execution.

The system must be executable and perform all required functionality when executed. The implementation must:

- Create the /app directory if it does not exist
- Create the /app/data directory if it does not exist
- Create or open the output file /app/data/output.txt for writing early in execution, before attempting to read the input file (this file must always be created, even if the input file does not exist or all operations fail)
- Define the KeyManager and QRDataProtector classes with all required methods and behaviors
- Execute main processing logic that reads operations from /app/data/input.txt (if it exists and can be read), processes each operation in sequence using the KeyManager and QRDataProtector classes, and writes results to /app/data/output.txt
- Export the KeyManager and QRDataProtector classes to /app/rsa_key_management.py for module access (this file must always be created, regardless of any errors)
- The output file must be opened for writing before any input file operations are attempted, ensuring it exists even if input file reading fails immediately

The main processing logic must execute automatically when the script is run. All actions must occur during a single script execution.

Dependencies

The system requires the cryptography package for RSA key generation, encryption, and decryption operations. Python dependencies required for this task are specified in the requirements.txt file with pinned versions to ensure reproducibility.

Example Input

The input file at /app/data/input.txt will contain operations like:

```
ENCRYPT user_id=42;expires=2025-12-31
DECRYPT <encrypted_data_from_previous_operation>
ENCRYPT Hello, World!
DECRYPT invalid_base64_data
ENCRYPT
DECRYPT <valid_encrypted_data>
```

You must process these operations and generate the corresponding output file at /app/data/output.txt. The output file should contain the results of each operation, including success indicators, encrypted/decrypted data, DECRYPTION_FAILED indicators, and error messages as they occur during execution.
