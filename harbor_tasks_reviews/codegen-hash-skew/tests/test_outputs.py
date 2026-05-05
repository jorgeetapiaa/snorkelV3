import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path('/app')
REPORT = ROOT / 'output' / 'build-report.json'
LIMITS = json.loads((ROOT / 'environment/src/config/build_limits.json').read_text())
SCHEMAS_DIR = ROOT / 'environment/fixtures/schemas'


def run_cmd(args):
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr or proc.stdout)
    return proc.stdout


def run_report():
    run_cmd(['node', '/app/tools/emit-report.js', str(REPORT)])
    return json.loads(REPORT.read_text())


def run_scenario(name):
    out = run_cmd(['node', '/app/tools/run-scenario.js', name])
    return json.loads(out)


def schema_map():
    """Load all schema fixtures into a path-keyed mapping."""
    out = {}
    for path in sorted(SCHEMAS_DIR.rglob('*.json')):
        out[str(path.relative_to(SCHEMAS_DIR)).replace('\\', '/')] = json.loads(path.read_text())
    return out


def apply_edits(schemas, edits):
    """Apply scenario edits to schema mapping."""
    updated = json.loads(json.dumps(schemas))
    for edit in edits:
        if edit['op'] == 'add_symbol':
            symbols = updated[edit['file']]['symbols']
            if edit['value'] not in symbols:
                symbols.append(edit['value'])
    return updated


def expected_rebuild_set_for_edits(edits):
    """Compute expected transitive rebuild closure from schema imports."""
    schemas = apply_edits(schema_map(), edits)
    reverse = {name: set() for name in schemas}
    for file_name, schema in schemas.items():
        for dep in schema['imports']:
            if dep in reverse:
                reverse[dep].add(file_name)

    impacted = {edit['file'] for edit in edits}
    queue = list(impacted)
    while queue:
        cur = queue.pop(0)
        for consumer in sorted(reverse.get(cur, ())):
            if consumer not in impacted:
                impacted.add(consumer)
                queue.append(consumer)
    return impacted


def load_edit_fixture(name):
    """Load edit fixture by name from environment fixtures."""
    return json.loads((ROOT / f'environment/fixtures/edits/{name}.json').read_text())


def golden_digest(scenario_name):
    """Return the digest of a full clean build applying that scenario's edits."""
    snippet = (
        "const { runBuild } = require('/app/environment/src/runtime/runner');\n"
        "const { scenarioSpec } = require('/app/environment/src/scenarios/library');\n"
        f"const edits = scenarioSpec('/app', {json.dumps(scenario_name)}).edits;\n"
        "const g = runBuild({ root: '/app', mode: 'clean', edits, previousState: undefined });\n"
        "process.stdout.write(g.digest);"
    )
    return run_cmd(['node', '-e', snippet]).strip()


def test_report_file_exists_after_generation():
    """Validate test report file exists after generation."""
    run_report()
    assert REPORT.exists()


def test_report_top_level_shape():
    """Validate test report top level shape."""
    report = run_report()
    assert set(report.keys()) == {'baseline_digest', 'clean_repeat_digest', 'scenarios', 'package_keys'}


def test_run_scenario_payload_shape():
    """Validate run-scenario payload uses exact contract keys."""
    payload = run_scenario('direct_edit')
    assert set(payload.keys()) == {
        'scenario', 'baseline_digest', 'dirty_digest', 'rebuilt', 'package_keys', 'matches_baseline'
    }


def test_run_scenario_digests_are_lowercase_hex():
    """Validate run-scenario digest fields are lowercase hex strings."""
    for name in ('direct_edit', 'transitive_edit', 'matrix_a', 'matrix_b'):
        payload = run_scenario(name)
        for field in ('baseline_digest', 'dirty_digest'):
            value = payload[field]
            assert len(value) == 64
            assert value == value.lower()
            int(value, 16)


def test_report_scenario_keys_are_expected():
    """Validate test report scenario keys are expected."""
    report = run_report()
    assert set(report['scenarios'].keys()) == {'direct_edit', 'transitive_edit', 'edit_matrix'}


def test_each_scenario_uses_expected_fields():
    """Validate test each scenario uses expected fields."""
    report = run_report()
    for scenario in report['scenarios'].values():
        assert set(scenario.keys()) == {'digest', 'rebuilt', 'matches_baseline'}


