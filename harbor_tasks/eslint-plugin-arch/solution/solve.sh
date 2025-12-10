#!/bin/bash
set -e

# Oracle solution for ESLint plugin: no-direct-http rule
# Creates a complete plugin with detection and autofixing capabilities

mkdir -p /app/eslint-plugin-arch/rules

# Create package.json
cat > /app/eslint-plugin-arch/package.json << 'PKGJSON'
{
  "name": "eslint-plugin-arch",
  "version": "1.0.0",
  "description": "ESLint plugin enforcing HTTP client architecture",
  "main": "index.js",
  "type": "commonjs",
  "peerDependencies": {
    "eslint": ">=9.0.0"
  },
  "keywords": ["eslint", "eslintplugin", "http", "architecture"]
}
PKGJSON

# Create the main plugin entry point
cat > /app/eslint-plugin-arch/index.js << 'INDEXJS'
"use strict";

const noDirectHttp = require("./rules/no-direct-http");

module.exports = {
  rules: {
    "no-direct-http": noDirectHttp,
  },
};
INDEXJS

# Create the comprehensive no-direct-http rule
cat > /app/eslint-plugin-arch/rules/no-direct-http.js << 'RULEJS'
"use strict";

/**
 * ESLint Rule: no-direct-http
 * 
 * Bans direct usage of fetch/axios and enforces routing through @core/http-client.
 * Provides robust AST-based autofixing for transformable patterns.
 */

function matchesAllowPattern(code, allowPatterns) {
  if (!allowPatterns || allowPatterns.length === 0) return false;
  return allowPatterns.some(pattern => {
    try {
      return new RegExp(pattern).test(code);
    } catch {
      return false;
    }
  });
}

function matchesAllowFile(filename, allowFiles) {
  if (!allowFiles || allowFiles.length === 0) return false;
  return allowFiles.some(pattern => {
    const regexPattern = pattern
      .replace(/\*\*/g, '<<<DOUBLESTAR>>>')
      .replace(/\*/g, '[^/]*')
      .replace(/<<<DOUBLESTAR>>>/g, '.*')
      .replace(/\?/g, '.');
    try {
      return new RegExp(regexPattern).test(filename);
    } catch {
      return false;
    }
  });
}

