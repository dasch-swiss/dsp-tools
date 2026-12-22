# Exceptions

An exception for a problem or for an error of the server comes only out of `expect()` and `expect_report()`.
The exceptions have two branches:

- [`ExpectationFailedError`][dsp_vre.vre_results.ExpectationFailedError]: the operation answered with a problem.
  Each [kind of problem](problems.md) has one subclass, for example
  [`BadCredentialsError`][dsp_vre.vre_results.BadCredentialsError] for
  [`BadCredentials`][dsp_vre.vre_results.BadCredentials].
  The field `problem` holds the problem.
- [`DefectError`][dsp_vre.vre_results.DefectError]: the operation could not give an answer. The subclass says what you
  can do next.

| Defect                                                           | What you can do                                           |
| ---------------------------------------------------------------- | --------------------------------------------------------- |
| [`ConnectionLostError`][dsp_vre.vre_results.ConnectionLostError] | Check the connection and call the operation again.        |
| [`NotLoggedInError`][dsp_vre.vre_results.NotLoggedInError]       | Log in again and call the operation with the new session. |
| [`ServerError`][dsp_vre.vre_results.ServerError]                 | Call the operation again. A new attempt can help.         |
| [`InternalError`][dsp_vre.vre_results.InternalError]             | Report the problem. A new attempt does not help.          |

The package raises only the subclasses of [`InternalError`][dsp_vre.vre_results.InternalError]. An `except` for
[`InternalError`][dsp_vre.vre_results.InternalError] catches all of them.

## One Expected Problem

If you expect one kind of problem, catch its exception:

```python
{% include "../../examples/expected_problem.py" %}
```

mypy does not check that the operation can return the kind. If it cannot, the `except` block never runs.
For this check, use [`match`](results.md#handle-a-result) on the result.

## Reference

::: dsp_vre.vre_results.ExpectationFailedError

::: dsp_vre.vre_results.AlreadyExistsError

::: dsp_vre.vre_results.BadCredentialsError

::: dsp_vre.vre_results.ConflictError

::: dsp_vre.vre_results.InvalidInputError

::: dsp_vre.vre_results.MissingRightError

::: dsp_vre.vre_results.NotAttemptedError

::: dsp_vre.vre_results.NotFoundError

::: dsp_vre.vre_results.OutcomeUnknownError

::: dsp_vre.vre_results.RejectedError

::: dsp_vre.vre_results.UserMismatchError

::: dsp_vre.vre_results.VisibilityMismatchError

::: dsp_vre.vre_results.DefectError

::: dsp_vre.vre_results.ConnectionLostError

::: dsp_vre.vre_results.NotLoggedInError

::: dsp_vre.vre_results.ServerError

::: dsp_vre.vre_results.InternalError

::: dsp_vre.vre_results.UnexpectedStatusError

::: dsp_vre.vre_results.MalformedAnswerError

::: dsp_vre.vre_results.UnsupportedDataError
