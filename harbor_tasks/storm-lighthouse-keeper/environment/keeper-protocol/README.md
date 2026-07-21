# Keeper stream

The controller is a long-running Node.js process with no command-line arguments. The replay field writes one lighthouse observation as a JSON line on standard input and waits for one keeper action JSON line on standard output. The controller must preserve state between lines and flush each response.

Only action objects belong on standard output. Diagnostic messages may be written to standard error. The exact observation and action shapes are defined by the schemas in this directory.