def test_clean_rebuilds_are_deterministic():
    """Validate test clean rebuilds are deterministic."""
    report = run_report()
    assert report['baseline_digest'] == report['clean_repeat_digest']


def test_direct_edit_converges_to_clean_digest():
    """Validate test direct edit converges to clean digest."""
    report = run_report()
    assert report['scenarios']['direct_edit']['matches_baseline'] is True
    assert report['scenarios']['direct_edit']['digest'] == golden_digest('direct_edit')


def test_transitive_edit_converges_to_clean_digest():
    """Validate test transitive edit converges to clean digest."""
    report = run_report()
    assert report['scenarios']['transitive_edit']['matches_baseline'] is True
    assert report['scenarios']['transitive_edit']['digest'] == golden_digest('transitive_edit')


def test_edit_matrix_is_order_invariant():
    """Validate test edit matrix is order invariant."""
    report = run_report()
    assert report['scenarios']['edit_matrix']['matches_baseline']


def test_direct_scope_lower_bound():
    """Validate test direct scope lower bound."""
    report = run_report()
    assert len(report['scenarios']['direct_edit']['rebuilt']) >= LIMITS['direct_edit']['min']


def test_direct_scope_upper_bound():
    """Validate test direct scope upper bound."""
    report = run_report()
    assert len(report['scenarios']['direct_edit']['rebuilt']) <= LIMITS['direct_edit']['max']


def test_transitive_scope_lower_bound():
    """Validate test transitive scope lower bound."""
    report = run_report()
    assert len(report['scenarios']['transitive_edit']['rebuilt']) >= LIMITS['transitive_edit']['min']


def test_transitive_scope_upper_bound():
    """Validate test transitive scope upper bound."""
    report = run_report()
    assert len(report['scenarios']['transitive_edit']['rebuilt']) <= LIMITS['transitive_edit']['max']


def test_matrix_scope_lower_bound():
    """Validate test matrix scope lower bound."""
    report = run_report()
    assert len(report['scenarios']['edit_matrix']['rebuilt']) >= LIMITS['edit_matrix']['min']


def test_matrix_scope_upper_bound():
    """Validate test matrix scope upper bound."""
    report = run_report()
    assert len(report['scenarios']['edit_matrix']['rebuilt']) <= LIMITS['edit_matrix']['max']


def test_matrix_matches_baseline():
    """Validate matrix scenario converges to baseline behavior."""
    payload_a = run_scenario('matrix_a')
    payload_b = run_scenario('matrix_b')
    assert payload_a['matches_baseline'] is True
    assert payload_b['matches_baseline'] is True
    assert payload_a['dirty_digest'] == payload_a['baseline_digest']
    assert payload_b['dirty_digest'] == payload_b['baseline_digest']
    assert payload_a['dirty_digest'] == payload_b['dirty_digest']


def test_matrix_a_and_b_keys_match_for_equivalent_content():
    """Validate equivalent edit content yields equal package keys."""
    a = run_scenario('matrix_a')
    b = run_scenario('matrix_b')
    assert a['package_keys'] == b['package_keys']


def test_direct_digest_matches_reported_baseline():
    """Validate direct scenario digest equals baseline digest."""
    report = run_report()
    assert report['scenarios']['direct_edit']['digest'] == golden_digest('direct_edit')


def test_transitive_digest_matches_reported_baseline():
    """Validate transitive scenario digest equals baseline digest."""
    report = run_report()
    assert report['scenarios']['transitive_edit']['digest'] == golden_digest('transitive_edit')


def test_matrix_digest_matches_reported_baseline():
    """Validate matrix scenario digest equals baseline digest."""
    report = run_report()
    assert report['scenarios']['edit_matrix']['digest'] == golden_digest('matrix_a')


def test_package_keys_deterministic_for_repeated_same_report_generation():
    """Validate package keys are deterministic across repeated runs."""
    first = run_scenario('direct_edit')['package_keys']
    second = run_scenario('direct_edit')['package_keys']
    assert first == second


def test_package_keys_exist_for_every_package():
    """Validate test package keys exist for every package."""
    report = run_report()
    direct = run_scenario('direct_edit')
    assert set(report['package_keys'].keys()) == set(direct['package_keys'].keys())


