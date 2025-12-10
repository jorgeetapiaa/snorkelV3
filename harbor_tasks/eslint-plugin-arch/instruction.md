# ESLint Plugin: Enforce HTTP Client Architecture

Implement an ESLint plugin that enforces all HTTP requests route through a centralized client API. The plugin must detect direct usage of `fetch`, `axios`, and related patterns, report violations with descriptive messages, and provide robust AST-based autofixers that transform code to use the approved `@core/http-client` module.

## Output Requirements

> **CRITICAL: READ THIS FIRST**
> 
> You MUST create ALL files in the directory **`/app/eslint-plugin-arch/`** (absolute path).  
> The tests will FAIL with "Plugin package.json not found" if you create files anywhere else.

### Step 1: Create the Directory Structure

Run the following command FIRST to create the required directories:

```bash
mkdir -p /app/eslint-plugin-arch/rules
```

### Step 2: Create the Required Files

After creating the directories, you must create exactly these 3 files:

| File Path | Purpose |
|-----------|---------|
| `/app/eslint-plugin-arch/package.json` | Plugin metadata with name and main entry |
| `/app/eslint-plugin-arch/index.js` | Plugin entry point that exports rules |
| `/app/eslint-plugin-arch/rules/no-direct-http.js` | The main rule implementation |

The complete structure must be:

```
/app/eslint-plugin-arch/
├── package.json
├── index.js                    # Plugin entry point exporting rules
└── rules/
    └── no-direct-http.js       # Main rule implementation
```

**DO NOT** create these files in any other directory (not in `/app/`, not in your current directory, not in a relative path). The absolute path `/app/eslint-plugin-arch/` is mandatory.

## Rule: `arch/no-direct-http`

### Detection Patterns

The rule must detect and report violations for ALL of the following patterns:

#### Category 1: Fetch API Usage

1. **Direct fetch call**: `fetch('/api/data')`
2. **Window fetch**: `window.fetch('/api/data')`
3. **GlobalThis fetch**: `globalThis.fetch('/api/data')`
4. **Aliased fetch variable**: `const f = fetch; f('/api')`
5. **Fetch as computed member**: `window['fetch']('/api')`
6. **Fetch via apply/call/bind**: `fetch.call(null, '/api')`, `fetch.apply(null, ['/api'])`, `fetch.bind(null, '/api')()`
7. **Fetch in array destructuring context**: `[fetch][0]('/api')`

#### Category 2: Axios Usage

8. **Default import**: `import axios from 'axios'` followed by any usage
9. **Named imports**: `import { get, post } from 'axios'`
10. **Namespace import**: `import * as axiosLib from 'axios'`
11. **CommonJS require**: `const axios = require('axios')`
12. **Destructured require**: `const { get } = require('axios')`
13. **Dynamic import**: `const axios = await import('axios')`
14. **Axios method calls**: `axios.get()`, `axios.post()`, `axios.put()`, `axios.delete()`, `axios.patch()`, `axios.request()`, `axios.head()`, `axios.options()`
15. **Axios instance creation**: `axios.create({ baseURL: '...' })`

#### Category 3: Re-export Detection

16. **Re-exporting axios**: `export { default as http } from 'axios'`
17. **Re-exporting fetch wrapper**: `export const myFetch = fetch`

### Error Messages

Each violation must report with a precise, actionable message:

- For fetch: `"Direct 'fetch' usage is banned. Use 'httpClient' from '@core/http-client' instead."`
- For axios imports: `"Importing from 'axios' is banned. Use '@core/http-client' instead."`
- For axios method calls: `"Direct 'axios.METHOD' call is banned. Use 'httpClient.METHOD' from '@core/http-client' instead."` (where METHOD is get, post, etc.)
- For dynamic imports: `"Dynamic import of 'axios' is banned. Use '@core/http-client' instead."`
- For re-exports: `"Re-exporting banned HTTP module 'axios' is not allowed."`

### Autofix Requirements

The rule MUST provide automatic fixes for transformable patterns. The fixer must:

#### Import Management

1. **Add import if missing**: When fixing violations, add `import { httpClient } from '@core/http-client';` at the top of the file if not already present.

2. **Merge with existing imports**: If the file already has an import from `@core/http-client`, add `httpClient` to the existing import specifiers without duplicating.

3. **Preserve import order**: Insert the new import after other imports, maintaining the file's import section structure.

4. **Handle no existing imports**: If the file has no imports, add the import as the first line.

#### Code Transformations

Apply these transformations:

| Original Pattern | Fixed Pattern |
|-----------------|---------------|
| `fetch(url)` | `httpClient.request(url)` |
| `fetch(url, options)` | `httpClient.request(url, options)` |
| `window.fetch(url)` | `httpClient.request(url)` |
| `globalThis.fetch(url)` | `httpClient.request(url)` |
| `axios.get(url)` | `httpClient.get(url)` |
| `axios.post(url, data)` | `httpClient.post(url, data)` |
| `axios.put(url, data)` | `httpClient.put(url, data)` |
| `axios.delete(url)` | `httpClient.delete(url)` |
| `axios.patch(url, data)` | `httpClient.patch(url, data)` |
| `axios.request(config)` | `httpClient.request(config)` |
| `axios(config)` | `httpClient.request(config)` |
| `axios.create(...)` | *No autofix - report only with suggestion* |

