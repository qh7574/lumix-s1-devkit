"""Offline, read-only exploration intake. Never executes a command or admits PASS."""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


PROJECT_ROOT = Path(__file__).absolute().parents[2]
MAX_JSON_BYTES = 4 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")
GIT_ID = re.compile(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})\Z")
FIELDS = (
    "profile_id", "qemu.binary", "qemu.git_commit", "qemu.build", "board.argv",
    "firmware", "media.source", "media.workdisk.source", "media.workdisk.derivation",
    "input.configuration", "timing", "observations.graphics", "observations.input",
    "reproduction.argv", "evidence.image_interaction", "authenticity_limits",
)
TOP_LEVEL = {field.split(".")[0] for field in FIELDS}
ARTIFACT_FIELDS = ("qemu.binary", "media.source", "media.workdisk.source")
MAP_TARGETS = set(FIELDS) | {field + "." + member for field in ARTIFACT_FIELDS
                            for member in ("path", "sha256")}


class IntakeError(ValueError):
    """Unsafe or contradictory published material; no preparation is returned."""


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(value):
    return hashlib.sha256(encoded(value).encode("utf-8")).hexdigest()


def present(value):
    return value is not None and value != "" and value != [] and value != {}


def get_field(value, dotted):
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def set_field(value, dotted, item):
    parts = dotted.split(".")
    if dotted not in MAP_TARGETS:
        raise IntakeError(f"unsupported canonical target: {dotted}")
    for part in parts[:-1]:
        if part not in value:
            value[part] = {}
        if not isinstance(value[part], dict):
            raise IntakeError(f"conflicting canonical target: {dotted}")
        value = value[part]
    value[parts[-1]] = copy.deepcopy(item)


def pointer(value, text):
    """RFC 6901 object/array pointer; never evaluates expressions."""
    if not isinstance(text, str) or (text and not text.startswith("/")):
        raise IntakeError("source pointer must be an RFC 6901 pointer")
    if not text:
        return copy.deepcopy(value)
    for token in text[1:].split("/"):
        if re.search(r"~(?![01])", token):
            raise IntakeError(f"invalid JSON pointer: {text}")
        token = token.replace("~1", "/").replace("~0", "~")
        try:
            if isinstance(value, list):
                if not re.fullmatch(r"0|[1-9][0-9]*", token):
                    raise ValueError("array index")
                value = value[int(token)]
            elif isinstance(value, dict):
                value = value[token]
            else:
                raise TypeError("pointer parent")
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise IntakeError(f"unresolved JSON pointer: {text}") from error
    return copy.deepcopy(value)


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise IntakeError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


