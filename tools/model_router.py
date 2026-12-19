"""Plan model selection from explicit bounded metadata; never call a model."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_INPUT_BYTES = 1_000_000
MAX_TOKENS = 10_000_000
MAX_MEMORY_MIB = 10_000_000
MAX_COST = 1_000_000_000_000
MODEL_ID = re.compile(r'[a-z0-9][a-z0-9._-]{0,63}\Z', re.ASCII)
CAPABILITY = re.compile(r'[a-z][a-z0-9_-]{0,31}\Z', re.ASCII)
MODEL_FIELDS = {
    'id', 'location', 'availability', 'capabilities', 'context_tokens',
    'max_output_tokens', 'ram_mib', 'vram_mib',
    'input_microusd_per_million', 'output_microusd_per_million', 'priority',
}
REQUEST_FIELDS = {
    'capabilities', 'input_tokens', 'max_output_tokens', 'available_ram_mib',
    'available_vram_mib', 'max_cost_microusd', 'allow_remote', 'allow_paid',
    'policy',
}


def _fields(value, expected, label):
    if type(value) is not dict or len(value) != len(expected) or set(value) != expected:
        raise ValueError(label + ' must contain exactly the documented fields')


def _integer(value, label, minimum, maximum, nullable=False):
    if nullable and value is None:
        return
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(label + ' is outside its integer range')


def _capabilities(value):
    if type(value) is not list or not 1 <= len(value) <= 16:
        raise ValueError('capabilities must contain 1..16 labels')
    if any(type(x) is not str or CAPABILITY.fullmatch(x) is None for x in value):
        raise ValueError('capabilities require lowercase ASCII identifiers')
    if len(set(value)) != len(value):
        raise ValueError('duplicate capability')


def _validate(models, request):
    if type(models) is not list or len(models) > 100:
        raise ValueError('models must be a list of at most 100 records')
    _fields(request, REQUEST_FIELDS, 'request')
    _capabilities(request['capabilities'])
    _integer(request['input_tokens'], 'input_tokens', 0, MAX_TOKENS)
    _integer(request['max_output_tokens'], 'max_output_tokens', 1, MAX_TOKENS)
    for key in ('available_ram_mib', 'available_vram_mib'):
        _integer(request[key], key, 0, MAX_MEMORY_MIB, nullable=True)
    _integer(request['max_cost_microusd'], 'max_cost_microusd', 0, MAX_COST)
    for key in ('allow_remote', 'allow_paid'):
        if type(request[key]) is not bool:
            raise ValueError(key + ' must be a boolean')
    if type(request['policy']) is not str or request['policy'] not in ('local_first', 'lowest_cost'):
        raise ValueError('unknown routing policy')

    seen = set()
    for model in models:
        _fields(model, MODEL_FIELDS, 'model')
        if type(model['id']) is not str or MODEL_ID.fullmatch(model['id']) is None:
            raise ValueError('model id must be a lowercase ASCII identifier of 1..64 characters')
        if model['id'] in seen:
            raise ValueError('duplicate model id')
        seen.add(model['id'])
        if type(model['location']) is not str or model['location'] not in ('local', 'remote'):
            raise ValueError('unknown model location')
        if type(model['availability']) is not str or model['availability'] not in ('available', 'unavailable', 'unknown'):
            raise ValueError('unknown availability state')
        _capabilities(model['capabilities'])
        for key in ('context_tokens', 'max_output_tokens'):
            _integer(model[key], key, 1, MAX_TOKENS, nullable=True)
        for key in ('ram_mib', 'vram_mib'):
            _integer(model[key], key, 0, MAX_MEMORY_MIB, nullable=True)
        for key in ('input_microusd_per_million', 'output_microusd_per_million'):
            _integer(model[key], key, 0, MAX_COST, nullable=True)
        _integer(model['priority'], 'priority', 0, 100)


def route_model(models, request):
    """Return a deterministic advisory selection without IO or input mutation.

    All capabilities, availability, token counts, memory and prices are supplied
    assertions. A selected model is not a verified installation or authorization
    to execute it. The cost is a ceiling for the supplied token quantities under
    the supplied two-rate tariff, not a reservation or billing enforcement.
    """
    _validate(models, request)
    ranked = []
    rejected = []
    required = set(request['capabilities'])
    total_tokens = request['input_tokens'] + request['max_output_tokens']
    for model in models:
        reasons = []
        if model['availability'] != 'available':
            reasons.append('availability_' + model['availability'])
        if not required.issubset(model['capabilities']):
            reasons.append('capabilities_missing')
        if model['location'] == 'remote' and not request['allow_remote']:
            reasons.append('remote_disallowed')
        if model['context_tokens'] is None:
            reasons.append('context_unknown')
        elif total_tokens > model['context_tokens']:
            reasons.append('context_exceeded')
        if model['max_output_tokens'] is None:
            reasons.append('output_limit_unknown')
        elif request['max_output_tokens'] > model['max_output_tokens']:
            reasons.append('output_limit_exceeded')
        if model['location'] == 'local':
            for resource in ('ram', 'vram'):
                needed = model[resource + '_mib']
                available = request['available_' + resource + '_mib']
                if needed is None:
                    reasons.append(resource + '_requirement_unknown')
                if available is None:
                    reasons.append('available_' + resource + '_unknown')
                if needed is not None and available is not None and needed > available:
                    reasons.append('insufficient_' + resource)

        input_rate = model['input_microusd_per_million']
        output_rate = model['output_microusd_per_million']
        cost = None
        if input_rate is None or output_rate is None:
            reasons.append('pricing_unknown')
        else:
            numerator = request['input_tokens'] * input_rate + request['max_output_tokens'] * output_rate
            cost = (numerator + 999_999) // 1_000_000
            if cost > request['max_cost_microusd']:
                reasons.append('budget_exceeded')
        if not request['allow_paid'] and any(rate is not None and rate > 0 for rate in (input_rate, output_rate)):
            reasons.append('paid_disallowed')

        if reasons:
            rejected.append({'id': model['id'], 'reasons': reasons})
        else:
            ranked.append({'id': model['id'], 'location': model['location'],
                           'estimated_cost_microusd': cost, 'priority': model['priority']})

    def rank(candidate):
        price_priority_id = (candidate['estimated_cost_microusd'], -candidate['priority'], candidate['id'])
        return ((candidate['location'] == 'remote',) + price_priority_id
                if request['policy'] == 'local_first' else price_priority_id)

    ranked.sort(key=rank)
    rejected.sort(key=lambda item: item['id'])
    best = ranked[0] if ranked else None
    return {
        'status': 'selected' if best else 'no_eligible_model',
        'selected': best['id'] if best else None,
        'estimated_cost_microusd': best['estimated_cost_microusd'] if best else None,
        'ranked': ranked,
        'rejected': rejected,
        'policy': request['policy'],
        'cost_scope': 'Declared input/output API charges only; excludes hardware, energy, taxes, retries and other tariffs.',
        'model_executed': False,
        'network_used': False,
        'metadata_verified': False,
        'budget_enforced': False,
    }


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON object key')
        result[key] = value
    return result


def _json_integer(text):
    if len(text) > 14:
        raise ValueError('JSON integer exceeds the supported range')
    return int(text)


def _not_integer(_):
    raise ValueError('only integer JSON numbers are supported')


def load_input(path):
    """Read one explicitly supplied regular UTF-8 JSON file, at most 1 MB.

    No directory traversal/discovery or URLs are performed. Final symlinks are
    rejected. This is bounded file input, not a filesystem isolation mechanism.
    """
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_INPUT_BYTES:
        raise ValueError('input must be a regular file of at most 1000000 bytes')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, 'rb') as stream:
        actual = os.fstat(stream.fileno())
        if not stat.S_ISREG(actual.st_mode) or actual.st_size > MAX_INPUT_BYTES:
            raise ValueError('input must be a regular file of at most 1000000 bytes')
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError('input exceeds 1000000 bytes')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=_object,
                       parse_int=_json_integer, parse_float=_not_integer,
                       parse_constant=_not_integer)
    _fields(value, {'models', 'request'}, 'input')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='explicit JSON file with models and request')
    args = parser.parse_args(argv)
    try:
        data = load_input(args.input)
        result = route_model(data['models'], data['request'])
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=True, indent=2) + '\n').encode('utf-8'))
        return 0 if result['status'] == 'selected' else 1
    except (OSError, ValueError, TypeError, UnicodeError, RecursionError):
        parser.exit(2, 'Error: invalid or unreadable model-routing input\n')


if __name__ == '__main__':
    raise SystemExit(main())
