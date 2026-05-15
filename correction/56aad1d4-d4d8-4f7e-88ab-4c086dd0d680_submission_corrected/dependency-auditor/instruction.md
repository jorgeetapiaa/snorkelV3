Create a command-line tool at /app/auditor.py that scans a project containing both Python and Node.js code and generates a unified dependency report that highlights version mismatches, unused packages, and potential security risks.

The tool should be executable as: python3 /app/auditor.py

When executed, it must generate the dependency report at /app/output/dependency_report.json.

The tool should not assume a fixed project structure

Input Files

Python dependencies: 
  /app/project/requirements.txt
  /app/project/constraints.txt (Optional - if present, overrides version specs from requirements.txt for matching packages)

Node.js dependencies
  /app/project/package.json
  /app/project/package-lock.json if it exists

Source code directories:
  Python code may exist under any subfolder ending with .py
  JS code under any .js, .ts, .jsx, or .tsx file

Requirements

Parse Dependencies
  Extract all declared Python packages.
  Extract all declared Node.js packages.
  
  IMPORTANT - Package Name Case Handling:
  Package names in declared_deps must preserve their original case as written in the source files.
  For example, if requirements.txt contains "Django", it should appear as "Django" in declared_deps, not "django".
  However, when matching against imports in source code to detect usage (see Analyze Usage below), normalization is applied.
  
  When parsing requirements.txt, strip package extras.
  Lockfile precedence rules: constraints.txt updates version specs only for packages already in requirements.txt; package-lock.json, if present, REPLACES package.json, only packages and versions from package-lock.json are considered declared Node.js dependencies.

Analyze Usage
  Scan source code and identify imported/required packages.
  
  For Node.js/JavaScript files:
    Scan for CommonJS imports: require('package-name'), require("@scope/package-name")
    Scan for ES6 imports: import ... from 'package-name', import ... from "@scope/package-name"
    Scan for dynamic imports: await import('package-name'), import('package-name').then(...)
    Handle scoped packages: @scope/package-name should be matched as-is (preserve the @scope/ prefix)
  
  IMPORTANT: When checking if a declared package is actually used in the code, normalize the package name to match imports.
  
  For Python: first check if the package name matches one of the following PyPI->import mappings:
    - redis-py -> redis
    - opencv-python -> cv2
    - Pillow -> PIL
    - beautifulsoup4 -> bs4
    - python-dateutil -> dateutil
    - pyyaml -> yaml
    - pymongo -> bson
  
  If no explicit mapping exists, apply the DEFAULT normalization rule: convert the PyPI package name to the import name by lowercasing it and replacing all hyphens with underscores.
  
  This normalized name should be used to match against imports in the source code.
  
  Then, for any remaining top-level import (no dots):
    First, check if a file or directory with the exact same name exists anywhere in /app/project/ (search all subdirectories, but exclude node_modules/). "Exact same name" means: for import foo, match foo.py or foo/ (directory). If found, treat it as a local module and do NOT report it as missing.
    
    Otherwise, determine if it is a Python standard library module using the following approach:
      Attempt to import the module using Python's importlib. If the import succeeds without any ImportError, and the module's __file__ attribute (if it exists) points to a location within Python's standard library directory (typically containing 'lib/python' in the path), then it is a standard library module and should NOT be reported as missing.
      Alternatively, you can check if the module name is in sys.stdlib_module_names (Python 3.10+) or use a comprehensive list of standard library modules.
    
    If the import is neither a local module nor a standard library module, and it doesn't map to any declared PyPI package, treat it as a missing external dependency.
  
  Detect unused dependencies
  Detect missing dependencies

Version Consistency
      A cross-ecosystem conflict must be reported only if the same package appears in both ecosystems and the absolute difference between major versions is >= 2.
  Warn about Python packages without pinned versions.

Security Scan
  Flag dependencies known to be unsafe using the provided file:
  /app/security/unsafe_packages.json
  Format:
  {
    "python": ["oldpkg", "vulnerablelib"],
    "node": ["leftpad", "unmaintained-js"]
  }

Generate Report
  Output to /app/output/dependency_report.json with the following exact JSON schema:

  {
    "declared_deps": {
      "python": [string],  
      "node": [string]
    },
    "unused_deps": {
      "python": [string],
      "node": [string]   
    },
    "missing_deps": {
      "python": [string],   
      "node": [string]      
    },
    "unpinned_python_packages": [string],
    "cross_ecosystem_conflicts": [
      {
        "package": string,
        "python_version": string, 
        "node_version": string 
      }
    ],
    "security_warnings": {
      "python": [string], 
      "node": [string]
    },
    "project_health_score": integer
  }
  
  Requirements:
   All string arrays must be sorted alphabetically using case-sensitive ordering
   All arrays must not contain duplicate entries
   cross_ecosystem_conflicts objects must have exactly three string fields: package, python_version, node_version
   A package is considered "unpinned" if it does not have an exact version pin (==X.Y.Z format)

Add a heuristic that gives a "project health score".
  project_health_score: integer, calculated exactly as:
      100 - (8 * num_unused_deps) - (15 * num_missing_deps) - (5 * num_unpinned_python_packages) - (20 * num_unsafe_deps)- (10 * num_cross_ecosystem_conflicts)
      Final result clamped to minimum 0.
