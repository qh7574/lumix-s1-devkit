# Exploration intake and G6/G7 preparation interface

`exploration_intake.py` is a standard-library-only, offline reader for explicitly
named project-local JSON publications. It prepares candidate profiles for later
formal review. It does not run reproduction commands, launch QEMU/VMs, inspect
GDB/QMP, perform input, admit an acceptance result, or contact a third party.

## Invocation

Run from the project root, naming only the publication files to import:

```text
python3 -B tools/s1_baseline/exploration_intake.py \
  --publication path/to/exploration.json \
  [--field-map path/to/field-map.json] \
  [--comparison path/to/independent-profile.json \
   --comparison-field-map path/to/comparison-field-map.json]
```

The result is JSON on stdout; unsafe or inconsistent source material produces a
`REJECTED` JSON error on stderr and exit status 2. The program never saves over
the source. An artifact is represented as `{"path": "...", "sha256": "..."}`;
paths are relative to the project root (or to the explicit in-project fixture
root used by the Python API). Each referenced artifact is read as a regular
file without following symlinks and its SHA-256 is checked. Parent traversal,
root escapes, cross-filesystem references, duplicate JSON keys, and non-JSON
execution-like material are not interpreted as commands.

## Canonical profile

All values are publication declarations. A direct canonical JSON profile uses
these fields; optional `field-map.json` files can map a different source schema
without requiring the publisher to change its files.

| Field | Expected value |
| --- | --- |
| `profile_id` | Nonempty profile identity |
| `qemu.binary` | Path and SHA-256 of the QEMU executable |
| `qemu.git_commit` | Full 40- or 64-hex Git object id |
| `qemu.build` | Nonempty build declaration object |
| `board.argv` | Nonempty argv array describing the board invocation |
| `firmware` | Array of path/SHA-256 artifact records |
| `media.source` | Path/SHA-256 record for original media and its provenance |
| `media.workdisk.source` | Path/SHA-256 source for a disposable working disk |
| `media.workdisk.derivation` | Declaration for making a fresh disk per run |
| `input.configuration` | Nonempty input setup declaration |
| `timing` | Nonempty timing/deadline declaration |
| `observations.graphics` | Nonempty list of named graphics observation points |
| `observations.input` | Nonempty list of named input observation points |
| `reproduction.argv` | Nonempty argv array for a future reproduction |
| `evidence.image_interaction` | Screenshot/image artifact records with `interaction` and `observation` |
| `authenticity_limits` | Nonempty list of explicit authenticity/interpretation limits |

`field-map.json` has optional `fields` and `declarations` objects. A `fields`
entry maps a canonical dotted field name to a JSON Pointer in the publication;
for example, `{"fields":{"qemu.git_commit":"/metadata/qemu/revision"}}`.
A `declarations` entry supplies a literal declaration for a canonical dotted
field where the publication has no corresponding member. Canonical targets are
limited to the table above; the three single-artifact fields also accept dotted
`.path` and `.sha256` leaf targets when source files store those separately.
The same target cannot occur in both sections.

Example import map:

```json
{
  "fields": {
    "profile_id": "/report/name",
    "qemu.binary": "/emulator/file",
    "qemu.git_commit": "/emulator/revision",
    "board.argv": "/launch/board_args",
    "observations.graphics": "/checks/video",
    "observations.input": "/checks/controls"
  },
  "declarations": {
    "authenticity_limits": ["publisher supplied; not hardware-authenticated"]
  }
}
```

The mappings are explicit, data-only JSON Pointers, not expressions or code.
The intake retains source hashes and records whether canonical values came from
the publication or the optional map. Missing required fields are returned for
review rather than filled with guesses. Any explicit formal PASS/admission
claim in the imported declaration is rejected. A plain exploratory `PASS` is
retained only under `exploratory_result_claims` and never changes the returned
`NOT_ADMITTED` status or `formal_pass_count: 0`.
Fields named `acceptance`, `acceptance_status`, or `acceptance_result` are
treated as formal-claim context even without an explicit formal scope; positive
values such as `PASS`, `COMPLETE`, or `ACCEPTED` are rejected.

## Protocol preparation

G6 preparation binds ten `NOT_RUN` rounds to the same canonical configuration
fingerprint. Each future round requires a fresh working disk derived from the
pinned source; execution must stop at the first non-PASS. The intake does not
create those disks or execute any round.

G7 preparation requires separate A and B profiles, differences in their
execution configuration, and different declared graphics and input observation
points. It describes the planned `A-B-A` sequence and the requirement to restore
the exact A configuration. Runs remain empty and unexecuted. G7 reports its
specific missing requirements until both profiles have enough declarations.
There is no third profile in this preparation interface.

Neither protocol plan proves authenticity or a successful formal trial. A
separate review/admission implementation must establish actual execution,
independent disposable disks, raw evidence integrity, and formal pass criteria.

## Local fixture verification

`test_exploration_intake.py` uses only synthetic files created in a temporary
child of `_scratch/s1-acceptance/exploration-intake-agent-b/`. It is a single
Python process and does not start external commands. Temporary fixture contents
are deleted on completion; the test runner does not retain a log or result JSON.
