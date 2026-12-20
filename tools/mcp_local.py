"""Serial read-only MCP stdio subset (2025-11-25 and 2025-06-18).

No network, arbitrary paths or model execution. Calls finish serially; cancellation
notifications cannot preempt a running call. The client owns process timeouts.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys

if __package__:
    from .context_optimizer import optimize
    from .project_plan import plan
    from .paired_benchmark import compare
    from .skill_router import recommend
    from .retrieval import retrieve
    from .model_router import route_model
    from .mcp_schemas import TOOLS
else:
    from context_optimizer import optimize
    from project_plan import plan
    from paired_benchmark import compare
    from skill_router import recommend
    from retrieval import retrieve
    from model_router import route_model
    from mcp_schemas import TOOLS

ROOT = Path(__file__).resolve().parents[1]
MAX_LINE = 1_000_000  # Includes the newline delimiter.
MAX_INTEGER_DIGITS = 128
MAX_JSON_DEPTH = 128
VERSIONS = ('2025-11-25', '2025-06-18')


def _error(message, code, text):
    result = {'jsonrpc': '2.0', 'error': {'code': code, 'message': text}}
    if isinstance(message, dict) and type(message.get('id')) in (int, str):
        result['id'] = message['id']
    # The dated MCP schema permits an omitted id for an uncorrelated error.
    # Never echo an invalid ID, or invent an ID belonging to another request.
    return result


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _integer(text):
    if len(text.lstrip('-')) > MAX_INTEGER_DIGITS:
        raise ValueError('JSON integer is too long')
    return int(text)


def _float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError('JSON number is not finite')
    return value


def _constant(_):
    raise ValueError('nonstandard JSON constant')


def _decode(line):
    value = json.loads(line.decode('utf-8'), object_pairs_hook=_object,
                       parse_int=_integer, parse_float=_float,
                       parse_constant=_constant)
    pending = [(value, 0)]
    while pending:
        item, depth = pending.pop()
        if depth > MAX_JSON_DEPTH:
            raise ValueError('JSON nesting is too deep')
        if isinstance(item, str):
            item.encode('utf-8', errors='strict')
        elif isinstance(item, dict):
            pending.extend((key, depth + 1) for key in item)
            pending.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            pending.extend((child, depth + 1) for child in item)
    return value


def _valid_meta(params):
    if '_meta' not in params:
        return True
    meta = params['_meta']
    if not isinstance(meta, dict):
        return False
    if 'progressToken' not in meta:
        return True
    token = meta['progressToken']
    return type(token) in (str, int) or (type(token) is float and math.isfinite(token))


def _valid_initialization(params):
    client = params.get('clientInfo')
    return (isinstance(params.get('protocolVersion'), str)
            and bool(params['protocolVersion'].strip())
            and isinstance(params.get('capabilities'), dict)
            and isinstance(client, dict)
            and all(isinstance(client.get(key), str) and client[key].strip()
                    for key in ('name', 'version')))


class Server:
    def __init__(self):
        self.state = 'new'

    def handle(self, message):
        def error(code, text):
            return _error(message, code, text)

        if (not isinstance(message, dict) or message.get('jsonrpc') != '2.0'
                or not isinstance(message.get('method'), str)):
            return error(-32600, 'Invalid request')
        method = message['method']
        notification = 'id' not in message
        if not notification and type(message['id']) not in (int, str):
            return error(-32600, 'Invalid request id')
        params = message.get('params', {})
        if not isinstance(params, dict) or not _valid_meta(params):
            return None if notification else error(-32602, 'Invalid params')
        if notification:
            if method == 'notifications/initialized' and self.state == 'initialized':
                self.state = 'ready'
            return None

        def success(result):
            return {'jsonrpc': '2.0', 'id': message['id'], 'result': result}

        def tool_error(tool):
            fields = ', '.join(tool['inputSchema']['required'])
            return success({'content': [{'type': 'text', 'text':
                'Invalid tool input. Arguments must contain exactly: ' + fields
                + '. Check the tool inputSchema for nested fields, types and bounds.'}],
                'isError': True})

        if method == 'ping':
            return success({})
        if method == 'initialize':
            if self.state != 'new' or not _valid_initialization(params):
                return error(-32602, 'Invalid initialization')
            try:
                version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
                if not version:
                    raise ValueError('empty bundled version')
            except (OSError, ValueError, UnicodeError):
                return error(-32603, 'Internal server error')
            self.state = 'initialized'
            requested = params['protocolVersion']
            return success({
                'protocolVersion': requested if requested in VERSIONS else VERSIONS[0],
                'capabilities': {'tools': {'listChanged': False}},
                'serverInfo': {'name': 'gideon-open-lab', 'version': version},
            })
        if self.state != 'ready':
            return error(-32002, 'Server not initialized')
        if method == 'tools/list':
            # There is one page and this server never issues continuation cursors.
            if 'cursor' in params:
                return error(-32602, 'Invalid cursor')
            return success({'tools': deepcopy(TOOLS)})
        if method != 'tools/call':
            return error(-32601, 'Method not found')
        name = params.get('name')
        arguments = params.get('arguments', {})
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return error(-32602, 'Malformed tool call')
        if 'task' in params:
            return error(-32602, 'Task-augmented calls are not supported')
        tool = next((item for item in TOOLS if item['name'] == name), None)
        if tool is None:
            return error(-32602, 'Unknown tool')
        if set(arguments) != set(tool['inputSchema']['required']):
            return tool_error(tool)
        try:
            if name == 'suggest_skills':
                entries = json.loads((ROOT / 'catalog/skills.json').read_text(encoding='utf-8'))
                result = recommend(arguments['query'], entries, 3)
            elif name == 'plan_tasks':
                result = plan(arguments['tasks'])
            elif name == 'optimize_context':
                result = optimize(arguments['blocks'], arguments['budget'])
            elif name == 'retrieve_context':
                result = retrieve(arguments['documents'], arguments['query'],
                                  limit=arguments['limit'], budget=arguments['budget'])
            elif name == 'route_model':
                result = route_model(arguments['models'], arguments['request'])
            else:
                result = compare(arguments['cases'])
        except (OSError, json.JSONDecodeError):
            return error(-32603, 'Internal server error')
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            return tool_error(tool)
        except Exception:
            return error(-32603, 'Internal server error')
        try:
            if not isinstance(result, dict):
                raise ValueError('tool result must be an object')
            text = json.dumps(result, ensure_ascii=True, allow_nan=False)
        except (TypeError, ValueError, RecursionError):
            return error(-32603, 'Internal server error')
        return success({'content': [{'type': 'text', 'text': text}],
                        'structuredContent': result, 'isError': False})


def main():
    server = Server()
    while True:
        line = sys.stdin.buffer.readline(MAX_LINE + 1)
        if not line:
            break
        # Never dispatch a truncated frame or read unbounded fragments.
        if len(line) > MAX_LINE or not line.endswith(b'\n'):
            return 2
        try:
            message = _decode(line)
        except (ValueError, UnicodeError, RecursionError):
            response = _error(None, -32700, 'Parse error')
        else:
            try:
                response = server.handle(message)
            except Exception:
                response = (None if isinstance(message, dict) and 'id' not in message
                            else _error(message, -32603, 'Internal server error'))
        if response is not None:
            try:
                encoded = (json.dumps(response, ensure_ascii=True, allow_nan=False) + '\n').encode('utf-8')
                sys.stdout.buffer.write(encoded)
                sys.stdout.buffer.flush()
            except (OSError, ValueError, TypeError, UnicodeError, RecursionError):
                return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
