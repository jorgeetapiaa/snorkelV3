# syntax=docker/dockerfile:1
FROM node:20-bookworm-slim

WORKDIR /app

# Install ESLint globally
RUN npm install -g eslint@9.16.0

# Create directory structure
RUN mkdir -p /app/eslint-plugin-arch/rules \
    && mkdir -p /app/sample-project/src \
    && mkdir -p /app/sample-project/node_modules/@core/http-client \
    && mkdir -p /logs/verifier

# Create the mock @core/http-client module
RUN echo 'const httpClient = { \
    request: async (url, options) => ({ ok: true, url, options }), \
    get: async (url, options) => ({ ok: true, method: "GET", url, options }), \
    post: async (url, data, options) => ({ ok: true, method: "POST", url, data, options }), \
    put: async (url, data, options) => ({ ok: true, method: "PUT", url, data, options }), \
    delete: async (url, options) => ({ ok: true, method: "DELETE", url, options }), \
    patch: async (url, data, options) => ({ ok: true, method: "PATCH", url, data, options }), \
    head: async (url, options) => ({ ok: true, method: "HEAD", url, options }), \
    options: async (url, options) => ({ ok: true, method: "OPTIONS", url, options }) \
    }; \
    module.exports = { httpClient };' > /app/sample-project/node_modules/@core/http-client/index.js

RUN echo '{"name": "@core/http-client", "version": "1.0.0", "main": "index.js"}' > /app/sample-project/node_modules/@core/http-client/package.json

# Create sample-project/src/api.js with fetch violations
RUN <<EOF cat > /app/sample-project/src/api.js
// API module with various fetch patterns - ALL VIOLATIONS

// Pattern 1: Direct fetch call
async function getUsers() {
  const response = await fetch('/api/users');
  return response.json();
}

// Pattern 2: Window fetch
function getData() {
  return window.fetch('/api/data');
}

// Pattern 3: GlobalThis fetch
function getInfo() {
  return globalThis.fetch('/api/info');
}

// Pattern 5: Computed member access
function getSecret() {
  return window['fetch']('/api/secret');
}

// Pattern 6: Fetch with options
async function postData(data) {
  const response = await fetch('/api/submit', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });
  return response.json();
}

// Pattern 7: Template literal URL
async function getUserById(id) {
  return fetch(\`/api/users/\${id}\`);
}

// Chained call
async function fetchAndParse(url) {
  return fetch(url).then(r => r.json());
}

export { getUsers, getData, getInfo, postData, getUserById, fetchAndParse, getSecret };
EOF

# Create sample-project/src/service.js with axios violations
RUN <<EOF cat > /app/sample-project/src/service.js
// Service module with axios patterns - ALL VIOLATIONS

// Pattern 8: Default import
import axios from 'axios';

// Pattern 14: Axios method calls
export async function fetchUserProfile(userId) {
  const response = await axios.get(\`/api/users/\${userId}/profile\`);
  return response.data;
}

export async function updateUserProfile(userId, data) {
  const response = await axios.put(\`/api/users/\${userId}/profile\`, data);
  return response.data;
}

export async function createUser(userData) {
  const response = await axios.post('/api/users', userData);
  return response.data;
}

export async function deleteUser(userId) {
  await axios.delete(\`/api/users/\${userId}\`);
}

export async function patchSettings(settings) {
  return axios.patch('/api/settings', settings);
}

// Direct axios call with config object
export async function customRequest(config) {
  return axios(config);
}

// Pattern 15: Axios create - should report but NOT autofix
export const apiClient = axios.create({
  baseURL: 'https://api.example.com',
  timeout: 5000,
});
EOF

# Create sample-project/src/legacy.js with complex edge cases
RUN <<EOF cat > /app/sample-project/src/legacy.js
// Legacy module with complex patterns - MIXED FIXABLE AND NON-FIXABLE

// Pattern 4: Aliased fetch (non-fixable)
const f = fetch;
async function legacyFetch(url) {
  return f(url);
}

// Pattern 9: Named imports from axios
import { get as axiosGet, post as axiosPost } from 'axios';

async function legacyGet(url) {
  return axiosGet(url);
}

// Pattern 11: CommonJS require
const axiosModule = require('axios');

function oldStyleRequest(url) {
  return axiosModule.get(url);
}

// Pattern 12: Destructured require
const { request: axiosRequest } = require('axios');

function requestWithAxios(config) {
  return axiosRequest(config);
}

// Pattern 16: Re-export (non-fixable)
export { default as myAxios } from 'axios';

// Pattern 17: Re-export fetch wrapper (non-fixable)
export const myFetch = fetch;

// Fetch via call/apply (non-fixable - Pattern 6)
function fetchViaCall(url) {
  return fetch.call(null, url);
}

function fetchViaApply(url) {
  return fetch.apply(null, [url]);
}

export { legacyFetch, legacyGet, oldStyleRequest, requestWithAxios, fetchViaCall, fetchViaApply };
EOF

# Create sample-project/src/dynamic.js with dynamic import
RUN <<EOF cat > /app/sample-project/src/dynamic.js
// Dynamic import patterns - NON-FIXABLE

// Pattern 13: Dynamic import of axios
export async function loadAxios() {
  const axios = await import('axios');
  return axios.default.get('/api/data');
}

// Conditional dynamic import
export async function conditionalFetch(useAxios) {
  if (useAxios) {
    const { default: ax } = await import('axios');
    return ax.get('/api');
  }
  return fetch('/api');
}
EOF

# Create sample-project/src/namespace.js with namespace import
RUN <<EOF cat > /app/sample-project/src/namespace.js
// Namespace import pattern - VIOLATION

// Pattern 10: Namespace import
import * as axiosLib from 'axios';

export async function namespaceGet(url) {
  return axiosLib.default.get(url);
}

export async function namespacePost(url, data) {
  return axiosLib.default.post(url, data);
}
EOF

# Create sample-project/package.json
RUN echo '{"name": "sample-project", "version": "1.0.0", "type": "module", "dependencies": {"@core/http-client": "file:./node_modules/@core/http-client"}}' > /app/sample-project/package.json

# Create sample-project/eslint.config.js (will use the plugin once created)
RUN <<EOF cat > /app/sample-project/eslint.config.js
import plugin from '../eslint-plugin-arch/index.js';

export default [
  {
    files: ['src/**/*.js'],
    plugins: {
      arch: plugin,
    },
    rules: {
      'arch/no-direct-http': 'error',
    },
  },
];
EOF

# Keep container running
CMD ["tail", "-f", "/dev/null"]