#### Non-Fixable Patterns

The following patterns must be reported but NOT auto-fixed (too risky):

- Aliased fetch (`const f = fetch; f(url)`) - Report with suggestion only
- Dynamic imports (`await import('axios')`) - Report with suggestion only
- Axios instance creation (`axios.create()`) - Report with suggestion only
- Re-exports - Report with suggestion only
- Fetch via apply/call/bind - Report with suggestion only

For non-fixable patterns, provide a `suggest` array with manual fix suggestions.

#### Formatting Preservation

The fixer must:

1. **Preserve inline comments**: Comments on the same line as the violation must remain.
2. **Preserve argument formatting**: Multi-line arguments must maintain their structure.
3. **Handle template literals**: `fetch(\`/api/${id}\`)` → `httpClient.request(\`/api/${id}\`)`
4. **Handle await expressions**: `await fetch(url)` → `await httpClient.request(url)`
5. **Handle chained calls**: `fetch(url).then(response => response.text())` → `httpClient.request(url).then(response => response.text())`

### Rule Configuration Schema

The rule accepts an options object with this schema:

```javascript
{
  type: "object",
  properties: {
    allowFiles: {
      type: "array",
      items: { type: "string" },
      description: "Glob patterns for files where violations are allowed"
    },
    allowPatterns: {
      type: "array", 
      items: { type: "string" },
      description: "Regex patterns for allowed call expressions"
    },
    clientModule: {
      type: "string",
      default: "@core/http-client",
      description: "Module path for the approved HTTP client"
    },
    clientName: {
      type: "string",
      default: "httpClient",
      description: "Name of the HTTP client export to use"
    }
  },
  additionalProperties: false
}
```

#### Configuration Examples

**Allow test files:**
```javascript
rules: {
  "arch/no-direct-http": ["error", {
    allowFiles: ["**/*.test.js", "**/*.spec.ts", "**/mocks/**"]
  }]
}
```

**Allow specific patterns:**
```javascript
rules: {
  "arch/no-direct-http": ["error", {
    allowPatterns: ["fetch.*mockServiceWorker", "axios.*__mocks__"]
  }]
}
```

**Custom client module:**
```javascript
rules: {
  "arch/no-direct-http": ["error", {
    clientModule: "@mycompany/api-client",
    clientName: "apiClient"
  }]
}
```

### Plugin Package Structure

#### `/app/eslint-plugin-arch/package.json`

```json
{
  "name": "eslint-plugin-arch",
  "version": "1.0.0",
  "main": "index.js",
  "peerDependencies": {
    "eslint": ">=9.0.0"
  }
}
```

#### `/app/eslint-plugin-arch/index.js`

The entry point must be a CommonJS module that:

1. **Requires the rule module**: Load the rule from the `rules` subdirectory using a relative require path (the rule file is at `rules/no-direct-http.js` relative to `index.js`)
2. **Exports a rules object**: Export an object with a `rules` property containing `"no-direct-http"` mapped to the loaded rule module

Example structure (note: use relative require from index.js to the rules directory):
```javascript
"use strict";
// Use require with relative path to rules/no-direct-http.js
const noDirectHttp = require("." + "/rules/no-direct-http");
module.exports = { rules: { "no-direct-http": noDirectHttp } };
```

### Validation

After creating the plugin, verify it works by:

1. The sample project at `/app/sample-project/` contains files with violations
2. Running `npx eslint --no-config-lookup -c eslint.config.js src/` must report violations
3. Running `npx eslint --no-config-lookup -c eslint.config.js src/ --fix` must transform fixable violations
4. Fixed files must be syntactically valid JavaScript
5. Fixed files must have correct `httpClient` imports

### Sample Project Structure

The environment includes a sample project at `/app/sample-project/` with these violation files for testing:

- `/app/sample-project/src/api.js` - Contains fetch and axios violations
- `/app/sample-project/src/service.js` - Contains axios method call violations
- `/app/sample-project/src/legacy.js` - Contains complex edge cases
- `/app/sample-project/eslint.config.js` - Pre-configured to use your plugin

### Technical Constraints

1. **ESLint Version**: Must work with ESLint 9.x flat config (`eslint.config.js`)
2. **Node.js Version**: Must work with Node.js 20.x
3. **No External Dependencies**: The plugin must not require additional npm packages beyond ESLint
4. **Pure JavaScript**: Implementation must be in JavaScript (not TypeScript)
5. **Synchronous Rule**: The rule must be synchronous (no async visitors)

### Implementation Hints

1. Use `context.sourceCode.getScope()` for scope analysis when tracking variable bindings
2. Use `context.sourceCode.getText()` to get the original text of nodes for complex transformations
3. Use `context.sourceCode.getTokenBefore()` and `getTokenAfter()` for precise positioning
4. The `ImportDeclaration` and `CallExpression` visitors are essential for this rule
5. Handle both ESM (`import`) and CommonJS (`require`) module systems
6. Use `minimatch` pattern matching for `allowFiles` (built into ESLint context)
7. Track axios bindings using a Set to handle aliasing: `import ax from 'axios'` followed by `ax.get()`

### Files Pre-installed in Environment

- Node.js 20.x with npm
- Sample project with violation files at `/app/sample-project/`
- The `@core/http-client` mock module (exports `httpClient` with `request`, `get`, `post`, `put`, `delete`, `patch` methods)