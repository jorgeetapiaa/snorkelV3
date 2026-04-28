"""Milestone 1 tests for the deterministic ImageMagick round builder."""

from pathlib import Path

from helpers import (
    MANIFEST_TOP_LEVEL_KEYS,
    expected_manifest,
    identify_size,
    manifest_key_order,
    render_reference_preview,
    render_reference_tile,
    round_file_names,
    run_builder,
    sha256_file,
)


class TestMilestone1:
    """Validate the builder contract, output shape, and exact raster output."""

    def test_builder_writes_manifest_and_all_expected_assets(self, tmp_path: Path) -> None:
        """The round builder should emit the exact manifest schema and file set."""
        output_dir = tmp_path / "round-output"
        manifest = run_builder(output_dir)

        assert manifest == expected_manifest(output_dir)
        assert manifest_key_order(output_dir / "round.json") == MANIFEST_TOP_LEVEL_KEYS
        assert {path.name for path in output_dir.iterdir() if path.is_file()} == round_file_names()
        assert identify_size(output_dir / "preview.png") == (360, 360)
        for index in range(1, 10):
            assert identify_size(output_dir / f"tile-{index:02d}.png") == (128, 128)

    def test_builder_is_idempotent_and_matches_reference_imagemagick_output(self, tmp_path: Path) -> None:
        """Re-running the builder should keep the same files and the same image bytes."""
        output_dir = tmp_path / "round-output"
        run_builder(output_dir)

        reference_preview = tmp_path / "reference-preview.png"
        render_reference_preview(reference_preview)
        assert sha256_file(output_dir / "preview.png") == sha256_file(reference_preview)

        expected = expected_manifest(output_dir)
        for tile in expected["tiles"]:
            reference_tile = tmp_path / f"reference-{tile['id']}.png"
            render_reference_tile(reference_preview, tile["solvedRow"], tile["solvedCol"], reference_tile)
            assert sha256_file(Path(tile["assetPath"])) == sha256_file(reference_tile)

        before = {path.name: sha256_file(path) for path in output_dir.iterdir() if path.is_file()}
        manifest = run_builder(output_dir)
        after = {path.name: sha256_file(path) for path in output_dir.iterdir() if path.is_file()}

        assert manifest == expected
        assert before == after
