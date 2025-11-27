#!/usr/bin/env python3
"""
JSON Schema Validator REST API Server (BUGGY VERSION)

This server has several bugs that need to be fixed:
1. Boolean values are incorrectly identified as integers
2. Empty arrays crash the server
3. Nested object properties are not recursively processed
4. The /health endpoint returns wrong status code
5. Schema validation errors don't include proper JSONPath

Endpoints:
- POST /schema/generate - Generate JSON Schema from sample data
- POST /schema/validate - Validate data against schema
- POST /schema/compare - Compare two JSON objects
- POST /schema/diff - Diff two JSON Schemas
- GET /health - Health check
"""

import re
from flask import Flask, request, jsonify
from jsonschema import Draft7Validator
from typing import Any

app = Flask(__name__)

# =============================================================================
# Schema Generation Logic (HAS BUGS)
# =============================================================================


def infer_type(value: Any) -> dict:
    """Infer JSON Schema type from a Python value.

    BUG: This function checks int before bool, causing True/False to be
    identified as integers since bool is a subclass of int in Python.
    """
    if value is None:
        return {"type": "null"}
    # BUG: int check comes before bool check
    if isinstance(value, int):
        return {"type": "integer"}
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, float):
        return {"type": "number"}
    if isinstance(value, str):
        return {"type": "string"}
    if isinstance(value, list):
        return infer_array_schema(value)
    if isinstance(value, dict):
        return infer_object_schema(value)
    return {"type": "string"}


def infer_array_schema(arr: list) -> dict:
    """Infer schema for an array.

    BUG: Crashes with IndexError when array is empty.
    """
    schema = {"type": "array"}
    # BUG: No check for empty array before accessing arr[0]
    first_item = arr[0]
    schema["items"] = infer_type(first_item)
    return schema


def infer_object_schema(obj: dict) -> dict:
    """Infer schema for an object.

    BUG: Does not recursively process nested objects properly.
    """
    schema = {"type": "object", "properties": {}, "required": []}

    for key, value in obj.items():
        # BUG: Just sets type as string for all values, doesn't recurse
        if isinstance(value, dict):
            schema["properties"][key] = {"type": "object"}
        elif isinstance(value, list):
            schema["properties"][key] = {"type": "array"}
        else:
            schema["properties"][key] = infer_type(value)
        schema["required"].append(key)

    schema["required"] = sorted(schema["required"])
    return schema


def generate_schema(data: Any) -> dict:
    """Generate a complete JSON Schema Draft 7 from data."""
    schema = infer_type(data)
    schema["$schema"] = "http://json-schema.org/draft-07/schema#"
    return schema


# =============================================================================
# Validation Logic (HAS BUGS)
# =============================================================================


def validate_data_against_schema(schema: dict, data: Any) -> tuple:
    """Validate data against a JSON Schema.

    BUG: Error paths are not proper JSONPath format.
    """
    errors = []

    try:
        validator = Draft7Validator(schema)
        validation_errors = list(validator.iter_errors(data))

        for error in validation_errors:
            # BUG: Path is just joined with "/" instead of proper JSONPath
            path = "/" + "/".join(str(p) for p in error.absolute_path)
            errors.append({"path": path, "message": error.message})

        return len(errors) == 0, errors

    except Exception as e:
        errors.append({"path": "/", "message": str(e)})
        return False, errors


# =============================================================================
# Schema Comparison Logic
# =============================================================================