def test_package_key_values_are_non_empty_strings():
    """Validate test package key values are non empty strings."""
    keys = run_scenario('direct_edit')['package_keys']
    assert all(isinstance(v, str) and len(v) > 0 for v in keys.values())


def test_keys_change_between_direct_and_transitive_edits():
    """Validate test keys change between direct and transitive edits."""
    direct = run_scenario('direct_edit')['package_keys']
    transitive = run_scenario('transitive_edit')['package_keys']
    assert direct != transitive


def test_package_keys_match_report_for_same_content_run():
    """Validate report package keys are content-parity equivalent."""
    report = run_report()
    direct = run_scenario('direct_edit')
    assert report['package_keys'] == direct['package_keys']


def test_top_level_digests_are_hex():
    """Validate test top level digests are hex."""
    report = run_report()
    for name in ('baseline_digest', 'clean_repeat_digest'):
        assert len(report[name]) == 64
        assert report[name] == report[name].lower()
        int(report[name], 16)


def test_scenario_digests_are_hex():
    """Validate test scenario digests are hex."""
    report = run_report()
    for entry in report['scenarios'].values():
        assert len(entry['digest']) == 64
        assert entry['digest'] == entry['digest'].lower()
        int(entry['digest'], 16)


def test_direct_rebuild_matches_independent_dependency_closure():
    """Validate direct scenario rebuilt set equals independent closure model."""
    expected = expected_rebuild_set_for_edits([load_edit_fixture('direct_api_add_symbol')])
    actual = set(run_scenario('direct_edit')['rebuilt'])
    assert actual == expected


def test_transitive_rebuild_matches_independent_dependency_closure():
    """Validate transitive scenario rebuilt set equals independent closure model."""
    expected = expected_rebuild_set_for_edits([load_edit_fixture('transitive_base_add_symbol')])
    actual = set(run_scenario('transitive_edit')['rebuilt'])
    assert actual == expected


def test_report_direct_rebuild_matches_independent_dependency_closure():
    """Validate report direct rebuilt list equals independent closure model."""
    expected = expected_rebuild_set_for_edits([load_edit_fixture('direct_api_add_symbol')])
    report = run_report()
    actual = set(report['scenarios']['direct_edit']['rebuilt'])
    assert actual == expected


def test_report_transitive_rebuild_matches_independent_dependency_closure():
    """Validate report transitive rebuilt list equals independent closure model."""
    expected = expected_rebuild_set_for_edits([load_edit_fixture('transitive_base_add_symbol')])
    report = run_report()
    actual = set(report['scenarios']['transitive_edit']['rebuilt'])
    assert actual == expected


def test_matrix_a_rebuild_matches_independent_dependency_closure():
    """Validate matrix A rebuilt set equals independent closure model."""
    expected = expected_rebuild_set_for_edits(load_edit_fixture('matrix_a'))
    actual = set(run_scenario('matrix_a')['rebuilt'])
    assert actual == expected


def test_matrix_b_rebuild_matches_independent_dependency_closure():
    """Validate matrix B rebuilt set equals independent closure model."""
    expected = expected_rebuild_set_for_edits(load_edit_fixture('matrix_b'))
    actual = set(run_scenario('matrix_b')['rebuilt'])
    assert actual == expected


def test_report_changes_when_direct_edit_fixture_changes():
    """Validate report and keys react to changed generated-content inputs."""
    edit_path = ROOT / 'environment/fixtures/edits/direct_api_add_symbol.json'
    with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp:
        backup = Path(tmp.name)
    try:
        shutil.copy2(edit_path, backup)
        original = json.loads(backup.read_text())
        baseline = run_report()
        try:
            modified = dict(original)
            modified['value'] = 'HealthCheckV2'
            edit_path.write_text(json.dumps(modified, indent=2) + '\n')
            mutated = run_report()
        finally:
            shutil.copy2(backup, edit_path)
    finally:
        backup.unlink(missing_ok=True)

    assert baseline['scenarios']['direct_edit']['digest'] != mutated['scenarios']['direct_edit']['digest']
    assert baseline['package_keys'] != mutated['package_keys']
