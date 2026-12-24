# Problem Handling: Code Examples

The basis for the discussion of `../../problem-handling.md`.
Both files do one thing: a caller tells the user what to do for each type of problem.
They get the same problems and print the same lines.

| File                | Content                                                              |
| ------------------- | -------------------------------------------------------------------- |
| `today.py`          | The caller with the 3 result classes and the 27 kinds of today.      |
| `proposal.py`       | The caller with one `Result` and 4 categories.                       |
| `proposal_stubs.py` | The proposed API that `proposal.py` uses: `Result`, `ProblemGroups`. |

Run `uv run python today.py` and `uv run python proposal.py` in this folder.

## Differences

| `today.py`                                                                   | `proposal.py`                                 |
| ---------------------------------------------------------------------------- | --------------------------------------------- |
| A `match` on the 3 result classes gets the problems.                         | `result.problems` holds them.                 |
| A `match` on 27 kinds sorts each problem. The caller invents the categories. | One `for` loop for each category field.       |
| The signature says `Result`, thus the caller handles all 27 kinds.           | The caller handles 4 categories.              |
| A new kind makes `assert_never` fail. Each caller then changes.              | A new kind goes into its category. No change. |
