"""Optional interoperability trial using an already installed official MCP SDK.

This is deliberately outside unittest discovery and adds no SDK dependency to
GIDEON. It launches only the explicitly selected local server, sends synthetic
fixtures over stdio and never starts a model or installs a package. A successful
trial covers this client/library version, not Codex or Claude Code behavior.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import tempfile


NAMES = {
    'suggest_skills', 'plan_tasks', 'optimize_context',
    'compare_answers', 'retrieve_context', 'route_model',
}
PROTOCOLS = {'2025-11-25', '2025-06-18'}


class TrialFailure(Exception):
    """A fixed assertion label, safe to include in a failure report."""


def fixtures():
    """Independent, small expectations; no imports from GIDEON's implementation."""
    return {
        'suggest_skills': {'query': 'code-review'},
        'plan_tasks': {'tasks': [
            {'id': 'first', 'title': 'Проверка 🤖'},
            {'id': 'next', 'title': 'Next step', 'depends_on': ['first']},
        ]},
        'optimize_context': {
            'blocks': [
                {'id': 'first', 'text': 'Москва 🤖', 'required': True},
                {'id': 'duplicate', 'text': 'Москва 🤖'},
            ], 'budget': 64,
        },
        'compare_answers': {'cases': [
            {'id': 'one', 'expected': 'да', 'baseline': 'нет', 'candidate': 'да'},
        ]},
        'retrieve_context': {
            'documents': [{'id': 'demo', 'text': 'Москва\nПроверка 🤖'}],
            'query': 'москва', 'limit': 1, 'budget': 1000,
        },
        'route_model': {
            'models': [{
                'id': 'synthetic-local', 'location': 'local',
                'availability': 'available', 'capabilities': ['text'],
                'context_tokens': 1000, 'max_output_tokens': 200,
                'ram_mib': 64, 'vram_mib': 0,
                'input_microusd_per_million': 0,
                'output_microusd_per_million': 0, 'priority': 0,
            }],
            'request': {
                'capabilities': ['text'], 'input_tokens': 100,
                'max_output_tokens': 50, 'available_ram_mib': 128,
                'available_vram_mib': 0, 'max_cost_microusd': 0,
                'allow_remote': False, 'allow_paid': False,
                'policy': 'local_first',
            },
        },
    }


def expect(condition, name, report):
    """Remain effective when Python is invoked with optimization enabled."""
    if not condition:
        raise TrialFailure(name)
    report['checks'].append(name)


