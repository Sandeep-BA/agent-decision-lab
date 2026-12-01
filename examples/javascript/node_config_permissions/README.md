# Node.js 24.23 Passes Configured Permissions to Child Node Processes

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Node.js 24.23 Passes Configured Permissions to Child Node Processes* (https://aicassindra.com/blogs/security/node_24_23_config_file_permissions_children.html).

`run.cjs` starts `parent.cjs` under the permission model in four forms (config file only, `--permission` plus a config file, command-line flags, and the experimental config flag). The parent spawns a child Node.js process that reports its own permissions. `permissions.check.cjs` asserts the behaviour for the Node.js version it runs on.

## Prerequisites

Node.js 24.22.0 or 24.23.0 or later (recorded with the official Windows x64 builds, checked against SHASUMS256.txt). No packages.

## Commands

From this directory:

```text
node run.cjs [path-to-node]
node permissions.check.cjs [path-to-node]
```

## Expected output

`recorded-node-24.22.0-win-x64.json` and `recorded-node-24.23.0-win-x64.json`. On 24.22.0, `--config-file` is a bad option and a child started under the experimental config flag has the model on but no read or spawn grants; on 24.23.0 the child inherits read and spawn, and write stays denied.

## Limitations

Windows builds only were run. The permission model is not a sandbox; children that are not Node.js processes ignore it. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
