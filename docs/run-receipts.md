# Redacted run receipts

The local adapter can write an explicit, new JSONL receipt for one preview,
inspection, or execution. A receipt records transitions and redacted metadata;
it does not contain the plaintext prompt, model response, provider error message,
model name, arbitrary server metadata, or resource diagnostic text.

## Use

```bash
python tools/local_inference.py examples/local-inference.json --report /private/runs/preview.jsonl
python tools/run_receipt.py /private/runs/preview.jsonl
```

Use the path of your existing validated job in place of `examples/local-inference.json`.
The output directory must already exist and be under your control. Choose a new
receipt path for every attempt. File extensions are unrestricted; `.jsonl` is the
convention. The verifier only reads the explicitly named local file.

`--report` reserves the file and syncs its prepared and started records before
the adapter begins the selected operation, including any loopback HTTP request.
An existing file, symlink, directory, permission failure, or failed initial sync
stops that operation. Nothing automatically resumes or retries from a receipt.
The normal command result still uses stdout; execution output can contain the
response there even though the receipt does not.

The Python API is independent of the inference adapter:

```python
from tools.run_receipt import RunReceipt, summarize_run_receipt

# Validate/freeze job and options first. Construction reserves a new path.
with RunReceipt("/private/runs/new.jsonl", mode="preview", job=validated_job) as receipt:
    receipt.start()  # Must finish successfully before the operation starts.
    result = perform_preview(validated_job)
    receipt.finish(result)

summary = summarize_run_receipt("/private/runs/new.jsonl")
```

The example assumes `validated_job` and `perform_preview` already exist in the
calling application. Use `mode="inspect"` or `mode="execute"` for those operations.
Provider failures can be recorded explicitly with `receipt.fail(error_dict)`.
Only an allowed stage, boolean generation uncertainty, and `retry_performed=False`
are retained. Raw error text and additional input fields are discarded.

Invalid arguments, result flags, state transitions, or receipt schemas raise
`ValueError`. Path, permission, write, and sync failures raise `OSError` subclasses.
A failed write poisons the writer: subsequent transitions are refused. The
context manager closes its handle and never manufactures a success/failure
record or initiates a retry after an exception.

## Record and summary contract

There are at most three newline-terminated JSON records:

| Sequence | Event | Meaning |
| --- | --- | --- |
| 0 | `prepared` | A new output file was exclusively created and the job fingerprint recorded. |
| 1 | `started` | The caller may now begin the selected operation. Execute mode conservatively records that generation may start. |
| 2 | `finished` or `failed` | An allowed result or sanitized failure was recorded. |

Each transition uses schema version `1`, the same random UUID4 run identifier,
mode, SHA-256 job fingerprint, SHA-256 prompt fingerprint and prompt UTF-8 byte
count. It includes a UTC timestamp with milliseconds. Sequence numbers define
order; wall-clock timestamps are not required to be monotonic. The job fingerprint
uses UTF-8 JSON with sorted keys, compact separators and unescaped Unicode.

The terminal success record contains a fixed allowlist: status, network flag,
server-reported completion flag, generation uncertainty, response byte count and
fingerprint when applicable, optional provider token counts, and the optional
resource guard status (`sufficient`, `insufficient`, or `unknown`). Counts and
completion are provider reports, not independently measured evidence. Metadata
inspection and preview have no response fingerprint. A blocked execute operation
may have contacted the server for metadata while generation remains blocked.
An explicitly supplied generation flag must match the result status; a blocked
result cannot erase acknowledged generation uncertainty. A present resource
guard with an insufficient or unknown result requires a blocked operation.

Allowed failure stages are `preflight`, `inspection`, `resources`, `generation`,
`postflight`, `receipt`, and `unknown`. Generation and postflight failures always
retain `generation_may_have_started=True`. A timeout or rejected response after
the generation request must never be treated as proof the model did not run.
Unknown execute failures default to uncertainty; preview and inspection never
claim generation.

