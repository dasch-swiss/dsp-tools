# Problem Handling: Code Examples

The basis for the discussion of `../../problem-handling.md`.
The same callers handle the same results, once with the API of today and once with the proposal.

| File                  | Content                                                                         |
| --------------------- | ------------------------------------------------------------------------------- |
| `samples.py`          | Results of today, built from the real problem kinds.                            |
| `today.py`            | The callers with the 3 result classes and the 27 kinds of today.                |
| `proposal_stubs.py`   | The proposed API: `Result` and `ProblemGroups`.                                 |
| `proposal_samples.py` | The results of `samples.py`, as the operations of the proposal return them.     |
| `proposal.py`         | The callers with one `Result` and 4 categories. Only caller code.               |

Run `uv run python today.py` and `uv run python proposal.py` in this folder.
Both make the same decisions on the same samples. Only the format of the output differs.

## Callers

1. dsp-tools `create`: the project exists → ask the user, or exit with code 3. Each later step shows its problems and continues.
2. Set-up script: on prod, each problem stops. On test, only problems of the server let the run continue.
   An operation that wrote nothing always stops.
3. Report of `add_data_model` for a person: the problems grouped by what to do, then the skipped items.

## Samples

| Sample                     | Result           | Content                                                                                                  |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------- |
| `data_model_bad_input`     | `Failure`        | 11 input kinds: format, texts, inheritance circle, cardinality, `part_of`, references, `NotSupportedYet` |
| `data_model_partial_write` | `PartialSuccess` | Created items, 2 skipped items, 2 × `RejectedByServer`                                                   |
| `data_model_no_project`    | `Failure`        | `NotFound`                                                                                               |
| `data_model_server_down`   | `Failure`        | `ServerUnreachable`                                                                                      |
| `project_exists`           | `Failure`        | `AlreadyExists`                                                                                          |
| `membership_mismatch`      | `PartialSuccess` | `UserMismatch`, `UnresolvedReference` (group not on the server), `MissingRight`                          |
| `groups_ok`                | `Success`        | One created group, one skipped group                                                                     |

"seqnum without isPartOf" has no kind: `part_of` creates both properties, thus the input cannot express it.
The nearest kind is `PartOfPropertyInCardinalities`: a class names the seqnum property in its cardinalities.

## Counts (caller code only)

| Measure                             | `today.py`                         | `proposal.py` |
| ----------------------------------- | ---------------------------------- | ------------- |
| Lines (no blank lines, no comments) | 167                                | 42            |
| `case` arms on a problem kind       | 2 × 27 (`category_of`, the report) | 0             |
| Imported kinds and result classes   | 33                                 | 0             |
| Control levels in the report        | 3 (`match`, `for`, `match`)        | 1 (`if`)      |
| ruff `PLR0912` (too many branches)  | Yes, on the report                 | No            |

## Findings

1. The signatures say `Result`, thus a caller handles all 27 kinds.
   `today.py` cannot know if `create_project` returns a `PartialSuccess`, or which kinds `add_data_model` returns.
2. `Failure` has no `skipped` and no `created`. A `case` with `|` must bind the same names,
   thus the report needs one `case` for each result class.
3. The best code of today has 3 helpers: `problems_of`, `category_of`, `wrote_nothing`.
   With them, the callers are almost as short as in `proposal.py`.
   But each caller writes the helpers, and each caller invents its own categories.
4. `assert_never` in `category_of` makes mypy fail if dsp-vre adds a kind. That is a check, but each caller must then change.
   The proposal has no such check: a new kind goes into its category without a caller change.
5. One kind, two meanings: `UnresolvedReference` comes from the validation of the input (`data_model_bad_input`).
   In `add_membership` it also comes from the writes: the group does not exist on the server (`membership_mismatch`).
   The second case is closer to "not found". Both variants put it in "input", because one kind has one category.
