import subprocess
import os
import pytest
import zipfile
import json

PROJECT_DIR = "/app/project"


def test_legacy_jar_version():
    jar_path = f"{PROJECT_DIR}/legacy-lib/target/legacy-lib-1.0-SNAPSHOT.jar"
    assert os.path.exists(jar_path), "Legacy JAR not found"

    with zipfile.ZipFile(jar_path, "r") as z:
        z.extract("com/tbench/legacy/LegacyService.class", "/tmp")

    with open("/tmp/com/tbench/legacy/LegacyService.class", "rb") as f:
        f.seek(6)
        major = int.from_bytes(f.read(2), "big")

    assert major == 52, f"Legacy JAR should be Java 8 (52), but found {major}"


def test_modern_jar_version():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT.jar"
    assert os.path.exists(jar_path), "Modern JAR not found"

    with zipfile.ZipFile(jar_path, "r") as z:
        z.extract("com/tbench/modern/AppKt.class", "/tmp")

    with open("/tmp/com/tbench/modern/AppKt.class", "rb") as f:
        f.seek(6)
        major = int.from_bytes(f.read(2), "big")

    assert major == 61, f"Modern JAR should be Java 17 (61), but found {major}"


def test_shading_relocation():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar"
    assert os.path.exists(jar_path), "Shaded JAR not found"

    found_relocated = False
    with zipfile.ZipFile(jar_path, "r") as z:
        for name in z.namelist():
            if name.startswith("hidden/commons/lang3"):
                found_relocated = True
                break
            if name.startswith("org/apache/commons/lang3"):
                pytest.fail("Found non-relocated commons-lang3 classes")

    assert found_relocated, "Could not find relocated 'hidden/commons' classes"


def test_artifacts_attached():
    base = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT"
    assert os.path.exists(f"{base}-sources.jar"), "Sources JAR not found"
    assert os.path.exists(f"{base}-javadoc.jar"), "Javadoc JAR not found"


def test_sbom_generated():
    sbom_path = f"{PROJECT_DIR}/modern-cli/target/bom.json"
    assert os.path.exists(sbom_path), "SBOM file not found"

    with open(sbom_path) as f:
        sbom = json.load(f)

    assert "bomFormat" in sbom, "Invalid SBOM format"
    assert sbom["bomFormat"] == "CycloneDX", "SBOM format should be CycloneDX"
    assert "components" in sbom, "SBOM missing components"
    assert len(sbom["components"]) > 0, "SBOM has no components listed"


def test_native_image_config():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT.jar"
    assert os.path.exists(jar_path), "Modern JAR not found"

    with zipfile.ZipFile(jar_path, "r") as z:
        names = z.namelist()

        reflect_path = "META-INF/native-image/com.tbench/modern-cli/reflect-config.json"
        resource_path = "META-INF/native-image/com.tbench/modern-cli/resource-config.json"

        assert reflect_path in names, "reflect-config.json not found in JAR"
        assert resource_path in names, "resource-config.json not found in JAR"

        with z.open(reflect_path) as rf:
            reflect_config = json.load(rf)
            class_names = [c.get("name", "") for c in reflect_config]
            assert "com.tbench.modern.SourceData" in class_names, (
                "SourceData not in reflect-config"
            )
            assert "com.tbench.modern.TargetDTO" in class_names, (
                "TargetDTO not in reflect-config"
            )


def test_execution_output():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar"
    assert os.path.exists(jar_path), "Shaded JAR not found"

    res = subprocess.run(["java", "-jar", jar_path], capture_output=True, text=True)

    assert res.returncode == 0, f"JAR execution failed: {res.stderr}"
    expected = "Legacy(v8) says: Hello | Modern(v17) mapped: DTO[Legacy(v8) says: Hello]"
    assert expected in res.stdout.strip(), (
        f"Expected output '{expected}' not found, got: {res.stdout}"
    )


def test_manifest_entries():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar"
    assert os.path.exists(jar_path), "Shaded JAR not found"

    with zipfile.ZipFile(jar_path, "r") as z:
        manifest_content = z.read("META-INF/MANIFEST.MF").decode("utf-8")

    assert "Implementation-Title: modern-cli" in manifest_content, (
        "Missing Implementation-Title in manifest"
    )
    assert "Implementation-Version: 1.0-SNAPSHOT" in manifest_content, (
        "Missing Implementation-Version in manifest"
    )
    assert "Implementation-Vendor: com.tbench" in manifest_content, (
        "Missing Implementation-Vendor in manifest"
    )
    assert "Build-Jdk:" in manifest_content, "Missing Build-Jdk in manifest"
    assert "Created-By:" in manifest_content, "Missing Created-By in manifest"


def test_build_properties_filtered():
    jar_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT.jar"
    assert os.path.exists(jar_path), "Modern JAR not found"

    with zipfile.ZipFile(jar_path, "r") as z:
        assert "build.properties" in z.namelist(), "build.properties not found in JAR"
        props_content = z.read("build.properties").decode("utf-8")

    assert "build.version=1.0-SNAPSHOT" in props_content, (
        f"build.version not filtered, got: {props_content}"
    )
    assert "build.artifact=modern-cli" in props_content, (
        f"build.artifact not filtered, got: {props_content}"
    )
    assert "${" not in props_content, (
        f"Resource filtering failed - placeholders still present: {props_content}"
    )


def test_checksum_generated():
    checksum_path = f"{PROJECT_DIR}/modern-cli/target/modern-cli-1.0-SNAPSHOT-shaded.jar.sha256"
    assert os.path.exists(checksum_path), "SHA-256 checksum file not found"

    with open(checksum_path) as f:
        checksum = f.read().strip()

    assert len(checksum) == 64, f"Invalid SHA-256 checksum length: {len(checksum)}"
    assert all(c in "0123456789abcdef" for c in checksum.lower()), (
        f"Invalid SHA-256 checksum format: {checksum}"
    )