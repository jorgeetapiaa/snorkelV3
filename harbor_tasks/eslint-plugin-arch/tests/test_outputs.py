import json
import subprocess
from pathlib import Path


PLUGIN_DIR = Path("/app/eslint-plugin-arch")
SAMPLE_PROJECT = Path("/app/sample-project")
TEST_OUTPUT = Path("/app/test-output")


class TestPluginStructure:
    """Verify the plugin has correct file structure and exports."""

    def test_package_json_exists(self):
        pkg = PLUGIN_DIR / "package.json"
        assert pkg.exists(), "package.json must exist"
        
        data = json.loads(pkg.read_text())
        assert data.get("name") == "eslint-plugin-arch"
        assert data.get("main") == "index.js"

    def test_index_exports_rules(self):
        index = PLUGIN_DIR / "index.js"
        assert index.exists(), "index.js must exist"
        
        content = index.read_text()
        assert "no-direct-http" in content, "Must export no-direct-http rule"
        assert "rules" in content, "Must have rules object"

    def test_rule_file_exists(self):
        rule = PLUGIN_DIR / "rules" / "no-direct-http.js"
        assert rule.exists(), "rules/no-direct-http.js must exist"

    def test_rule_has_meta(self):
        rule = PLUGIN_DIR / "rules" / "no-direct-http.js"
        content = rule.read_text()
        
        assert "meta:" in content or "meta :" in content, "Rule must have meta object"
        assert "fixable" in content, "Rule must declare fixable capability"
        assert "schema" in content, "Rule must have configuration schema"

    def test_rule_has_create_function(self):
        rule = PLUGIN_DIR / "rules" / "no-direct-http.js"
        content = rule.read_text()
        
        assert "create" in content, "Rule must have create function"


class TestViolationDetection:
    """Verify the plugin detects all required violation patterns."""

    def _load_lint_results(self):
        results_file = TEST_OUTPUT / "lint-results.json"
        if not results_file.exists():
            return []
        try:
            return json.loads(results_file.read_text())
        except json.JSONDecodeError:
            return []

    def _get_violations_for_file(self, filename):
        results = self._load_lint_results()
        for result in results:
            if filename in result.get("filePath", ""):
                return result.get("messages", [])
        return []

    def test_detects_fetch_call(self):
        violations = self._get_violations_for_file("api.js")
        messages = [v.get("message", "") for v in violations]
        
        fetch_violations = [m for m in messages if "fetch" in m.lower()]
        assert len(fetch_violations) >= 1, "Must detect direct fetch() calls"

    def test_detects_window_fetch(self):
        violations = self._get_violations_for_file("api.js")
        assert len(violations) >= 2, "Must detect window.fetch patterns"

    def test_detects_axios_import(self):
        violations = self._get_violations_for_file("service.js")
        messages = [v.get("message", "") for v in violations]
        
        axios_msgs = [m for m in messages if "axios" in m.lower()]
        assert len(axios_msgs) >= 1, "Must detect axios imports"

    def test_detects_axios_method_calls(self):
        violations = self._get_violations_for_file("service.js")
        assert len(violations) >= 5, "Must detect axios.get/post/put/delete/patch calls"

    def test_detects_axios_create(self):
        violations = self._get_violations_for_file("service.js")
        messages = [v.get("message", "") for v in violations]
        
        create_msgs = [m for m in messages if "create" in m.lower() or "instance" in m.lower()]
        assert len(create_msgs) >= 1, "Must detect axios.create() calls"

    def test_detects_commonjs_require(self):
        violations = self._get_violations_for_file("legacy.js")
        messages = [v.get("message", "") for v in violations]
        
        axios_msgs = [m for m in messages if "axios" in m.lower()]
        assert len(axios_msgs) >= 1, "Must detect require('axios') patterns"

    def test_detects_dynamic_import(self):
        violations = self._get_violations_for_file("dynamic.js")
        messages = [v.get("message", "") for v in violations]
        
        dynamic_msgs = [m for m in messages if "dynamic" in m.lower() or "import" in m.lower()]
        assert len(dynamic_msgs) >= 1, "Must detect dynamic import('axios')"

    def test_detects_namespace_import(self):
        violations = self._get_violations_for_file("namespace.js")
        assert len(violations) >= 1, "Must detect namespace imports from axios"