module.exports = {
  meta: {
    type: "problem",
    docs: {
      description: "Disallow direct fetch/axios usage, enforce @core/http-client",
      category: "Architecture",
      recommended: true,
    },
    fixable: "code",
    hasSuggestions: true,
    schema: [
      {
        type: "object",
        properties: {
          allowFiles: {
            type: "array",
            items: { type: "string" },
            description: "Glob patterns for files where violations are allowed",
          },
          allowPatterns: {
            type: "array",
            items: { type: "string" },
            description: "Regex patterns for allowed call expressions",
          },
          clientModule: {
            type: "string",
            default: "@core/http-client",
            description: "Module path for the approved HTTP client",
          },
          clientName: {
            type: "string",
            default: "httpClient",
            description: "Name of the HTTP client export to use",
          },
        },
        additionalProperties: false,
      },
    ],
    messages: {
      noDirectFetch: "Direct 'fetch' usage is banned. Use 'httpClient' from '@core/http-client' instead.",
      noAxiosImport: "Importing from 'axios' is banned. Use '@core/http-client' instead.",
      noAxiosMethod: "Direct 'axios.{{method}}' call is banned. Use 'httpClient.{{method}}' from '@core/http-client' instead.",
      noAxiosCall: "Direct 'axios' call is banned. Use 'httpClient.request' from '@core/http-client' instead.",
      noDynamicAxios: "Dynamic import of 'axios' is banned. Use '@core/http-client' instead.",
      noAxiosReexport: "Re-exporting banned HTTP module 'axios' is not allowed.",
      noFetchReexport: "Re-exporting 'fetch' is not allowed.",
      noFetchAlias: "Aliased 'fetch' usage is banned. Use 'httpClient' from '@core/http-client' instead.",
      noAxiosCreate: "Creating axios instances is banned. Use '@core/http-client' instead.",
      noComputedFetch: "Computed 'fetch' access is banned. Use 'httpClient' from '@core/http-client' instead.",
      noFetchCallApply: "Using fetch.call/apply/bind is banned. Use 'httpClient' from '@core/http-client' instead.",
    },
  },

  create(context) {
    const options = context.options[0] || {};
    const clientModule = options.clientModule || "@core/http-client";
    const clientName = options.clientName || "httpClient";
    const allowFiles = options.allowFiles || [];
    const allowPatterns = options.allowPatterns || [];

    const filename = context.filename || context.getFilename();
    
    if (matchesAllowFile(filename, allowFiles)) {
      return {};
    }

    const sourceCode = context.sourceCode || context.getSourceCode();
    
    const axiosBindings = new Set();
    const fetchAliases = new Set();
    let hasHttpClientImport = false;

    function checkExistingImports() {
      const ast = sourceCode.ast;
      for (const node of ast.body) {
        if (node.type === 'ImportDeclaration' && node.source.value === clientModule) {
          hasHttpClientImport = node.specifiers.some(
            spec => spec.type === 'ImportSpecifier' && spec.imported.name === clientName
          );
        }
      }
    }

    function createImportFix(fixer) {
      if (hasHttpClientImport) return null;
      
      const ast = sourceCode.ast;
      const importStatement = `import { ${clientName} } from '${clientModule}';\n`;
      
      let lastImport = null;
      for (const node of ast.body) {
        if (node.type === 'ImportDeclaration') {
          lastImport = node;
        }
      }
      
      if (lastImport) {
        return fixer.insertTextAfter(lastImport, '\n' + importStatement.trim());
      } else if (ast.body.length > 0) {
        return fixer.insertTextBefore(ast.body[0], importStatement);
      }
      return null;
    }

    function createCallFix(fixer, node, method) {
      const fixes = [];
      
      const importFix = createImportFix(fixer);
      if (importFix) {
        fixes.push(importFix);
        hasHttpClientImport = true;
      }
      
      if (node.callee.type === 'Identifier') {
        fixes.push(fixer.replaceText(node.callee, `${clientName}.${method}`));
      } else if (node.callee.type === 'MemberExpression') {
        fixes.push(fixer.replaceText(node.callee, `${clientName}.${method}`));
      }
      
      return fixes;
    }

    checkExistingImports();

    return {
      ImportDeclaration(node) {
        if (node.source.value === 'axios') {
          const code = sourceCode.getText(node);
          if (matchesAllowPattern(code, allowPatterns)) return;
          
          for (const spec of node.specifiers) {
            if (spec.type === 'ImportDefaultSpecifier') {
              axiosBindings.add(spec.local.name);
            } else if (spec.type === 'ImportSpecifier') {
              axiosBindings.add(spec.local.name);
            } else if (spec.type === 'ImportNamespaceSpecifier') {
              axiosBindings.add(spec.local.name);
            }
          }
          
          context.report({
            node,
            messageId: "noAxiosImport",
            fix(fixer) {
              hasHttpClientImport = true;
              return fixer.replaceText(
                node,
                `import { ${clientName} } from '${clientModule}';`
              );
            },
          });
        }
      },

      ExportNamedDeclaration(node) {
        if (node.source && node.source.value === 'axios') {
          context.report({
            node,
            messageId: "noAxiosReexport",
          });
        }
      },

      ExportAllDeclaration(node) {
        if (node.source && node.source.value === 'axios') {
          context.report({
            node,
            messageId: "noAxiosReexport",
          });
        }
      },

      VariableDeclarator(node) {
        if (node.init && node.init.type === 'Identifier' && node.init.name === 'fetch') {
          if (node.id.type === 'Identifier') {
            fetchAliases.add(node.id.name);
          }
          context.report({
            node,
            messageId: "noFetchReexport",
          });
        }
        
        if (
          node.init &&
          node.init.type === 'CallExpression' &&
          node.init.callee.type === 'Identifier' &&
          node.init.callee.name === 'require' &&
          node.init.arguments.length > 0 &&
          node.init.arguments[0].type === 'Literal' &&
          node.init.arguments[0].value === 'axios'
        ) {
          if (node.id.type === 'Identifier') {
            axiosBindings.add(node.id.name);
          } else if (node.id.type === 'ObjectPattern') {
            for (const prop of node.id.properties) {
              if (prop.value && prop.value.type === 'Identifier') {
                axiosBindings.add(prop.value.name);
              }
            }
          }
          
          context.report({
            node: node.init,
            messageId: "noAxiosImport",
            fix(fixer) {
              const varDecl = node.parent;
              hasHttpClientImport = true;
              return fixer.replaceText(
                varDecl,
                `import { ${clientName} } from '${clientModule}';`
              );
            },
          });
        }
      },

      ImportExpression(node) {
        if (node.source.type === 'Literal' && node.source.value === 'axios') {
          context.report({
            node,
            messageId: "noDynamicAxios",
          });
        }
      },

      CallExpression(node) {
        const callee = node.callee;
        const code = sourceCode.getText(node);
        
        if (matchesAllowPattern(code, allowPatterns)) return;

        if (callee.type === 'Identifier' && callee.name === 'fetch') {
          context.report({
            node,
            messageId: "noDirectFetch",
            fix(fixer) {
              return createCallFix(fixer, node, 'request');
            },
          });
          return;
        }

        if (
          callee.type === 'MemberExpression' &&
          !callee.computed &&
          callee.property.type === 'Identifier' &&
          callee.property.name === 'fetch' &&
          callee.object.type === 'Identifier' &&
          (callee.object.name === 'window' || callee.object.name === 'globalThis')
        ) {
          context.report({
            node,
            messageId: "noDirectFetch",
            fix(fixer) {
              return createCallFix(fixer, node, 'request');
            },
          });
          return;
        }

        if (
          callee.type === 'MemberExpression' &&
          callee.computed &&
          callee.property.type === 'Literal' &&
          callee.property.value === 'fetch'
        ) {
          context.report({
            node,
            messageId: "noComputedFetch",
            fix(fixer) {
              return createCallFix(fixer, node, 'request');
            },
          });
          return;
        }

        if (
          callee.type === 'MemberExpression' &&
          callee.object.type === 'Identifier' &&
          callee.object.name === 'fetch' &&
          callee.property.type === 'Identifier' &&
          ['call', 'apply', 'bind'].includes(callee.property.name)
        ) {
          context.report({
            node,
            messageId: "noFetchCallApply",
          });
          return;
        }

        if (callee.type === 'Identifier' && fetchAliases.has(callee.name)) {
          context.report({
            node,
            messageId: "noFetchAlias",
          });
          return;
        }

        if (callee.type === 'Identifier' && axiosBindings.has(callee.name)) {
          context.report({
            node,
            messageId: "noAxiosCall",
            fix(fixer) {
              return createCallFix(fixer, node, 'request');
            },
          });
          return;
        }

        if (
          callee.type === 'MemberExpression' &&
          callee.object.type === 'Identifier' &&
          axiosBindings.has(callee.object.name) &&
          callee.property.type === 'Identifier'
        ) {
          const method = callee.property.name;
          
          if (method === 'create') {
            context.report({
              node,
              messageId: "noAxiosCreate",
            });
            return;
          }
          
          if (['get', 'post', 'put', 'delete', 'patch', 'head', 'options', 'request'].includes(method)) {
            context.report({
              node,
              messageId: "noAxiosMethod",
              data: { method },
              fix(fixer) {
                return createCallFix(fixer, node, method);
              },
            });
            return;
          }
        }

        if (
          callee.type === 'MemberExpression' &&
          callee.object.type === 'MemberExpression' &&
          callee.object.object.type === 'Identifier' &&
          axiosBindings.has(callee.object.object.name) &&
          callee.object.property.type === 'Identifier' &&
          callee.object.property.name === 'default'
        ) {
          const method = callee.property.name;
          if (['get', 'post', 'put', 'delete', 'patch', 'head', 'options', 'request'].includes(method)) {
            context.report({
              node,
              messageId: "noAxiosMethod",
              data: { method },
              fix(fixer) {
                return createCallFix(fixer, node, method);
              },
            });
          }
        }
      },
    };
  },
};
RULEJS

echo "ESLint plugin created successfully at /app/eslint-plugin-arch/"
ls -la /app/eslint-plugin-arch/
ls -la /app/eslint-plugin-arch/rules/
