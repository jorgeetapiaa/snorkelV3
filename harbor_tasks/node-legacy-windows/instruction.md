# Fix Node.js Project for Linux Compatibility

## Background
You have inherited a legacy Node.js project that was primarily developed on Windows and macOS machines. The project works fine on those operating systems, but the team is trying to migrate the CI/CD pipeline to a Linux-based environment (Docker), and the build is failing miserably.

The previous developer left some notes saying "It works on my machine!" but didn't provide much else. Your job is to make this project fully portable and ensure it builds and runs correctly in the Linux container.

## The Problem
When running the build in the Linux container, you encounter multiple errors:
1.  Scripts fail to execute with "command not found" or weird interpreter errors.
2.  Modules fail to resolve even though the files seem to be there.
3.  NPM scripts fail with syntax errors related to file paths.

## Objectives
1.  **Sanitize Codebase**: The project was developed on Windows. Ensure all executables use Linux-compatible line endings (LF) and the standard : `#!/usr/bin/env node`.
2.  **Resolve Module Import Failures**: Several modules fail to load. This may be due to:
    *   Case mismatches in filenames (Linux is case-sensitive).
    *   Unicode normalization differences (NFC vs NFD).
    *   Broken symbolic links that do not resolve in the container.
3.  **Eliminate Case-Collision Ghosts**: Ensure the project strictly uses the UPPERCASE version of all conflicting filenames and remove any ambiguous duplicates (including documentation files) to prevent confusion.
4.  **Debug Environment Configuration**: The application demands specific environment variables. It must support both `API_KEY` (standard) and `api_key` (legacy/container fallback) to be considered compliant. If these variables appear missing despite being defined in the Dockerfile, investigate if the runtime environment involves any preloaded scripts or global options that could be interfering.
    *   **CRITICAL**: If you disable any scripts, you must ensure that the Docker container and Node.js runtime do not crash due to file loading errors.
5.  **Fix Platform-Specific Path Logic**: Review any helper utility functions. Some may be hardcoding Windows-specific separators or behaviors that break on Linux.
6.  **Standardize Scripts**: Ensure `/app/package.json` scripts use standard, cross-platform path separators.
7.  **Verify**: 
    -   Ensure `npm ci` completes successfully. **CRITICAL**: You MUST run `npm install` first to generate a valid `/app/package-lock.json`, because `npm ci` requires an existing lockfile.
    -   Ensure `npm run build` completes successfully and produces a file at `/app/dist/output.txt`.
    -   Ensure `npm test` completes successfully.
    -   Ensure the CLI executable runs successfully. Note that the application requires `API_KEY` to be set.
        -   Run: `API_KEY=test_value /app/bin/cli.js`
        -   Verify output contains: "CLI is running!"
    -   Ensure strict error handling:
        -   Run: `/app/bin/cli.js` (without env vars)
        -   Verify it outputs: "Error: API_KEY is missing".
    -   Ensure `git status` is clean and does not show any untracked "ghost" files.

## Constraints
-   Do not simply delete the failing tests/scripts; you must fix them to work on Linux.
-   The `/app/package.json` scripts (`build`, `test`, `start`) MUST continue to execute the original Node.js files (`scripts/build.js`, `test/test.js`, `src/index.js`). Do not replace them with any other commands.
-   The solution must be portable (i.e., it should ideally still work on Windows/macOS, but the priority is Linux).

## Getting Started
The project files are located in the current directory.
Start by trying to run the build and seeing where it fails.
```bash
npm ci
npm run build
npm test
```