class TestAutofix:
    """Verify autofixer correctly transforms violations."""

    def _load_fixed_file(self, filename):
        fixed = TEST_OUTPUT / "fixed-src" / filename
        if fixed.exists():
            return fixed.read_text()
        return ""

    def test_fixes_fetch_to_http_client(self):
        content = self._load_fixed_file("api.js")
        
        # Should have httpClient.request instead of fetch
        assert "httpClient.request" in content, "fetch() should be fixed to httpClient.request()"
        
        # Should NOT have direct fetch calls (except in comments)
        lines = [line for line in content.split('\n') if not line.strip().startswith('//')]
        code_only = '\n'.join(lines)
        
        # Check that standalone fetch( calls are replaced
        import re
        direct_fetch = re.findall(r'\bfetch\s*\(', code_only)
        assert len(direct_fetch) == 0, "All direct fetch() calls should be replaced"

    def test_fixes_axios_methods(self):
        content = self._load_fixed_file("service.js")
        
        if not content:
            # File might not exist if all violations were non-fixable
            return
        
        # Should have httpClient method calls
        assert "httpClient" in content, "axios methods should be fixed to httpClient"

    def test_adds_import_statement(self):
        content = self._load_fixed_file("api.js")
        
        assert "@core/http-client" in content, "Must add import from @core/http-client"
        assert "import" in content, "Must have import statement"

    def test_preserves_function_structure(self):
        content = self._load_fixed_file("api.js")
        
        # Original functions should still exist
        assert "getUsers" in content, "Function getUsers must be preserved"
        assert "getData" in content, "Function getData must be preserved"
        assert "async" in content, "Async functions must be preserved"

    def test_fixed_code_is_valid_syntax(self):
        """Verify the fixed JavaScript is syntactically valid."""
        fixed_api = TEST_OUTPUT / "fixed-src" / "api.js"
        if not fixed_api.exists():
            return
        
        # Use Node.js to check syntax
        result = subprocess.run(
            ["node", "--check", str(fixed_api)],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, f"Fixed code has syntax errors: {result.stderr}"


class TestConfiguration:
    """Verify rule configuration works correctly."""

    def test_rule_has_schema_properties(self):
        rule = PLUGIN_DIR / "rules" / "no-direct-http.js"
        content = rule.read_text()
        
        assert "allowFiles" in content, "Schema must include allowFiles option"
        assert "allowPatterns" in content, "Schema must include allowPatterns option"
        assert "clientModule" in content, "Schema must include clientModule option"
        assert "clientName" in content, "Schema must include clientName option"


class TestErrorMessages:
    """Verify error messages are clear and actionable."""

    def _load_lint_results(self):
        results_file = TEST_OUTPUT / "lint-results.json"
        if not results_file.exists():
            return []
        try:
            return json.loads(results_file.read_text())
        except json.JSONDecodeError:
            return []

    def test_messages_mention_replacement(self):
        results = self._load_lint_results()
        
        all_messages = []
        for r in results:
            for msg in r.get("messages", []):
                all_messages.append(msg.get("message", ""))
        
        assert any("httpClient" in m or "@core/http-client" in m for m in all_messages), \
            "Error messages should mention the replacement (httpClient or @core/http-client)"

    def test_messages_are_actionable(self):
        results = self._load_lint_results()
        
        for r in results:
            for msg in r.get("messages", []):
                message = msg.get("message", "")
                # Messages should indicate what to do
                assert len(message) > 20, "Error messages should be descriptive"


class TestIntegration:
    """End-to-end integration tests."""

    def test_plugin_loads_without_error(self):
        """Verify ESLint can load the plugin without errors."""
        result = subprocess.run(
            ["npx", "eslint", "--no-config-lookup", "-c", "eslint.config.js", "--print-config", "src/api.js"],
            cwd=str(SAMPLE_PROJECT),
            capture_output=True,
            text=True
        )
        # Should output config without errors
        assert "arch/no-direct-http" in result.stdout or result.returncode == 0

    def test_total_violations_detected(self):
        """Verify we detect a reasonable number of violations."""
        results_file = TEST_OUTPUT / "lint-results.json"
        if not results_file.exists():
            assert False, "Lint results not generated"
        
        results = json.loads(results_file.read_text())
        total = sum(len(r.get("messages", [])) for r in results)
        
        # We have 5 files with many violations, should detect at least 15
        assert total >= 15, f"Expected at least 15 violations, got {total}"
