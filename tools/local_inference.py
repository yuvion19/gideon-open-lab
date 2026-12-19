"""Explicit, digest-pinned Ollama loopback inference; never auto-run or download models."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import re
import stat
import os
import sys

if __package__:
    from .model_router import route_model, _object, _json_integer, _not_integer
else:
    from model_router import route_model, _object, _json_integer, _not_integer

MAX_INPUT_BYTES = 1_000_000
MAX_PROMPT_BYTES = 64_000
MAX_RESPONSE_BYTES = 2_000_000
MAX_CONTEXT = 32768
MAX_OUTPUT = 2048
# Explicit simple local name and tag. Reject registries, URLs, namespaces and cloud tags.
NAME = re.compile(r'[a-z0-9][a-z0-9._-]{0,62}:[a-z0-9][a-z0-9._-]{0,62}\Z', re.ASCII)
DIGEST = re.compile(r'[0-9a-f]{64}\Z', re.ASCII)


class LocalInferenceError(ValueError):
    """Sanitized provider/transport failure; never includes prompt or response bodies."""


def _int(value, minimum, maximum, label):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(label + ' outside supported range')
    return value


def _keys(value, keys, label):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError(label + ' has unexpected or missing fields')


def _local_name(name):
    return (type(name) is str and NAME.fullmatch(name) is not None
            and 'cloud' not in name and 'remote' not in name)


def _digest(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def plan_local(job):
    """Pure preflight. Caller-declared memory/token metadata is not telemetry."""
    _keys(job, ('models','request','bindings','prompt','context_tokens'), 'job')
    decision = route_model(job['models'], job['request'])
    req = job['request']
    if req['allow_remote'] or req['allow_paid'] or req['max_cost_microusd'] != 0:
        raise ValueError('local adapter requires remote=false, paid=false, budget=0')
    if req['capabilities'] != ['text']:
        raise ValueError('local adapter supports text-only completion')
    ctx = _int(job['context_tokens'], 256, MAX_CONTEXT, 'context_tokens')
    output = _int(req['max_output_tokens'], 1, MAX_OUTPUT, 'output tokens')
    if req['input_tokens'] + output > ctx:
        raise ValueError('declared input and output exceed requested context')
    prompt = job['prompt']
    if type(prompt) is not str or not prompt.strip() or len(prompt) > MAX_PROMPT_BYTES:
        raise ValueError('prompt must be nonempty bounded text')
    raw = prompt.encode('utf-8', errors='strict')
    if len(raw) > MAX_PROMPT_BYTES:
        raise ValueError('prompt exceeds UTF-8 byte limit')
    if len(raw) + 16 > req['input_tokens']:
        raise ValueError('reserve at least UTF-8 prompt bytes plus 16 input tokens')
    bindings = job['bindings']
    if type(bindings) is not list or len(bindings) > 100:
        raise ValueError('bindings must be a bounded list')
    model_ids = {m['id'] for m in job['models']}
    mapped = {}
    for b in bindings:
        _keys(b, ('id','name','digest'), 'binding')
        if type(b['id']) is not str or b['id'] not in model_ids or b['id'] in mapped:
            raise ValueError('binding must identify one unique declared model')
        if not _local_name(b['name']) or not _digest(b['digest']):
            raise ValueError('binding requires simple local name:tag and SHA-256 digest')
        mapped[b['id']] = b
    base = {'routing': decision, 'context_tokens':ctx, 'max_output_tokens':output,
            'prompt_bytes':len(raw), 'prompt_sha256':hashlib.sha256(raw).hexdigest(),
            'model_executed':False, 'network_used':False, 'memory_verified':False,
            'server_local_only_verified':False}
    if decision['status'] != 'selected':
        return dict(base, status='blocked', reason='no_eligible_model')
    selected = decision['selected']
    model = next(m for m in job['models'] if m['id'] == selected)
    if selected not in mapped:
        return dict(base, status='blocked', reason='missing_selected_binding')
    if ctx > model['context_tokens']:
        return dict(base, status='blocked', reason='requested_context_exceeds_declared_model')
    return dict(base, status='ready', model_id=selected, name=mapped[selected]['name'],
                digest=mapped[selected]['digest'])


def _json_request(port, path, body, timeout):
    # The caller cannot control host, scheme, headers, method or path. HTTPConnection
    # does not use proxies or follow redirects. No API keys, retries or downloads.
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        raw = None if body is None else json.dumps(body, ensure_ascii=False, allow_nan=False).encode('utf-8')
        conn.request('GET' if body is None else 'POST', path, body=raw,
                     headers={'Accept':'application/json','Content-Type':'application/json','Connection':'close'})
        with conn.getresponse() as response:
            if response.status != 200:
                raise LocalInferenceError('local server returned HTTP '+str(response.status))
            if response.getheader('Content-Encoding', 'identity').lower() != 'identity':
                raise LocalInferenceError('unsupported response encoding')
            if response.getheader('Content-Type','').split(';',1)[0].strip().lower() != 'application/json':
                raise LocalInferenceError('expected application/json')
            data = response.read(MAX_RESPONSE_BYTES + 1)
            if len(data) > MAX_RESPONSE_BYTES:
                raise LocalInferenceError('local response exceeds limit')
        result = json.loads(data.decode('utf-8'), object_pairs_hook=_object, parse_constant=_not_integer)
        if type(result) is not dict or 'error' in result:
            raise LocalInferenceError('invalid local response')
        return result
    except LocalInferenceError:
        raise
    except (OSError, http.client.HTTPException, UnicodeError, ValueError, RecursionError, OverflowError):
        raise LocalInferenceError('local HTTP or JSON failure; request not retried') from None
    finally:
        conn.close()


def _remote_markers(obj):
    return any(obj.get(k) not in (None, '', False) for k in ('remote_model','remote_host','cloud','remote'))


def generate_local(job, *, confirm_local_only=False, port=11434, timeout=60):
    """Explicit execution on a trusted local-only Ollama instance.

    This is not a network sandbox for Ollama. The operator must independently
    disable its cloud features and trust the server. Digest/metadata checks
    are server assertions, not a local weights attestation. Socket timeout is
    an inactivity limit, not a total server computation deadline.
    """
    plan = plan_local(job)
    if confirm_local_only is not True:
        raise ValueError('explicit confirmation of trusted cloud-disabled local server required')
    _int(port, 1, 65535, 'port'); _int(timeout, 1, 120, 'timeout')
    if plan['status'] != 'ready':
        return plan
    name = plan['name']
    listing = _json_request(port, '/api/tags', None, timeout)
    models = listing.get('models')
    if type(models) is not list or len(models) > 1000:
        raise LocalInferenceError('invalid installed model list')
    found = [m for m in models if type(m) is dict and m.get('name') == name]
    if len(found) != 1:
        raise LocalInferenceError('selected model not uniquely installed')
    entry = found[0]
    if (entry.get('model',name) != name or entry.get('digest') != plan['digest']
            or type(entry.get('size')) is not int or entry['size'] <= 0 or _remote_markers(entry)):
        raise LocalInferenceError('installed model digest or local metadata mismatch')
    detail = _json_request(port, '/api/show', {'model':name, 'verbose':False}, timeout)
    info = detail.get('model_info'); details = detail.get('details'); caps = detail.get('capabilities')
    if (type(info) is not dict or type(details) is not dict or details.get('format') != 'gguf'
            or type(caps) is not list or 'completion' not in caps
            or _remote_markers(detail) or _remote_markers(details)):
        raise LocalInferenceError('local GGUF completion metadata required')
    architecture = info.get('general.architecture')
    context = info.get(architecture+'.context_length') if type(architecture) is str else None
    if type(context) is not int or context < plan['context_tokens']:
        raise LocalInferenceError('reported model context insufficient or unknown')
    result = _json_request(port, '/api/generate', {'model':name, 'prompt':job['prompt'],
        'stream':False,'raw':True,'options':{'num_ctx':plan['context_tokens'],
        'num_predict':plan['max_output_tokens']}}, timeout)
    if result.get('model') != name or result.get('done') is not True or _remote_markers(result):
        raise LocalInferenceError('incomplete or mismatched generation response')
    response = result.get('response'); count = result.get('eval_count'); inp = result.get('prompt_eval_count')
    if (type(response) is not str or not response.strip() or type(count) is not int
            or not 1 <= count <= plan['max_output_tokens'] or type(inp) is not int
            or not 0 <= inp <= job['request']['input_tokens'] or inp+count > plan['context_tokens']):
        raise LocalInferenceError('server-reported output or token count outside declared bounds')
    try:
        response.encode('utf-8',errors='strict')
    except UnicodeError:
        raise LocalInferenceError('invalid response text') from None
    return dict(plan, status='completed', response=response, prompt_eval_count=inp,
                eval_count=count, network_used=True, server_reported_completion=True,
                # A trusted server response is not independent proof of inference or billing.
                model_executed=None, server_local_only_attested=True, billing_verified=False)


def load_job(path):
    path = Path(path); before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_INPUT_BYTES:
        raise ValueError('input must be a bounded regular file')
    flags = os.O_RDONLY | getattr(os,'O_BINARY',0) | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    with os.fdopen(os.open(path,flags),'rb') as f:
        actual = os.fstat(f.fileno())
        if not stat.S_ISREG(actual.st_mode) or actual.st_size > MAX_INPUT_BYTES:
            raise ValueError('input must be a bounded regular file')
        raw = f.read(MAX_INPUT_BYTES+1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError('input exceeds limit')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_json_integer,
                      parse_float=_not_integer,parse_constant=_not_integer)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--execute',action='store_true',help='send exactly one generation request after preflight')
    parser.add_argument('--confirm-local-only',action='store_true',help='attest trusted Ollama with cloud disabled')
    parser.add_argument('--port',type=int,default=11434)
    parser.add_argument('--timeout',type=int,default=60)
    a=parser.parse_args(argv)
    try:
        job=load_job(a.input)
        if a.confirm_local_only and not a.execute:
            raise ValueError('confirmation requires --execute')
        result=generate_local(job,confirm_local_only=a.confirm_local_only,port=a.port,timeout=a.timeout) if a.execute else plan_local(job)
        sys.stdout.buffer.write((json.dumps(result,ensure_ascii=True,indent=2)+'\n').encode('utf-8'))
        return int(result['status']=='blocked')
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError):
        parser.exit(2,'Local inference failed; check input, permission and trusted server. No retry.\n')

if __name__=='__main__':raise SystemExit(main())