class LocalReader:
    """Use no-follow openat for every component, including artifact reads."""

    def __init__(self, root):
        self.root = Path(os.path.abspath(root))
        try:
            self.root.relative_to(PROJECT_ROOT)
        except ValueError as error:
            raise IntakeError("root must be inside this project") from error
        # The CLI uses PROJECT_ROOT; nested roots are for in-project fixtures.
        cursor = PROJECT_ROOT
        for part in self.root.relative_to(PROJECT_ROOT).parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise IntakeError("linked project root")
        if self.root.is_symlink():
            raise IntakeError("linked project root")
        self.device = self.root.stat().st_dev
        self.verified = {}
        self.identities = {}

    def relative(self, name):
        if not isinstance(name, str) or not name or any(c in name for c in ("\\", ":", "\0")):
            raise IntakeError(f"invalid local path: {name!r}")
        path = Path(name)
        if ".." in path.parts:
            raise IntakeError(f"parent traversal: {name}")
        if path.is_absolute():
            try:
                path = path.relative_to(self.root)
            except ValueError as error:
                raise IntakeError(f"path outside project: {name}") from error
        if not path.parts:
            raise IntakeError("file path required")
        return path

    def open(self, name):
        path = self.relative(name)
        descriptors = []
        try:
            directory = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            descriptors.append(directory)
            for part in path.parts[:-1]:
                directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                    dir_fd=directory)
                descriptors.append(directory)
                if os.fstat(directory).st_dev != self.device:
                    raise IntakeError(f"different filesystem: {name}")
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                                 dir_fd=directory)
            descriptors.append(descriptor)
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_dev != self.device:
                raise IntakeError(f"nonregular or nonlocal file: {name}")
            stream = os.fdopen(descriptor, "rb")
            descriptors.pop()
            return stream
        except OSError as error:
            raise IntakeError(f"unreadable or linked local file: {name}: {error.strerror}") from error
        finally:
            for descriptor in reversed(descriptors):
                os.close(descriptor)

    def check_path(self, name):
        with self.open(name):
            pass

    def check_argv_path(self, name):
        """Reject linked existing argv paths; future output names may be absent."""
        relative = self.relative(name)
        cursor = self.root
        for part in relative.parts:
            cursor = cursor / part
            try:
                metadata = cursor.lstat()
            except FileNotFoundError:
                break
            if stat.S_ISLNK(metadata.st_mode) or metadata.st_dev != self.device:
                raise IntakeError(f"linked or nonlocal argv path: {name}")

    def artifact(self, record):
        name, expected = record["path"], record["sha256"]
        if not isinstance(expected, str) or not SHA256.fullmatch(expected):
            raise IntakeError(f"invalid SHA256 for {name!r}")
        relative = self.relative(name).as_posix()
        with self.open(name) as stream:
            def identity():
                row = os.fstat(stream.fileno())
                return (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns, row.st_ctime_ns)
            before = identity()
            if relative in self.verified:
                if before != self.identities[relative]:
                    raise IntakeError(f"artifact changed during intake: {name}")
                actual = self.verified[relative]
            else:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
                if before != identity():
                    raise IntakeError(f"artifact changed during intake: {name}")
        if actual != expected.lower():
            raise IntakeError(f"SHA256 mismatch: {name}")
        self.verified[relative] = actual
        self.identities[relative] = before

    def json(self, name):
        with self.open(name) as stream:
            raw = stream.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise IntakeError("JSON exceeds 4 MiB limit")
        try:
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates,
                               parse_constant=lambda value: (_ for _ in ()).throw(
                                   IntakeError(f"nonfinite JSON number: {value}")))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise IntakeError(f"invalid JSON: {name}: {error}") from error
        if not isinstance(value, dict):
            raise IntakeError("published JSON must be an object")
        return value, {"path": self.relative(name).as_posix(),
                       "sha256": hashlib.sha256(raw).hexdigest()}


def positive_claim(value):
    if value is True or (isinstance(value, (int, float)) and value > 0):
        return True
    if isinstance(value, str):
        normalized = value.strip().upper().replace("-", "_").replace(" ", "_")
        return normalized in ("PASS", "FORMAL_PASS", "ADMITTED", "TRUE", "COMPLETE", "ACCEPTED")
    return False


def inspect_material(value, reader, context="publication", formal=False):
    """Validate explicit references even when a mapping does not consume them."""
    if isinstance(value, dict):
        scope = value.get("scope", "")
        formal |= isinstance(scope, str) and bool(re.search(r"formal|acceptance", scope, re.I))
        if present(value.get("path")) and present(value.get("sha256")):
            reader.artifact(value)
        for key, item in value.items():
            lowered = key.lower().replace("-", "_")
            claim_context = formal or "formal" in lowered or "admission" in lowered
            if lowered in ("acceptance", "acceptance_status", "acceptance_result"):
                claim_context = True
            if lowered in ("admitted", "complete_baseline_pass", "baseline_pass"):
                claim_context = True
            if claim_context and not isinstance(item, (dict, list)):
                if positive_claim(item):
                    raise IntakeError(f"exploration cannot claim formal admission: {context}.{key}")
            if isinstance(item, str) and item.strip().upper().replace(" ", "_").replace("-", "_") in ("FORMAL_PASS", "ADMITTED"):
                raise IntakeError(f"exploration cannot claim formal admission: {context}.{key}")
            if (lowered == "path" or lowered.endswith("_path")) and present(item):
                reader.check_path(item)
            inspect_material(item, reader, f"{context}.{key}", claim_context)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            inspect_material(item, reader, f"{context}[{index}]", formal)
    elif formal and positive_claim(value):
        raise IntakeError(f"exploration cannot claim formal admission: {context}")


