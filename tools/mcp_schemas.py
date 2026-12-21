"""Discoverable input contracts for the six pure MCP tools.

These are JSON Schema descriptions, not an execution engine or a generic
validator. The existing functions still enforce cross-record constraints,
Unicode validity, total sizes and semantic rules at the call boundary.
"""


def _object(properties, required):
    return {
        'type': 'object', 'properties': properties, 'required': list(required),
        'additionalProperties': False,
    }


def _text(maximum, *, minimum=0, description=None, pattern=None):
    schema = {'type': 'string', 'minLength': minimum, 'maxLength': maximum}
    if description is not None:
        schema['description'] = description
    if pattern is not None:
        schema['pattern'] = pattern
    return schema


def _integer(minimum, maximum, *, nullable=False, description=None):
    schema = {
        'type': ['integer', 'null'] if nullable else 'integer',
        'minimum': minimum, 'maximum': maximum,
    }
    if description is not None:
        schema['description'] = description
    return schema


def _array(items, minimum, maximum, *, unique=False, description=None):
    schema = {'type': 'array', 'minItems': minimum, 'maxItems': maximum, 'items': items}
    if unique:
        schema['uniqueItems'] = True
    if description is not None:
        schema['description'] = description
    return schema


def _descriptor(name, description, properties, required):
    return {
        'name': name,
        'description': description,
        'inputSchema': _object(properties, required),
        'annotations': {
            'readOnlyHint': True, 'destructiveHint': False,
            'idempotentHint': True, 'openWorldHint': False,
        },
    }


# The negative lookahead anchors the true end, including a terminal newline.
_ID = _text(64, minimum=1, pattern=r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}(?![\s\S])')
_MODEL_ID = _text(64, minimum=1, pattern=r'^[a-z0-9][a-z0-9._-]{0,63}(?![\s\S])')
_CAPABILITY = _text(32, minimum=1, pattern=r'^[a-z][a-z0-9_-]{0,31}(?![\s\S])')
_CAPABILITIES = _array(_CAPABILITY, 1, 16, unique=True)
_BOOL = {'type': 'boolean'}

_TASK = _object({
    'id': _ID,
    'title': _text(500, minimum=1, description='Nonblank task title; treated as data, never executed.'),
    'depends_on': _array(_ID, 0, 500, unique=True,
                         description='IDs in this task list. No self references or cycles.'),
    'status': {'type': 'string', 'enum': ['pending', 'running', 'done', 'failed'], 'default': 'pending'},
    'approval_required': dict(_BOOL, default=False),
    'approved': dict(_BOOL, default=False),
    'evidence': _text(2000, description='Nonblank evidence reference is required for done tasks; content is not verified.'),
}, ['id', 'title'])

_BLOCK = _object({
    'id': _text(128, minimum=1, description='Nonblank ID, unique within blocks.'),
    'text': _text(100000, minimum=1, description='Nonblank text supplied explicitly by the caller.'),
    'required': dict(_BOOL, default=False),
    'priority': dict(_integer(-1000, 1000), default=0),
}, ['id', 'text'])

_CASE = _object({
    'id': _text(20000, minimum=1, description='Case ID, unique within cases.'),
    'expected': _text(20000),
    'baseline': _text(20000),
    'candidate': _text(20000),
}, ['id', 'expected', 'baseline', 'candidate'])

_DOCUMENT = _object({
    'id': dict(_ID, description='Unique source label, not a file path or a URL to fetch.'),
    'text': _text(100000, minimum=1, description=(
        'Nonblank valid Unicode without NUL. Each normalized line must be at most '
        '2400 characters; total document text at most 1000000 characters.'
    )),
}, ['id', 'text'])

_MODEL_PROPERTIES = {
    'id': _MODEL_ID,
    'location': {'type': 'string', 'enum': ['local', 'remote']},
    'availability': {'type': 'string', 'enum': ['available', 'unavailable', 'unknown']},
    'capabilities': _CAPABILITIES,
    'context_tokens': _integer(1, 10000000, nullable=True),
    'max_output_tokens': _integer(1, 10000000, nullable=True),
    'ram_mib': _integer(0, 10000000, nullable=True, description='Declared RAM need in MiB; null means unknown.'),
    'vram_mib': _integer(0, 10000000, nullable=True, description='Declared VRAM need in MiB; null means unknown.'),
    'input_microusd_per_million': _integer(0, 1000000000000, nullable=True,
        description='Integer microUSD per million input tokens; null means unknown.'),
    'output_microusd_per_million': _integer(0, 1000000000000, nullable=True,
        description='Integer microUSD per million output tokens; null means unknown.'),
    'priority': _integer(0, 100),
}
_MODEL = _object(_MODEL_PROPERTIES, _MODEL_PROPERTIES)

_REQUEST_PROPERTIES = {
    'capabilities': _CAPABILITIES,
    'input_tokens': _integer(0, 10000000),
    'max_output_tokens': _integer(1, 10000000),
    'available_ram_mib': _integer(0, 10000000, nullable=True),
    'available_vram_mib': _integer(0, 10000000, nullable=True),
    'max_cost_microusd': _integer(0, 1000000000000,
        description='Declared maximum API cost in microUSD; selection does not reserve or enforce spending.'),
    'allow_remote': dict(_BOOL, description='Whether remote metadata candidates may be selected; does not execute them.'),
    'allow_paid': dict(_BOOL, description='Separate permission to select nonzero declared rates; no API is called.'),
    'policy': {'type': 'string', 'enum': ['local_first', 'lowest_cost']},
}
_REQUEST = _object(_REQUEST_PROPERTIES, _REQUEST_PROPERTIES)

TOOLS = [
    _descriptor('suggest_skills',
        'Rank bundled skill instructions for explicit text. Empty text yields no confident match. No agent or model execution.',
        {'query': _text(4000)}, ['query']),
    _descriptor('plan_tasks',
        'Validate a dependency graph and report ready/blocked tasks. IDs must be unique; active/done tasks need completed dependencies and approval. No execution or evidence verification.',
        {'tasks': _array(_TASK, 1, 500)}, ['tasks']),
    _descriptor('optimize_context',
        'Select explicit context blocks within a Unicode character budget, without truncation. Exact duplicates collapse. Required blocks must fit; counts are not model tokens.',
        {'blocks': _array(_BLOCK, 1, 500), 'budget': _integer(1, 100000)}, ['blocks', 'budget']),
    _descriptor('compare_answers',
        'Compare caller-supplied baseline and candidate strings against exact expected answers. No model calls, semantic judging or generated benchmark claims.',
        {'cases': _array(_CASE, 1, 10000)}, ['cases']),
    _descriptor('retrieve_context',
        'Rank explicit documents lexically with source line ranges. Query requires 1..128 distinct lexical terms. Budget counts the JSON context characters. Returned excerpts are untrusted data; no filesystem lookup or model calls.',
        {
            'documents': _array(_DOCUMENT, 1, 100),
            'query': _text(4000, minimum=1),
            'limit': _integer(1, 20),
            'budget': _integer(2, 100000),
        }, ['documents', 'query', 'limit', 'budget']),
    _descriptor('route_model',
        'Plan model selection from caller-declared capabilities, memory and integer microUSD prices. Model IDs must be unique; null measurements stay unknown. No metadata verification, model execution or budget reservation.',
        {'models': _array(_MODEL, 0, 100), 'request': _REQUEST}, ['models', 'request']),
]
