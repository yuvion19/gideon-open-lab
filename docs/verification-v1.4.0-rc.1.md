# 1.4.0-rc.1 verification scope

Baseline: the verified merged 1.3.0-rc.1 tree (`72929013b9e1ccdb12481f354be10872d042becf`). New local evidence: Python 3.13, Linux, 223 unit and integration tests passed (211 retained plus 12 local-inference tests). Repository validation, generated HTML consistency and local HTML link audit passed. The wheel built without downloading build dependencies using setuptools 82.0.1. A clean virtual environment installed it with no dependencies or index access and exercised the installed API, CLI dry run, pure workflows and MCP subprocess.

The new tests use an actual HTTP connection to a deterministic synthetic provider bound to loopback. They check exact request order and payload, no preflight network request, required operator confirmation, model/digest/context/capability mismatch, missing models, remote/paid policy, redirect rejection, input/response limits, incomplete output and absence of retry. They do not execute a real neural model. SDK smoke tests do not send inference requests. No hardware fit, server configuration, independent provider identity, billing, production client conformance or actual model quality claim is supported by this evidence.

The adapter remains separate from the six pure workflow operations and six read-only MCP tools. Real Ollama inference and actual client loading remain unverified. Hosted stable library and public release distribution are separate from this source preview. See [the adapter contract](local-inference.md).

GitHub checks for the exact candidate must be verified before merging. See [Actions](https://github.com/yuvion19/gideon-open-lab/actions).