`summarize_run_receipt(path)` returns `state`, `mode`, `run_id`, job/prompt
fingerprints, prompt byte count, `transition_count`, `truncated_tail`,
`generation_may_have_started`, and the allowlisted terminal `result` or `None`.
It also returns `integrity_scope="structural_only"`, `publisher_verified=False`,
`model_execution_verified=False`, and `resources_reserved=False`.

| Summary state | Interpretation | Verifier exit code |
| --- | --- | --- |
| `completed` | A complete terminal record exists. Its result status distinguishes `ready`, `inspected`, or `completed`. | 0 |
| `blocked` | The operation reported a block before generation. | 0 |
| `failed` | A sanitized terminal failure exists; inspect generation uncertainty. | 0 |
| `incomplete` | No valid terminal record is committed at the end of the readable file. | 1 |
| Invalid/unreadable input | A strict validation or file-access error; no summary or retry. | 2 |

Exit code 0 means the receipt is structurally complete, including recorded
failures. It is not the exit status of the original model operation.

## Interrupted and malformed files

The newline is the record boundary. A final unterminated line is a truncated
tail even when its bytes happen to form valid JSON. The verifier summarizes the
valid prefix as `incomplete`, never as completed. An extra partial tail after a
terminal record also makes the whole receipt incomplete. A malformed
newline-terminated record is rejected at any position, including the last;
the verifier never silently skips an invalid record to find a later success.

An incomplete execute receipt with a started record or a truncated tail is
conservatively uncertain. An empty file has unknown mode and
`generation_may_have_started=None`. A prepared-only receipt has no recorded
start. These are statements about the readable record, not guarantees about
software or processes outside this writer.

The reader permits only an explicit regular file and rejects a final symlink,
FIFO, directory, oversized file, or inode replacement detected while opening.
Limits are 1,000,000 bytes per file, 16,384 bytes per record, and three complete
records. The parser rejects duplicate keys, unknown or missing fields, floating
point numbers, NaN/infinity, inconsistent identities, unsupported types and
versions, and illegal transition order. Input is never evaluated as code.

## Privacy and durability limits

The writer exclusively creates the file, requests owner-only POSIX permissions,
appends records, and flushes and calls `os.fsync` after every transition. It never
opens an existing receipt for append. A non-following `lstat` first rejects any
existing final directory entry, including a dangling symbolic link. Exclusive
creation remains enabled. Before writing any receipt bytes, the opened handle
and final path must identify the same regular file without a reparse point.
Detected replacement closes the handle without deleting either path.
On Windows, access also depends on the
directory's inherited ACL. Use a private, trusted directory on every platform.

Flush and fsync errors propagate. In particular, a terminal write or sync failure
after generation does not undo the model request. The caller must report an
uncertain receipt outcome and must not automatically retry. If terminal bytes
were written before fsync failed, a later reader can see a structurally complete
record; those bytes cannot prove that fsync succeeded. Structural verification
does not attest to successful storage synchronization.

The writer does not fsync the parent directory, reserve memory, authenticate
the publisher, lock the directory, or protect against an external process
editing, replacing, deleting, or appending to the file. An open handle remains
bound to its original inode when a path is replaced. Filesystem, device, power
loss and network-storage behavior can weaken persistence guarantees. This is
not a signed, tamper-proof, transactional, or independently verified audit log.

The path checks do not make creation race-proof in a directory controlled by
another process. On Windows, a dangling link inserted between the checks can
still cause the CRT open call to create an empty target before the post-open
check rejects it. Pre-existing dangling links are rejected before opening.
Neither a receipt record nor a model request is allowed after a detected change.

Fingerprints and lengths are metadata, not encryption. A person who knows or
guesses the content can compare its fingerprint. Treat receipts as potentially
sensitive even though plaintext prompt and response content are omitted.

Implementation references: Python's [file opening modes](https://docs.python.org/3/library/functions.html#open)
[lstat behavior](https://docs.python.org/3.13/library/os.html#os.lstat),
[fsync documentation](https://docs.python.org/3/library/os.html#os.fsync), and
Microsoft's [symbolic-link file behavior](https://learn.microsoft.com/en-us/windows/win32/fileio/symbolic-link-effects-on-file-systems-functions).