def validate_argv(value, reader, label):
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v for v in value):
        raise IntakeError(f"{label} must be a nonempty argv string array")
    for arg in value:
        # Check path-bearing tokens lexically without opening command arguments.
        for token in re.split(r"[,=]", arg):
            if "\0" in token or "\\" in token or re.match(r"[A-Za-z]:", token):
                raise IntakeError(f"nonlocal argv token in {label}")
            if token.startswith("/") or ".." in Path(token).parts:
                reader.relative(token)
            if not token.startswith("-") and "/" in token:
                reader.check_argv_path(token)


def normalize(raw, mapping, reader):
    inspect_material(raw, reader)
    result = {key: copy.deepcopy(raw[key]) for key in TOP_LEVEL if key in raw}
    origins = {field: "publication" for field in FIELDS if present(get_field(result, field))}
    if mapping is not None:
        if set(mapping) - {"fields", "declarations"}:
            raise IntakeError("field map accepts only fields and declarations")
        inspect_material(mapping, reader, "mapping")
        used = set()
        for section in ("fields", "declarations"):
            rows = mapping.get(section, {})
            if not isinstance(rows, dict):
                raise IntakeError(f"mapping {section} must be an object")
            for target, source in rows.items():
                if target in used:
                    raise IntakeError(f"duplicate mapping target: {target}")
                used.add(target)
                value = pointer(raw, source) if section == "fields" else source
                set_field(result, target, value)
                origins[target] = {"kind": section, "source": source if section == "fields" else "explicit declaration"}
    inspect_material(result, reader, "canonical")
    return result, origins


def validate_configuration(config, reader):
    missing = []

    def need(label, value):
        if not present(value):
            missing.append(label)
            return False
        return True

    def text(label, value):
        if need(label, value) and (not isinstance(value, str) or not value.strip()):
            raise IntakeError(f"{label} must be nonempty text")

    def artifact(label, value):
        if not need(label, value):
            return
        if not isinstance(value, dict):
            raise IntakeError(f"{label} must contain path and sha256")
        path_ok = need(label + ".path", value.get("path"))
        hash_ok = need(label + ".sha256", value.get("sha256"))
        if path_ok:
            reader.check_path(value["path"])
        if path_ok and hash_ok:
            reader.artifact(value)

    for field in FIELDS:
        value = get_field(config, field)
        if field in ("qemu.binary", "media.source", "media.workdisk.source"):
            artifact(field, value)
        elif field in ("board.argv", "reproduction.argv"):
            if need(field, value):
                validate_argv(value, reader, field)
        elif field in ("firmware", "evidence.image_interaction"):
            if not need(field, value):
                continue
            if not isinstance(value, list):
                raise IntakeError(f"{field} must be an artifact array")
            for index, row in enumerate(value):
                label = f"{field}[{index}]"
                artifact(label, row)
                if field == "evidence.image_interaction" and isinstance(row, dict):
                    text(label + ".interaction", row.get("interaction"))
                    text(label + ".observation", row.get("observation"))
        elif field in ("observations.graphics", "observations.input", "authenticity_limits"):
            if need(field, value) and (not isinstance(value, list) or
                                      not all(isinstance(v, str) and v.strip() for v in value)):
                raise IntakeError(f"{field} must be a nonempty text array")
        elif field in ("qemu.build", "input.configuration", "timing"):
            if need(field, value) and not isinstance(value, dict):
                raise IntakeError(f"{field} must be a nonempty declaration object")
        else:
            text(field, value)
    commit = get_field(config, "qemu.git_commit")
    if present(commit) and (not isinstance(commit, str) or not GIT_ID.fullmatch(commit)):
        raise IntakeError("qemu.git_commit must be a full 40/64 digit Git object id")
    return sorted(set(missing))


def load_profile(reader, publication, field_map=None):
    raw, source = reader.json(publication)
    mapping, map_source = reader.json(field_map) if field_map else (None, None)
    config, origins = normalize(raw, mapping, reader)
    missing = validate_configuration(config, reader)
    return {"publication": source, "field_map": map_source, "configuration": config,
            "configuration_sha256": fingerprint(config), "field_origins": origins,
            "missing_fields": missing,
            "exploratory_result_claims": {key: raw[key] for key in ("status", "result", "scope") if key in raw}}