async def trial(config, report):
    # Optional imports live here so --help works with the stdlib-only SDK.
    import anyio
    from mcp import ClientSession, StdioServerParameters, types
    from mcp.client.stdio import stdio_client
    from mcp.shared.exceptions import McpError

    with tempfile.TemporaryDirectory(prefix='gideon-mcp-client-') as scratch:
        stderr_path = Path(scratch) / 'server-stderr.txt'
        with stderr_path.open('w+', encoding='utf-8') as errlog:
            params = StdioServerParameters(
                command=config['command'], args=config['args'], cwd=scratch,
                env={'PYTHONUTF8': '1', 'PYTHONNOUSERSITE': '1',
                     'PYTHONDONTWRITEBYTECODE': '1'},
                encoding='utf-8', encoding_error_handler='strict',
            )
            with anyio.fail_after(30):
                async with stdio_client(params, errlog=errlog) as (read, write):
                    async with ClientSession(
                        read, write, read_timeout_seconds=timedelta(seconds=5),
                        client_info=types.Implementation(
                            name='gideon-external-sdk-trial', version='1',
                        ),
                    ) as session:
                        if config['protocol'] is None:
                            initialized = await session.initialize()
                        else:
                            # The public typed request API selects the older
                            # revision without patching SDK globals or encoding
                            # JSON-RPC ourselves. This server needs no callbacks.
                            initialized = await session.send_request(
                                types.ClientRequest(types.InitializeRequest(
                                    params=types.InitializeRequestParams(
                                        protocolVersion=config['protocol'],
                                        capabilities=types.ClientCapabilities(),
                                        clientInfo=types.Implementation(
                                            name='gideon-external-sdk-trial', version='1',
                                        ),
                                    ),
                                )), types.InitializeResult,
                            )
                            await session.send_notification(
                                types.ClientNotification(types.InitializedNotification()),
                            )
                        report['protocol_version'] = initialized.protocolVersion
                        report['server'] = initialized.serverInfo.model_dump(
                            exclude_none=True,
                        )
                        expect(initialized.protocolVersion in PROTOCOLS,
                               'supported_protocol_negotiated', report)
                        if config['protocol'] is not None:
                            expect(initialized.protocolVersion == config['protocol'],
                                   'requested_protocol_preserved', report)
                        expect(initialized.serverInfo.name == 'gideon-open-lab',
                               'server_identity', report)
                        expect(bool(initialized.serverInfo.version),
                               'server_version_present', report)
                        if config['expected_version'] is not None:
                            expect(initialized.serverInfo.version == config['expected_version'],
                                   'expected_server_version', report)
                        expect(initialized.capabilities.tools is not None,
                               'tools_capability', report)
                        await session.send_ping()
                        expect(True, 'ping_after_initialize', report)
                        listing = await session.list_tools()
                        names = [tool.name for tool in listing.tools]
                        report['tool_names'] = sorted(names)
                        expect(len(names) == len(NAMES) and set(names) == NAMES,
                               'six_tools_discovered', report)
                        expect(listing.nextCursor is None, 'no_more_tool_pages', report)
                        expect(all(
                            tool.annotations is not None
                            and tool.annotations.readOnlyHint is True
                            and tool.annotations.openWorldHint is False
                            for tool in listing.tools
                        ), 'read_only_closed_world_annotations', report)
                        expect(all(
                            tool.inputSchema.get('type') == 'object'
                            and tool.inputSchema.get('additionalProperties') is False
                            for tool in listing.tools
                        ), 'object_input_schemas', report)

                        schemas = {tool.name: tool.inputSchema for tool in listing.tools}
                        nested = [
                            ('plan_tasks', 'tasks', {'id', 'title'}),
                            ('optimize_context', 'blocks', {'id', 'text'}),
                            ('compare_answers', 'cases', {'id', 'expected', 'baseline', 'candidate'}),
                            ('retrieve_context', 'documents', {'id', 'text'}),
                            ('route_model', 'models', set(fixtures()['route_model']['models'][0])),
                        ]
                        for tool_name, field, required in nested:
                            item = schemas[tool_name]['properties'][field]['items']
                            expect(set(item['required']) == required
                                   and required <= set(item['properties'])
                                   and item['additionalProperties'] is False,
                                   tool_name + ':nested_input_contract', report)
                        request_schema = schemas['route_model']['properties']['request']
                        expect(set(request_schema['required']) == set(fixtures()['route_model']['request'])
                               and request_schema['additionalProperties'] is False,
                               'route_model:request_input_contract', report)

                        results = {}
                        valid = fixtures()
                        for name, arguments in valid.items():
                            answer = await session.call_tool(name, arguments)
                            expect(answer.isError is False, name + ':success', report)
                            expect(len(answer.content) == 1 and answer.content[0].type == 'text',
                                   name + ':text_result', report)
                            results[name] = json.loads(answer.content[0].text)
                            expect(isinstance(results[name], dict), name + ':json_object', report)
                            expect(answer.structuredContent == results[name],
                                   name + ':structured_and_text_results_match', report)

                        skills = results['suggest_skills']
                        expect(bool(skills['ranked']) and skills['automatic_action'] is False,
                               'skill_recommendation_without_action', report)
                        plan = results['plan_tasks']
                        expect(plan['ready'] == ['first']
                               and plan['blocked']['next']['dependencies'] == ['first']
                               and plan['executes_tasks'] is False,
                               'dependency_plan', report)
                        context = results['optimize_context']
                        expect(context['text'] == 'Москва 🤖'
                               and context['utf8_bytes'] == len('Москва 🤖'.encode('utf-8'))
                               and context['selected'] == ['first']
                               and context['excluded'][0]['reason'] == 'exact_duplicate',
                               'unicode_context_and_exact_deduplication', report)
                        compared = results['compare_answers']
                        expect(compared['n'] == 1 and compared['wins'] == 1
                               and compared['model_executed'] is False,
                               'exact_answer_comparison', report)
                        retrieved = results['retrieve_context']
                        expect(retrieved['hits'][0]['source_id'] == 'demo'
                               and 'Москва' in retrieved['context']
                               and retrieved['model_executed'] is False,
                               'unicode_source_retrieval', report)
                        routed = results['route_model']
                        expect(routed['status'] == 'selected'
                               and routed['selected'] == 'synthetic-local'
                               and routed['estimated_cost_microusd'] == 0
                               and routed['network_used'] is False
                               and routed['model_executed'] is False,
                               'local_zero_cost_metadata_selection', report)

                        invalid = {
                            'suggest_skills': {'query': []},
                            'plan_tasks': {'tasks': []},
                            'optimize_context': {'blocks': valid['optimize_context']['blocks'], 'budget': 0},
                            'compare_answers': {'cases': []},
                            'retrieve_context': dict(valid['retrieve_context'], limit=0),
                            'route_model': dict(valid['route_model'], request={}),
                        }
                        for name, arguments in invalid.items():
                            answer = await session.call_tool(name, arguments)
                            expect(answer.isError is True, name + ':validation_error', report)
                            await session.send_ping()
                            expect(True, name + ':session_recovers', report)

                        for name, arguments in valid.items():
                            missing = await session.call_tool(name, {})
                            extra = await session.call_tool(name, dict(arguments, unexpected='do-not-echo-fixture'))
                            expect(missing.isError is True, name + ':missing_arguments_tool_error', report)
                            expect(extra.isError is True, name + ':extra_arguments_tool_error', report)
                            expect('do-not-echo-fixture' not in extra.model_dump_json(),
                                   name + ':sanitized_validation_feedback', report)

                        try:
                            await session.call_tool('not_a_gideon_tool', {})
                        except McpError as error:
                            expect(error.error.code == -32602, 'unknown_tool_protocol_error', report)
                        else:
                            raise TrialFailure('unknown_tool_protocol_error')
                        try:
                            await session.list_tools(cursor='never-issued')
                        except McpError as error:
                            expect(error.error.code == -32602, 'invalid_cursor_protocol_error', report)
                        else:
                            raise TrialFailure('invalid_cursor_protocol_error')
                        try:
                            await session.list_tools(cursor='')
                        except McpError as error:
                            expect(error.error.code == -32602, 'empty_cursor_protocol_error', report)
                        else:
                            raise TrialFailure('empty_cursor_protocol_error')
                        answer = await session.call_tool(
                            'plan_tasks', valid['plan_tasks'],
                            meta={'gideon-test': 'synthetic'},
                        )
                        expect(answer.isError is False, 'tool_meta_and_protocol_error_recovery', report)
                        listing = await session.list_tools()
                        expect({tool.name for tool in listing.tools} == NAMES,
                               'tool_list_remains_available', report)
            errlog.flush()
            stderr_bytes = stderr_path.read_bytes()
            report['server_stderr_bytes'] = len(stderr_bytes)
            report['server_stderr_sha256'] = hashlib.sha256(stderr_bytes).hexdigest()
            expect(not stderr_bytes, 'no_server_stderr', report)
        expect(True, 'stdio_session_closed', report)


