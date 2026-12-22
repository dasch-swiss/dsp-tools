[![PyPI version](https://badge.fury.io/py/dsp-tools.svg)](https://badge.fury.io/py/dsp-tools)


# Getting Started with a Local Stack

With the following commands can start and stop an entire DSP Stack locally with Docker Containers.


## `start-stack`


This command runs a local instance of DSP-API and DSP-APP.

!!! note "Login credentials for DSP-APP"

  To gain system administration rights inside a locally running DSP-APP, 
  login with username `root@example.com` and password `test`.


```bash
uvx dsp-tools start-stack
```

DSP-TOOLS will ask you for permission to clean Docker with a `docker system prune`.
This will remove all unused containers, networks and images.
If you don't know what that means, just type `y` ("yes") and then `Enter`.
In a non-interactive session (e.g. CI, or a shell without a terminal), DSP-TOOLS does not prompt
and skips the prune; pass `--prune` to run it anyway.

The most frequently used options are:

- `--max_file_size=int` (optional, default: `2000`): max. multimedia file size allowed, in MB (max: 100'000)
  If you attempt to upload a multimedia file bigger than `max_file_size`, it will be rejected.
- `--prune` (optional): execute `docker system prune` without asking
- `--no-prune` (optional): don't execute `docker system prune` (and don't ask)

To see all possible options, type `uvx dsp-tools start-stack --help`.

By default, the local stack listens on `localhost` only,
so that other devices on your network cannot reach it.
On Linux, this protection needs Docker Engine 28 or later, or rootless Podman.

To run the stack on a server, use `--custom-host=<IP or domain>`.
Then the stack listens on all network interfaces, so that other computers can reach it.
The stack uses default passwords that are public.
Thus, each computer that can reach the server can read and change the data of the stack.

More help for this command can be found [here](./developers/start-stack.md).


## `stop-stack`

When your work is done, shut down DSP-API and DSP-APP with

```bash
uvx dsp-tools stop-stack
```

To see all possible options, type `uvx dsp-tools stop-stack --help`.

This deletes all Docker volumes, and removes all data that was in the database.