def prepare(root, publication, field_map=None, comparison=None, comparison_field_map=None):
    """Read only explicitly named project JSON and referenced files; return a plan.

    ``root`` is PROJECT_ROOT in production, or a nested in-project fixture root.
    A complete plan remains NOT_ADMITTED. This function cannot run G6/G7.
    """
    if comparison_field_map and not comparison:
        raise IntakeError("comparison field map requires a comparison publication")
    reader = LocalReader(root)
    a = load_profile(reader, publication, field_map)
    b = load_profile(reader, comparison, comparison_field_map) if comparison else None
    g7_missing = []
    differences = {}
    if b is None:
        g7_missing.append("independent_profile_B")
    else:
        g7_missing.extend("B." + field for field in b["missing_fields"])
        ca, cb = a["configuration"], b["configuration"]
        if get_field(ca, "profile_id") == get_field(cb, "profile_id"):
            g7_missing.append("distinct_profile_ids")
        # Profile independence must affect execution configuration, not its label/evidence.
        execution = ("qemu", "board", "firmware", "media", "input", "timing", "reproduction")
        changed = [field for field in execution if ca.get(field) != cb.get(field)]
        if not changed:
            g7_missing.append("independent_execution_configuration")
        for kind in ("graphics", "input"):
            va = get_field(ca, "observations." + kind)
            vb = get_field(cb, "observations." + kind)
            if not present(va) or not present(vb) or set(va) == set(vb):
                g7_missing.append("distinct_observation_points." + kind)
            differences[kind] = {"A": va, "B": vb}
        differences["execution_fields"] = changed
    g7_missing.extend("A." + field for field in a["missing_fields"])
    return {
        "schema_version": 1, "status": "NOT_ADMITTED", "formal_pass_count": 0,
        "mode": "offline_read_only_preparation", "profiles": {"A": a, "B": b},
        "verified_artifacts": dict(sorted(reader.verified.items())),
        "missing_fields": a["missing_fields"],
        "G6": {"status": "NOT_ADMITTED", "formal_pass_count": 0,
               "preparation_complete": not a["missing_fields"],
               "configuration_sha256": a["configuration_sha256"],
               "fixed_configuration": True, "required_rounds": 10,
               "independent_workdisk_each_round": True,
               "workdisk_policy": "fresh derivation from the same pinned source; never reuse a prior round disk",
               "stop_on_first_non_pass": True,
               "rounds": [{"round": n, "profile": "A", "state": "NOT_RUN",
                           "workdisk": None, "configuration_sha256": a["configuration_sha256"]}
                          for n in range(1, 11)]},
        "G7": {"status": "NOT_ADMITTED", "formal_pass_count": 0,
               "preparation_complete": not g7_missing,
               "sequence": ["A", "B", "A"], "independent_workdisk_each_run": True,
               "restore_exact_A_configuration": True, "stop_on_first_non_pass": True,
               "profile_configuration_sha256": {"A": a["configuration_sha256"],
                                                  "B": b["configuration_sha256"] if b else None},
               "observation_point_differences": differences,
               "missing_fields": sorted(set(g7_missing)), "runs": []},
        "limitations": [
            "Published statements and Git/build declarations are not independently authenticated.",
            "Matching file hashes establish referenced bytes only, not real hardware or a successful boot.",
            "Exploratory PASS is not a formal PASS; no formal run has occurred.",
            "No command, VM, QEMU, QMP, GDB, input action or third-party firmware is started.",
            "A separate admission implementation must validate formal evidence and independent disks.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publication", required=True, help="explicit project JSON path")
    parser.add_argument("--field-map", help="optional project JSON with fields/declarations")
    parser.add_argument("--comparison", help="optional independent profile B project JSON")
    parser.add_argument("--comparison-field-map", help="optional profile B field/declaration map")
    args = parser.parse_args(argv)
    try:
        result = prepare(PROJECT_ROOT, args.publication, args.field_map,
                         args.comparison, args.comparison_field_map)
    except (IntakeError, OSError) as error:
        print(json.dumps({"status": "REJECTED", "formal_pass_count": 0, "error": str(error)},
                         ensure_ascii=False, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