def get_type_name(value: Any) -> str:
    """Get the JSON type name for a value."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def compare_objects(obj1: Any, obj2: Any, path: str = "$") -> list:
    """Recursively compare two objects and return differences."""
    differences = []

    type1 = get_type_name(obj1)
    type2 = get_type_name(obj2)

    if type1 != type2:
        differences.append(
            {
                "path": path,
                "status": "type_mismatch",
                "type1": type1,
                "type2": type2,
                "message": f"Type mismatch at {path}: {type1} vs {type2}",
            }
        )
        return differences

    if type1 == "object":
        keys1 = set(obj1.keys())
        keys2 = set(obj2.keys())

        for key in keys1 - keys2:
            differences.append(
                {
                    "path": f"{path}.{key}",
                    "status": "missing_in_second",
                    "type1": get_type_name(obj1[key]),
                    "type2": None,
                    "message": f"Property '{key}' exists in first but not in second",
                }
            )

        for key in keys2 - keys1:
            differences.append(
                {
                    "path": f"{path}.{key}",
                    "status": "missing_in_first",
                    "type1": None,
                    "type2": get_type_name(obj2[key]),
                    "message": f"Property '{key}' exists in second but not in first",
                }
            )

        for key in keys1 & keys2:
            nested_diffs = compare_objects(obj1[key], obj2[key], f"{path}.{key}")
            differences.extend(nested_diffs)

    elif type1 == "array":
        if obj1 and obj2:
            nested_diffs = compare_objects(obj1[0], obj2[0], f"{path}[0]")
            differences.extend(nested_diffs)

    return differences


def get_common_properties(obj1: dict, obj2: dict) -> list:
    """Get list of common property names between two objects."""
    if not isinstance(obj1, dict) or not isinstance(obj2, dict):
        return []
    return sorted(list(set(obj1.keys()) & set(obj2.keys())))


# =============================================================================
# Schema Diff Logic
# =============================================================================


def diff_schemas(schema1: dict, schema2: dict, path: str = "$") -> list:
    """Generate detailed diff between two JSON Schemas."""
    differences = []

    type1 = schema1.get("type")
    type2 = schema2.get("type")

    if type1 != type2:
        differences.append(
            {
                "path": path,
                "change_type": "type_changed",
                "old_value": type1,
                "new_value": type2,
                "message": f"Type changed from '{type1}' to '{type2}'",
            }
        )

    props1 = schema1.get("properties", {})
    props2 = schema2.get("properties", {})

    keys1 = set(props1.keys())
    keys2 = set(props2.keys())

    for key in keys2 - keys1:
        differences.append(
            {
                "path": f"{path}.properties.{key}",
                "change_type": "added",
                "old_value": None,
                "new_value": props2[key],
                "message": f"Property '{key}' was added",
            }
        )

    for key in keys1 - keys2:
        differences.append(
            {
                "path": f"{path}.properties.{key}",
                "change_type": "removed",
                "old_value": props1[key],
                "new_value": None,
                "message": f"Property '{key}' was removed",
            }
        )

    for key in keys1 & keys2:
        nested_diffs = diff_schemas(
            props1[key], props2[key], f"{path}.properties.{key}"
        )
        differences.extend(nested_diffs)

    return differences


def generate_diff_summary(differences: list) -> dict:
    """Generate summary from diff results."""
    summary = {
        "added_properties": [],
        "removed_properties": [],
        "modified_properties": [],
        "type_changes": [],
    }

    for diff in differences:
        change_type = diff.get("change_type", "")
        path = diff.get("path", "")

        prop_match = re.search(r"\.properties\.(\w+)$", path)
        prop_name = prop_match.group(1) if prop_match else path

        if change_type == "added":
            summary["added_properties"].append(prop_name)
        elif change_type == "removed":
            summary["removed_properties"].append(prop_name)
        elif change_type == "modified":
            summary["modified_properties"].append(prop_name)
        elif change_type == "type_changed":
            summary["type_changes"].append(prop_name)

    return summary


# =============================================================================
# API Endpoints
# =============================================================================


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint.

    BUG: Returns 201 status code instead of 200.
    """
    return jsonify({"status": "healthy", "version": "1.0.0"}), 201  # BUG: Should be 200


@app.route("/schema/generate", methods=["POST"])
def schema_generate():
    """Generate JSON Schema from sample data."""
    try:
        body = request.get_json()

        if body is None:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Request body must be valid JSON",
                    },
                }
            ), 400

        if "data" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: data",
                    },
                }
            ), 400

        data = body["data"]
        schema = generate_schema(data)

        return jsonify({"success": True, "schema": schema})

    except Exception as e:
        return jsonify(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(e)}}
        ), 500


@app.route("/schema/validate", methods=["POST"])
def schema_validate():
    """Validate data against a provided schema."""
    try:
        body = request.get_json()

        if body is None:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Request body must be valid JSON",
                    },
                }
            ), 400

        if "schema" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: schema",
                    },
                }
            ), 400

        if "data" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: data",
                    },
                }
            ), 400

        schema = body["schema"]
        data = body["data"]

        is_valid, errors = validate_data_against_schema(schema, data)

        return jsonify({"success": True, "valid": is_valid, "errors": errors})

    except Exception as e:
        return jsonify(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(e)}}
        ), 500


@app.route("/schema/compare", methods=["POST"])
def schema_compare():
    """Compare two JSON objects for schema compatibility."""
    try:
        body = request.get_json()

        if body is None:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Request body must be valid JSON",
                    },
                }
            ), 400

        if "json1" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: json1",
                    },
                }
            ), 400

        if "json2" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: json2",
                    },
                }
            ), 400

        json1 = body["json1"]
        json2 = body["json2"]

        schema1 = generate_schema(json1)
        schema2 = generate_schema(json2)

        differences = compare_objects(json1, json2)
        common_props = get_common_properties(json1, json2)
        same_schema = len(differences) == 0

        return jsonify(
            {
                "success": True,
                "same_schema": same_schema,
                "differences": differences,
                "common_properties": common_props,
                "schema1": schema1,
                "schema2": schema2,
            }
        )

    except Exception as e:
        return jsonify(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(e)}}
        ), 500


@app.route("/schema/diff", methods=["POST"])
def schema_diff():
    """Generate detailed diff between two JSON Schemas."""
    try:
        body = request.get_json()

        if body is None:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Request body must be valid JSON",
                    },
                }
            ), 400

        if "schema1" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: schema1",
                    },
                }
            ), 400

        if "schema2" not in body:
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_REQUEST",
                        "message": "Missing required field: schema2",
                    },
                }
            ), 400

        schema1 = body["schema1"]
        schema2 = body["schema2"]

        differences = diff_schemas(schema1, schema2)
        summary = generate_diff_summary(differences)
        identical = len(differences) == 0

        return jsonify(
            {
                "success": True,
                "identical": identical,
                "differences": differences,
                "summary": summary,
            }
        )

    except Exception as e:
        return jsonify(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(e)}}
        ), 500


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True)