def absolute_file(value):
    candidate = Path(value)
    if not candidate.is_absolute() or not candidate.is_file():
        raise argparse.ArgumentTypeError('Expected an existing absolute file path')
    return str(candidate)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=absolute_file, default=sys.executable,
                        help='Server interpreter; defaults to this Python executable')
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--server', type=absolute_file, help='Absolute source tools/mcp_local.py')
    target.add_argument('--module', choices=['gideon_open_lab.tools.mcp_local'],
                        help='Launch the installed SDK with isolated Python')
    target.add_argument('--entry-point', type=absolute_file, help='Absolute installed gideon-mcp executable')
    parser.add_argument('--expected-version', help='Require this exact server VERSION string')
    parser.add_argument('--protocol', choices=sorted(PROTOCOLS),
                        help='Explicit typed initialization; default uses ClientSession.initialize')
    parser.add_argument('--report', '--output', dest='output', type=Path,
                        help='Create a new JSON report; never overwrite')
    args = parser.parse_args(argv)
    if args.output is not None and (args.output.exists() or args.output.is_symlink()):
        parser.error('Report output already exists')
    report = {
        'schema_version': 1,
        'status': 'failed',
        'client': 'modelcontextprotocol/python-sdk',
        'transport': 'stdio_subprocess',
        'client_python_version': platform.python_version(),
        'client_platform': platform.system(),
        'requested_protocol': args.protocol or 'client_default',
        'observed_at': datetime.now(timezone.utc).isoformat(),
        'checks': [],
        'scope': {
            'fixtures': 'synthetic', 'model_requests': 0,
            'codex_or_claude_trial': False, 'full_mcp_conformance': False,
            'network_monitoring': 'not_performed',
        },
    }
    for package in ('mcp', 'anyio', 'pydantic'):
        try:
            version = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            version = None
        report.setdefault('client_packages', {})[package] = version
    config = {'command': args.python, 'expected_version': args.expected_version,
              'protocol': args.protocol}
    if args.server:
        # -I removes the source script directory from sys.path; source modules
        # intentionally import their stdlib-only neighbours from that directory.
        config['args'] = [args.server]
        report['target_kind'] = 'source_script'
        report['server_source_sha256'] = hashlib.sha256(Path(args.server).read_bytes()).hexdigest()
    elif args.module:
        config['args'] = ['-I', '-m', args.module]
        report['target_kind'] = 'installed_module'
    else:
        config.update(command=args.entry_point, args=[])
        report['target_kind'] = 'installed_entry_point'
    try:
        import anyio
        anyio.run(trial, config, report)
        report['status'] = 'pass'
    except Exception as error:
        # Do not echo arbitrary provider/tool content in a failure report.
        report['error_type'] = type(error).__name__
        pending = [error]
        while pending:
            item = pending.pop()
            if isinstance(item, TrialFailure):
                report['failed_check'] = str(item)
                break
            pending.extend(getattr(item, 'exceptions', ()))
    report['checks_passed'] = len(report['checks'])
    payload = json.dumps(report, ensure_ascii=True, indent=2) + '\n'
    if args.output is not None:
        try:
            with args.output.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(payload)
        except OSError:
            print('Could not create the requested new report.', file=sys.stderr)
            return 2
    print(payload, end='')
    return 0 if report['status'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
