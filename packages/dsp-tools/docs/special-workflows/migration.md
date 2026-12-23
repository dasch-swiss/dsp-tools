# Project Migration

!!! Attention

    Only DaSCH system administrators are allowed to migrate projects.

A migration moves a full project — ontology, data, project member accounts — from one DSP server to another.
The assets (multimedia files) are included by default, but can be excluded.

Please note that the entire workflow may take several hours for large projects.

## Limitations

Only projects smaller than 200 GB are supported.
If your project is larger, then the export will fail and you will get notified.
If that is the case, please contact the DaSCH Infrastructure and/or Engineering teams to find another solution.

One server can only do 1 export or import at a time.
If there are conflicts, dsp-tools will stop and print a message.

### User Accounts

The migration checks user accounts for consistency between the source and target server. 
The following conditions can cause the migration to stop:

- Conflicting user accounts: If the same user (identified by email or username) already exists on both the source and
  target server, their internal identifiers (IRI in the database) must match. 
  If they do not — for example, because the account was created independently on each server — 
  the migration will be aborted. Contact the DaSCH Engineering Team to resolve this.
- System admin privileges: If a user is a system admin on the source server, their account will be migrated, but their
  system admin privileges will not be carried over to the
  target server, for security reasons.
- root user in data: If the root user created, modified, or deleted any data, the migration will be rejected. 
  This commonly happens when running `xmlupload` locally with the default settings, 
  which uses root as the default account.
    - Using root to create a project, ontologies, or users (via the `create` command or in the DSP-APP) is fine — 
      this restriction applies to data only.
    - If migrating from a local server: Re-run the `xmlupload` using a named user account instead of root.
    - If migrating between remote servers: Contact the DaSCH Engineering Team.


## Step 1: Create a Config File

Run the following command to generate a config file for your project:

```bash
uvx dsp-tools migration config --project-shortcode 0806
```

This creates a file called `migration-0806.yaml` in your current directory.

### Fill In the Config File

Open the generated file and fill in the server details:

```yaml
shortcode: "0806"
source-server:
  - server: https://api.source.dasch.swiss
  - user: system-admin@example.com
  - password: secret
target-server:
  - server: https://api.target.dasch.swiss
  - user: system-admin@example.com
  - password: secret
keep-local-export: false
skip-assets: false
export-savepath: ~/.dsp-tools/migration/
```

In case you are using localhost as the source-server you can copy this section into the file:

```yaml
source-server:
  - server: http://localhost:3333
  - user: root@example.com
  - password: test
```

| Field               | Description                                                                                                                                                                |
|---------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `shortcode`         | Shortcode of the project (e.g. `0806`)                                                                                                                                     |
| `source-server`     | Credentials for the server to migrate **from**                                                                                                                             |
| `target-server`     | Credentials for the server to migrate **to**                                                                                                                               |
| `keep-local-export` | If `true`, the local export files are not deleted after migration. These files can be very large.                                                                          |
| `skip-assets`       | If `true`, only the data will be exported, without any multimedia files.<br>The resources connected to the assets will still be unchanged, but no files will be displayed. |
| `export-savepath`   | Directory where the export files are saved locally. We recommend keeping the default.                                                                                      |

## Local Export Files

During the migration, two files are created locally in the `export-savepath` directory.

`migration complete`, if it succeeds, and `migration clean-up` delete both files,
unless you specified to keep them.

- `export-0806.zip` — the project export downloaded from the source server
- `migration-references-0806.json` — internal reference data used across migration steps

!!! Warning

    Do not rename, move, or modify these files.
    The migration commands rely on fixed filenames and will fail if the files have been changed.

!!! Warning "Personal Data"

    The export zip contains the email addresses and password hashes of the project's users.
    Store it only where nobody else has access, do not pass it on, and delete it as soon as you no longer need it.

## Step 2: Run the Migration

### All-In-One

To run the entire migration in one step:

```bash
uvx dsp-tools migration complete migration-0806.yaml
```

This exports the project from the source server, downloads it locally,
imports it into the target server, and cleans up afterwards.

### Step by Step

Use the individual subcommands if you need more control, for example to import a project into
multiple target servers, or to keep the local export for archiving.

**Export from the source server and download locally:**

```bash
uvx dsp-tools migration export migration-0806.yaml
```

**Import into the target server:**

```bash
uvx dsp-tools migration import migration-0806.yaml
```

You can run the import command multiple times with different `target-server` credentials
to import the same export into multiple servers.

**Clean up leftovers on both servers and locally:**

```bash
uvx dsp-tools migration clean-up migration-0806.yaml
```

Run this once you are done with all imports.
It removes the temporary export from the source server, the temporary import from the target server,
and the local export files (unless `keep-local-export` is set to `true`).

## If Something Goes Wrong

If the export or import fails, contact the DaSCH Engineering Team for help to diagnose the problem.
