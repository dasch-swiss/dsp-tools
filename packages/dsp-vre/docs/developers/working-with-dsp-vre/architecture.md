# Architecture

The public modules hold the dataclasses, the factories and the operations.
The private package `_create/` writes the items to the server.
Only `set_up.py` and `permissions/users.py` import it.
The boundaries are in `ARCH-MAP.md` at the root of the repository.

The server code in `_create/server/` and `_create/serialisation/` is a copy of the code of `dsp-tools create`.
It does not know the public dataclasses. Two modules connect the two sides:

- `_create/to_parsed.py` converts the public dataclasses into the `Parsed*` models of the server code.
  The domain pages show the conversions of each domain.
- `_create/to_result.py` converts the outcome of the server code into the public `Result`.
  See [Problems](problems.md).

These conversions of `to_parsed` are the same in all domains:

| Public value                         | Server value                                                                      |
| ------------------------------------ | --------------------------------------------------------------------------------- |
| `Labels`, `Comments`, `Descriptions` | `{lang: text}` without the empty languages (`_texts`). Empty comments are `None`. |

The decisions about the interface are in [ADR 0001](../adr/0001-public-interface.md).
The design of `create` is in `create-interface.md` and `create-usage.md`, in the `docs/` folder of this package on
GitHub.
