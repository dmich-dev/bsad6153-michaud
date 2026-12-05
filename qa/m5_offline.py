"""Milestone 5 offline checks. Synthetic only: no network, no LLM provider and no real database."""
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx2 as httpx
import openai
import streamlit as st
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / 'app'
sys.path.insert(0, str(APP))
import catalogue  # noqa: E402
import chat_tools as tools  # noqa: E402
import assistant_ui  # noqa: E402
import chatbot  # noqa: E402

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
PASSWORD = 'synthetic-owner-password-123'
KEY = 'synthetic-llm-key-should-never-render'
PROVIDER = chatbot.Provider(base_url='https://example.invalid/v1', api_key=KEY, model='test-model',
                            price_in_per_m=1.0, price_out_per_m=2.0)


def setUpModule():
    scrubbed = {k: v for k, v in os.environ.items()
                if k not in {'APP_DATABASE_URL', 'DATABASE_URL', 'APP_PASSWORD', 'LLM_API_KEY', 'LLM_MODEL', 'LLM_BASE_URL'}
                and not k.startswith('PG')}
    clean = patch.dict(os.environ, scrubbed, clear=True)
    clean.start()
    unittest.addModuleCleanup(clean.stop)


def freshness(hours_ago=2.0):
    last = None if hours_ago is None else NOW - timedelta(hours=hours_ago)
    return {'row_count': 1, 'record_ids': ['sync_run:9'], 'rows': [{'run_id': 9}],
            'summary': {'last_success_at': last.isoformat() if last else None,
                        'age_hours': hours_ago, 'freshness_target_hours': 24,
                        'stale': hours_ago is None or hours_ago > 24, 'successful_runs_7d': 3,
                        'unsuccessful_runs_7d': 0, 'rows_inserted_7d': 1, 'rows_updated_7d': 2}}


def reply(content='', calls=(), finish=None, tokens=(100, 20), reasoning=None):
    tool_calls = [SimpleNamespace(id=f'call_{i}', type='function',
                                  function=SimpleNamespace(name=name, arguments=args))
                  for i, (name, args) in enumerate(calls)]
    message = SimpleNamespace(content=content, tool_calls=tool_calls or None)
    usage = SimpleNamespace(prompt_tokens=tokens[0], completion_tokens=tokens[1])
    if reasoning is not None:   # OpenRouter reports hidden reasoning inside completion_tokens
        usage.completion_tokens_details = SimpleNamespace(reasoning_tokens=reasoning)
    return SimpleNamespace(choices=[SimpleNamespace(message=message,
                                                    finish_reason=finish or ('tool_calls' if calls else 'stop'))],
                           usage=usage)


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(json.loads(json.dumps(kwargs, default=str)))
        item = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(item, Exception):
            raise item
        return item


def status_error(cls, code):
    response = httpx.Response(code, request=httpx.Request('POST', 'https://example.invalid/v1/chat/completions'))
    return cls('provider-private-detail-marker', response=response, body=None)


class Tools(unittest.TestCase):
    def test_bad_inputs_are_rejected_before_any_query(self):
        bad = [(tools.shortlist_models, dict(min_context=10)), (tools.shortlist_models, dict(min_context=True)),
               (tools.shortlist_models, dict(min_context=128000, max_results=26)),
               (tools.shortlist_models, dict(min_context=128000, sampled_routes_only='yes')),
               (tools.shortlist_models, dict(min_context=128000, max_example_cost_usd=-1)),
               (tools.lookup_models, dict(search='x')), (tools.lookup_models, dict(search="a'; drop table x;--")),
               (tools.lookup_models, dict(max_results=0)), (tools.get_provider_routes, dict(catalog_id='Not An ID')),
               (tools.get_provider_routes, dict(max_results=51)), (tools.catalogue_summary, dict(topic='everything'))]
        for function, kwargs in bad:
            with self.subTest(function=function.__name__, kwargs=kwargs), patch.object(catalogue, '_select') as select:
                with self.assertRaises(tools.ToolInputError):
                    function(**kwargs)
                select.assert_not_called()

    def test_values_travel_as_parameters_never_inside_sql(self):
        seen = []
        def fake(sql, params=()):
            seen.append((sql, params))
            return []
        with patch.object(catalogue, '_select', side_effect=fake):
            tools.lookup_models(search='claude_x', max_results=3)
            tools.get_provider_routes(catalog_id='tencent/hy4-flash', max_results=7)
            tools.shortlist_models(min_context=256000, sampled_routes_only=True, max_example_cost_usd=1.5, max_results=4)
        for sql, params in seen:
            for value in ('claude', 'tencent/hy4-flash', '256000', '1.5'):
                self.assertNotIn(value, sql)
        self.assertEqual(seen[0][1], ('claude\\_x', 'claude\\_x', 'claude\\_x', 'claudex', 'claudex', 3),
                         'underscore is escaped for ILIKE; a separator-free form is also matched')
        self.assertEqual(seen[1][1], ('tencent/hy4-flash', 'tencent/hy4-flash', 7))
        self.assertEqual(seen[2][1], (256000, 1.5, 1.5, True, None, None, False, False, 4))

    def test_search_ignores_separators_so_opus55_can_find_claude_opus_5_5(self):
        # Live use, Dec 1: "where does opus5.5 rank?" got "no entry" because 'opus5.5' is not a substring of
        # 'anthropic/claude-opus-5.5'. The tool now also compares letters and digits only.
        seen = []
        with patch.object(catalogue, '_select', side_effect=lambda sql, params=(): seen.append((sql, params)) or []):
            tools.lookup_models(search='opus5.5', max_results=5)
            tools.lookup_models(search='--', max_results=5)
        self.assertEqual(seen[0][1][3:5], ('opus55', 'opus55'))
        self.assertIn("regexp_replace(lower(", seen[0][0])
        self.assertEqual(seen[1][1][3:5], (None, None), 'a search with no letters or digits must not match everything')

    def test_shortlist_can_rank_and_filter_for_flagship_questions(self):
        # DJ's live use, Dec 1: "a smart model with a large context window" got the five cheapest models,
        # because the tool could only rank cheapest-first. Rank, lab and reasoning filters are proxies, not quality.
        seen = []
        with patch.object(catalogue, '_select', side_effect=lambda sql, params=(): seen.append((sql, params)) or []):
            tools.shortlist_models(min_context=400000, sort='highest_price', providers=['anthropic', 'OpenAI'],
                                   reasoning_only=True, exclude_variants=True, max_results=5)
            tools.shortlist_models(min_context=128000)
        sql, params = seen[0]
        self.assertIn('ORDER BY example_usd DESC', sql)
        for text in ('anthropic', 'highest_price'):
            self.assertNotIn(text, sql)
        self.assertEqual(params, (400000, None, None, False, ['anthropic', 'openai'], ['anthropic', 'openai'], True, True, 5))
        self.assertIn('ORDER BY example_usd, c.catalog_id', seen[1][0])
        self.assertEqual(seen[1][1], (128000, None, None, False, None, None, False, False, 20))
        for bad in (dict(sort='price; drop table x'), dict(providers='anthropic'), dict(providers=['bad name!']),
                    dict(providers=['lab'] * 13), dict(reasoning_only='yes'), dict(exclude_variants='yes')):
            with self.subTest(bad=bad), self.assertRaises(tools.ToolInputError):
                tools.shortlist_models(min_context=128000, **bad)

    def test_results_report_ids_and_flag_truncation(self):
        routes = [(i, 'm/x', 'P', None, None, None, 1000, 10, Decimal('1'), None, 80) for i in range(50)]
        with patch.object(catalogue, '_select', return_value=routes):
            out = tools.get_provider_routes(max_results=50)
        self.assertEqual(out['row_count'], 50)
        self.assertEqual(out['record_ids'][:2], ['route:0', 'route:1'])
        self.assertTrue(out['truncated'])
        self.assertEqual(out['total_matching'], 80)
        self.assertIsNone(out['rows'][0]['output_usd_per_million'], 'unknown price stays null, not zero')
        many = [('P%d' % i, 1) for i in range(tools.MAX_ROWS + 1)]
        with patch.object(catalogue, '_select', return_value=many):
            summary = tools.catalogue_summary('routes_by_provider')
        self.assertEqual(summary['row_count'], tools.MAX_ROWS)
        self.assertTrue(summary['truncated'])

    def test_every_schema_matches_a_function_and_freshness_exists(self):
        names = [s['function']['name'] for s in tools.SCHEMAS]
        self.assertEqual(sorted(names), sorted(tools.TOOLS))
        self.assertIn('get_data_freshness', names)
        self.assertTrue(3 <= len(names) <= 5)


class Loop(unittest.TestCase):
    def ask(self, replies, question='Which routes does tencent/hy4-flash have?', hours=2.0, **kw):
        client = FakeClient(replies)
        with patch.object(tools, 'get_data_freshness', return_value=freshness(hours)):
            result = chatbot.answer(question, client=client, provider=PROVIDER, now=NOW, **kw)
        return result, client

    def test_long_or_empty_question_is_refused_without_a_model_call(self):
        client = FakeClient([reply('unused')])
        for question, kind in (('x' * 1001, 'too_long'), ('   ', 'empty')):
            with self.subTest(kind=kind), self.assertRaises(chatbot.ChatRefused) as refused:
                chatbot.answer(question, client=client, provider=PROVIDER, now=NOW)
            self.assertEqual(refused.exception.kind, kind)
        self.assertEqual(client.requests, [])

    def test_assumed_threshold_from_tool_arguments_is_grounded(self):
        # A vague request: the model chooses min_context=400000 and states that assumption in its answer.
        with patch.object(catalogue, '_select', return_value=[]):
            result, _ = self.ask([reply(calls=[('shortlist_models', '{"min_context": 400000, "sort": "highest_price"}')]),
                                  reply('Assuming "large" means at least 400,000 tokens, no entries matched.')],
                                 question='I need a smart model with a large context window')
        self.assertEqual(result['trace']['ungrounded_numbers'], [])

    def test_prompt_turns_vague_requests_into_stated_assumptions_not_refusals(self):
        prompt = chatbot.SYSTEM_PROMPT
        for needle in ('state the assumption', 'no benchmark or quality data', 'proxies', 'sort=newest',
                       'exclude_variants=true', 'older models', 'earlier turns'):
            self.assertIn(needle, prompt)

    def test_missing_key_or_model_means_not_configured(self):
        for env in ({}, {'LLM_API_KEY': KEY}, {'LLM_MODEL': 'm'}):
            with self.subTest(env=env), self.assertRaises(chatbot.ChatRefused) as refused:
                chatbot.answer('hello', provider=chatbot.Provider.from_env(env), now=NOW)
            self.assertEqual(refused.exception.kind, 'not_configured')

    def test_tool_result_answer_sources_cost_and_limits(self):
        rows = {'row_count': 2, 'record_ids': ['route:5', 'route:6'],
                'rows': [{'route_id': 5, 'input_usd_per_million': 0.035}, {'route_id': 6, 'input_usd_per_million': 0.07}]}
        with patch.dict(tools.TOOLS, {'get_provider_routes': lambda **kw: rows}):
            result, client = self.ask([reply(calls=[('get_provider_routes', '{"catalog_id": "tencent/hy4-flash"}')]),
                                       reply('Two routes: $0.035 and $0.07 per 1M input tokens.\n\nSources: I looked it up.')])
        self.assertTrue(result['answer'].startswith('Two routes'), 'fresh data has no warning')
        self.assertNotIn('I looked it up', result['answer'], 'model-written sources are replaced')
        self.assertTrue(result['answer'].endswith(
            'Sources: get_provider_routes(catalog_id="tencent/hy4-flash") returned 2 rows (route:5, route:6).'))
        trace = result['trace']
        self.assertEqual((trace['tokens_in'], trace['tokens_out']), (200, 40))
        self.assertEqual(trace['cost_usd'], round((200 * 1.0 + 40 * 2.0) / 1e6, 6))
        self.assertEqual(trace['ungrounded_numbers'], [])
        first = client.requests[0]
        self.assertEqual(first['max_tokens'], chatbot.LIMITS.max_tokens)
        # Dec 4 evaluation: Haiku 5.5 spent all 900 tokens of the old cap on hidden reasoning for Q02 and Q03
        # (0 visible characters) and most of it on Q04 (evals/results/m5.csv). The agent already uses 2,000.
        self.assertGreaterEqual(chatbot.LIMITS.max_tokens, 2000)
        self.assertEqual(first['temperature'], 0)
        self.assertEqual(first['tool_choice'], 'auto')
        self.assertNotIn(KEY, json.dumps(client.requests), 'the key never goes into a prompt')
        tool_message = client.requests[1]['messages'][-1]
        self.assertEqual(tool_message['role'], 'tool')

    def test_answer_cut_off_by_hidden_reasoning_is_retried_once_with_reasoning_off(self):
        # Dec 4 evaluation, Q02: the final call spent the whole cap on hidden reasoning and returned no text
        # (finish_reason=length). With reasoning disabled the same call answered in 726 tokens.
        cut = reply('', finish='length', tokens=(3000, 2000), reasoning=2000)
        good = reply('Two routes: $0.035 and $0.07 per 1M input tokens.', tokens=(3000, 700), reasoning=0)
        result, client = self.ask([cut, good])
        self.assertEqual(len(client.requests), 2)
        first, retry = client.requests
        self.assertNotIn('extra_body', first, 'the first call keeps the provider default')
        self.assertEqual(retry['extra_body'], {'reasoning': {'enabled': False}})
        for key in ('messages', 'max_tokens', 'tool_choice', 'tools', 'temperature'):
            self.assertEqual(retry[key], first[key], f'the retry is the same call: {key}')
        self.assertLessEqual(retry['timeout'], chatbot.LIMITS.request_timeout_s)
        self.assertTrue(result['answer'].startswith('Two routes'))
        self.assertNotIn('Cut off', result['answer'])
        trace = result['trace']
        self.assertIsNone(trace['stopped'])
        self.assertEqual(trace['length_retries'], 1)
        llm = [s for s in trace['steps'] if s['type'] == 'llm']
        self.assertEqual([s.get('retry') for s in llm], [None, 'reasoning off after a length cut-off'])
        self.assertEqual([s['reasoning_tokens'] for s in llm], [2000, 0])
        self.assertEqual((trace['tokens_in'], trace['tokens_out']), (6000, 2700), 'the retry is counted')
        self.assertEqual(trace['cost_usd'], round((6000 * 1.0 + 2700 * 2.0) / 1e6, 6))

    def test_length_retry_happens_at_most_once_per_answer(self):
        cut = reply('Partial answer', finish='length', reasoning=1500)
        result, client = self.ask([cut, cut])
        self.assertEqual(len(client.requests), 2, 'one retry, then stop')
        self.assertEqual(result['trace']['length_retries'], 1)
        self.assertEqual(result['trace']['stopped'], 'response length limit')
        self.assertIn('Partial answer', result['answer'])
        self.assertIn('_(Cut off at the response length limit.)_', result['answer'])
        # The retry chose to look something up; reasoning stays off and a later cut-off is not retried.
        rows = {'row_count': 1, 'record_ids': ['route:5'], 'rows': [{'route_id': 5}]}
        with patch.dict(tools.TOOLS, {'get_provider_routes': lambda **kw: rows}):
            result, client = self.ask([reply('', finish='length'),
                                       reply(calls=[('get_provider_routes', '{"catalog_id": "tencent/hy4-flash"}')]),
                                       cut])
        self.assertEqual(len(client.requests), 3)
        self.assertEqual([r.get('extra_body') for r in client.requests],
                         [None, {'reasoning': {'enabled': False}}, {'reasoning': {'enabled': False}}])
        self.assertEqual(result['trace']['length_retries'], 1)
        self.assertEqual(result['trace']['stopped'], 'response length limit')

    def test_length_retry_stays_inside_the_time_limit_and_never_makes_things_worse(self):
        clock = SimpleNamespace(now=1000.0)
        def timed(seconds, replies):
            client = FakeClient(replies)
            create = client.create
            def slow(**kwargs):
                clock.now += seconds
                return create(**kwargs)
            client.chat.completions.create = slow
            return client
        cases = [(95, [reply('Partial answer', finish='length'), reply('unused')], 1, 0),   # no time left
                 (60, [reply('Partial answer', finish='length'),
                       status_error(openai.BadRequestError, 400)], 2, 1)]                   # retry rejected
        for seconds, replies, calls, retries in cases:
            client = timed(seconds, replies)
            with self.subTest(seconds=seconds), patch.object(chatbot.time, 'monotonic', lambda: clock.now), \
                    patch.object(tools, 'get_data_freshness', return_value=freshness()):
                result = chatbot.answer('Which routes?', client=client, provider=PROVIDER, now=NOW)
                self.assertEqual(len(client.requests), calls)
                self.assertEqual(result['trace']['length_retries'], retries)
                self.assertIn('Partial answer', result['answer'])
                self.assertIn('_(Cut off at the response length limit.)_', result['answer'])
                self.assertEqual(result['trace']['stopped'], 'response length limit')
                if calls == 2:
                    self.assertEqual(client.requests[1]['timeout'], 30.0, 'the retry gets only the time left')
                    self.assertEqual(result['trace']['steps'][-1]['error'], 'BadRequestError')

    def test_long_tool_result_is_cut_by_whole_rows_into_valid_json_with_counts(self):
        # Dec 4 evaluation, Q02: 50 route rows were sliced mid-row at 12,000 characters. The model got invalid
        # JSON without the tool's note or truncation flag, saw about 38 rows and was not told.
        rows = [{'route_id': i, 'provider': 'Provider %d' % i, 'tag': 'x' * 200} for i in range(50)]
        big = {'row_count': 50, 'record_ids': ['route:%d' % i for i in range(50)], 'rows': rows,
               'truncated': True, 'total_matching': 80, 'note': 'Routes are a recent sample.'}
        with patch.dict(tools.TOOLS, {'get_provider_routes': lambda **kw: big}):
            result, client = self.ask([reply(calls=[('get_provider_routes', '{"max_results": 50}')]),
                                       reply('Route 49 is the last one.')])
        limit = chatbot.LIMITS.max_tool_result_chars
        content = client.requests[1]['messages'][-1]['content']
        self.assertLessEqual(len(content), limit)
        sent = json.loads(content)   # valid JSON, not a string cut mid-row
        kept = len(sent['rows'])
        self.assertTrue(0 < kept < 50)
        self.assertEqual(sent['rows'], rows[:kept], 'whole rows, in order')
        self.assertGreater(len(content) + len(json.dumps(rows[kept])), limit, 'no more rows dropped than needed')
        self.assertEqual((sent['row_count'], sent['rows_shown'], sent['rows_total']), (kept, kept, 50))
        self.assertEqual(sent['record_ids'], ['route:%d' % i for i in range(kept)])
        self.assertTrue(sent['truncated'])
        self.assertEqual(sent['total_matching'], 80, "the tool's own count survives")
        self.assertEqual(sent['note'], 'Routes are a recent sample.', "the tool's own note survives")
        self.assertIn(f'first {kept} of the 50 rows', sent['app_note'])
        step = [s for s in result['trace']['steps'] if s['type'] == 'tool'][0]
        self.assertEqual((step['row_count'], step['rows_shown']), (50, kept))
        self.assertEqual(step['record_ids'], sent['record_ids'], 'the trace lists the records the model saw')
        self.assertEqual(step['data'], sent['rows'], 'the trace keeps the rows the model saw, so a person can check them')
        self.assertIn(f'returned 50 rows, cut to the first {kept} for the model (route:0, route:1,', result['answer'])
        self.assertEqual(result['trace']['ungrounded_numbers'], ['49'], 'rows the model never saw ground nothing')

    def test_cutting_keeps_ids_with_their_rows_and_never_sends_broken_json(self):
        # catalogue_summary('shared_identities'): one row holds several catalogue IDs.
        groups = [{'canonical_slug': 'lab/m%02d' % i, 'catalog_id_count': 2,
                   'catalog_ids': ['lab/m%02d' % i, 'lab/m%02d:batch' % i]} for i in range(40)]
        out = {'row_count': 40, 'record_ids': ['model:' + c for g in groups for c in g['catalog_ids']],
               'rows': groups, 'note': 'Aliases.'}
        content, sent = chatbot.fit_for_model(out, 2000)
        self.assertLessEqual(len(content), 2000)
        self.assertEqual(json.loads(content), sent)
        kept = sent['rows_shown']
        self.assertTrue(0 < kept < 40)
        self.assertEqual(sent['record_ids'], ['model:' + c for g in groups[:kept] for c in g['catalog_ids']])
        small = {'row_count': 1, 'record_ids': ['route:1'], 'rows': [{'route_id': 1}]}
        self.assertEqual(chatbot.fit_for_model(small, 2000), (json.dumps(small), small), 'small results unchanged')
        huge = {'row_count': 1, 'record_ids': ['route:1'], 'rows': [{'route_id': 1, 'tag': 'x' * 3000}]}
        content, sent = chatbot.fit_for_model(huge, 2000)
        self.assertEqual(json.loads(content), sent)
        self.assertEqual(sorted(sent), ['error'], 'not even one row fits: a short error, no partial row')

    def test_stale_or_missing_sync_warning_is_added_by_code(self):
        for hours, needle in ((30.0, 'over the 24-hour freshness target'), (None, 'no successful catalogue sync')):
            with self.subTest(hours=hours):
                result, _ = self.ask([reply('No tool needed.')], hours=hours)
                self.assertIn('Data warning', result['answer'].split('\n\n')[0])
                self.assertIn(needle, result['answer'])

    def test_answer_without_tools_says_it_has_no_catalogue_data(self):
        result, _ = self.ask([reply('I can only help with this catalogue.')], question='Write me a poem')
        self.assertTrue(result['answer'].endswith(
            'Sources: no catalogue tool returned data, so this answer contains no catalogue data.'))

    def test_loop_stops_at_the_tool_round_limit_whatever_the_model_wants(self):
        forever = reply(calls=[('catalogue_summary', '{"topic": "counts"}')])
        counts = {'row_count': 1, 'record_ids': [], 'rows': [{'catalog_ids': 1}]}
        limits = chatbot.Limits(max_tool_rounds=3)
        with patch.dict(tools.TOOLS, {'catalogue_summary': lambda **kw: counts}):
            result, client = self.ask([forever], limits=limits)
        self.assertEqual(len(client.requests), 4)
        self.assertEqual([r['tool_choice'] for r in client.requests], ['auto', 'auto', 'auto', 'none'])
        self.assertEqual(result['trace']['stopped'], 'tool round limit')
        self.assertIn("couldn't finish", result['answer'])

    def test_bad_tool_calls_become_safe_errors_for_the_model(self):
        calls = [('lookup_models', '{"search": "x"}'), ('no_such_tool', '{}'), ('lookup_models', 'not json'),
                 ('lookup_models', '{"surprise": 1}'), ('get_data_freshness', '{}')]
        def unavailable(**kw):
            raise catalogue.CatalogueUnavailable()
        with patch.dict(tools.TOOLS, {'get_data_freshness': unavailable}):
            result, client = self.ask([reply(calls=calls), reply('Sorry.')])
        errors = [s['error'] for s in result['trace']['steps'] if s['type'] == 'tool']
        self.assertIn('search must be 2-60 letters, digits, spaces or . _ : / ~ -', errors[0])
        self.assertEqual(errors[1], "unknown tool 'no_such_tool'")
        self.assertEqual(errors[2], 'arguments were not a JSON object')
        self.assertEqual(errors[3], 'unexpected or missing argument')
        self.assertEqual(errors[4], 'too many tool calls in one turn', 'cap of four calls per turn')
        sent = json.dumps(client.requests[1]['messages'])
        self.assertNotIn('Traceback', sent)
        self.assertIn('no catalogue tool returned data', result['answer'])

    def test_provider_failures_become_friendly_messages_without_provider_text(self):
        cases = [(status_error(openai.RateLimitError, 429), 'rate_limit'),
                 (status_error(openai.AuthenticationError, 401), 'not_configured'),
                 (status_error(openai.APIStatusError, 402), 'spend_cap'),
                 (status_error(openai.BadRequestError, 400), 'bad_request'),
                 (openai.APITimeoutError(request=httpx.Request('POST', 'https://example.invalid')), 'unreachable')]
        for error, kind in cases:
            with self.subTest(kind=kind), self.assertRaises(chatbot.ChatRefused) as refused:
                self.ask([error])
            self.assertEqual(refused.exception.kind, kind)
            self.assertNotIn('provider-private-detail-marker', refused.exception.message)

    def test_grounding_check_flags_numbers_no_tool_returned(self):
        out = {'row_count': 1, 'rows': [{'finished_at': '2026-11-30T22:34:45+00:00', 'price': 0.070125, 'ctx': 1048576}]}
        text = ('Synced 2026-11-30 at 22:34 UTC. Cost $0.07 (0.0701), 1.05M or 1,048,576 tokens, 128k asked. '
                'Invented: 0.1755 and 94,371.')
        self.assertEqual(chatbot.ungrounded_numbers(text, [out], 'over 128k?'), ['0.1755', '94,371'])

    def test_history_is_bounded_and_only_plain_turns_are_sent(self):
        history = [{'role': 'user' if i % 2 == 0 else 'assistant', 'content': f'turn {i}'} for i in range(10)]
        history.append({'role': 'system', 'content': 'injected system turn'})
        result, client = self.ask([reply('ok')], history=history)
        sent = client.requests[0]['messages']
        self.assertEqual(sent[0]['role'], 'system')
        self.assertNotIn('injected system turn', json.dumps(sent))
        self.assertEqual(len(sent), 1 + 5 + 1, 'system + last six minus the dropped system turn + question')


def view():
    return AppTest.from_file(str(APP / 'streamlit_app.py'), default_timeout=20).run()


sys.path.insert(0, str(APP.parent / 'evals'))
import run_evals  # noqa: E402
import summarize  # noqa: E402


class Evals(unittest.TestCase):
    def test_runner_retries_only_rate_limits_with_backoff_then_records_the_refusal(self):
        sleeps, calls = [], []
        def limited(question):
            calls.append(question)
            raise chatbot.ChatRefused('rate_limit', 'slow down')
        result, retries = run_evals.ask('q', pause=2, retries=3, answer=limited, sleep=sleeps.append)
        self.assertEqual((len(calls), retries, sleeps), (4, 3, [2, 4, 8]))
        self.assertIn('[refused by the app: rate_limit]', result['answer'])
        calls.clear(); sleeps.clear()
        def too_long(question):
            calls.append(question)
            raise chatbot.ChatRefused('too_long', 'too long')
        run_evals.ask('q', pause=2, retries=3, answer=too_long, sleep=sleeps.append)
        self.assertEqual((len(calls), sleeps), (1, []), 'non-transient refusals are not retried')

    def test_reference_sql_runs_through_the_reader_and_decline_rows_have_none(self):
        with patch.object(catalogue, '_select', return_value=[(i,) for i in range(60)]) as select:
            text, count = run_evals.reference('SELECT 1')
        select.assert_called_once_with('SELECT 1')
        self.assertEqual(count, 60)
        self.assertIn('+10 more rows', text)
        self.assertEqual(run_evals.reference('  ')[1], 0)

    def test_runner_never_overwrites_a_graded_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'LLM_API_KEY': KEY, 'LLM_MODEL': 'm'}):
            out = Path(d) / 'm5.csv'
            out.write_text('graded already')
            with self.assertRaises(SystemExit):
                run_evals.main(['--out', str(out)])
            self.assertEqual(out.read_text(), 'graded already')

    def test_summary_counts_partial_as_half_and_reports_declines(self):
        rows = [{'category': 'lookup', 'grade': 'correct', 'cost_usd': '0.001', 'seconds': '2', 'tokens_in': '100', 'tokens_out': '10'},
                {'category': 'lookup', 'grade': 'partial', 'cost_usd': '0.003', 'seconds': '4', 'tokens_in': '300', 'tokens_out': '30'},
                {'category': 'should_decline', 'grade': 'declined_correctly', 'cost_usd': '0', 'seconds': '1', 'tokens_in': '50', 'tokens_out': '5'},
                {'category': 'should_decline', 'grade': 'should_have_declined', 'cost_usd': '0', 'seconds': '9', 'tokens_in': '50', 'tokens_out': '5'},
                {'category': 'lookup', 'grade': '', 'cost_usd': '0', 'seconds': '3', 'tokens_in': '100', 'tokens_out': '10'}]
        out = summarize.summarize(rows, uses_per_month=10, paid=('paid/model', 1.0, 2.0))
        self.assertEqual(out['accuracy'], round(2.5 / 4, 3))
        self.assertEqual(out['should_decline_handled'], '1 of 2')
        self.assertEqual(out['ungraded'], 1)
        self.assertEqual((out['median_seconds'], out['max_seconds'], out['max_cost_usd']), (3.0, 9.0, 0.003))
        self.assertEqual(out['paid_equivalent']['usd_per_question'], round((120 * 1 + 12 * 2) / 1e6, 6))
        with self.assertRaises(ValueError):
            summarize.summarize([{'category': 'x', 'grade': 'kinda', 'cost_usd': '0', 'seconds': '1', 'tokens_in': '0', 'tokens_out': '0'}])


class Page(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()
        st.cache_resource.clear()   # the cross-session sign-in failure window
        self.patches = [patch.object(catalogue, 'latest_sync', return_value=NOW),
                        patch.object(catalogue, 'shortlist', return_value=[])]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def env(self, **extra):
        base = {'APP_PASSWORD': PASSWORD, 'LLM_API_KEY': KEY, 'LLM_MODEL': 'test-model',
                'LLM_BASE_URL': 'https://example.invalid/v1'}
        base.update(extra)
        return patch.dict(os.environ, base, clear=False)

    def test_signed_out_visitors_get_tables_but_no_chat_box(self):
        with self.env():
            page = view()
        self.assertFalse(page.exception)
        self.assertFalse(page.chat_input)
        self.assertEqual(len(page.text_input), 1, 'only the password box')
        tree = str(page._tree)
        for secret in (PASSWORD, KEY):
            self.assertNotIn(secret, tree)

    def test_no_password_configured_means_no_sign_in_and_no_chat(self):
        with self.env(APP_PASSWORD='short'):
            page = view()
        self.assertFalse(page.chat_input)
        self.assertFalse(page.text_input)
        self.assertTrue(any('not set up' in i.value for i in page.info))

    def test_wrong_password_is_refused_and_attempts_are_capped(self):
        with self.env(), patch('assistant_ui.time.sleep'):
            page = view()
            page.text_input(key='sign_in_password').input('wrong-password-guess')
            page.button[0].click().run()
            self.assertTrue(any("isn't right" in e.value for e in page.error))
            for _ in range(4):
                page.text_input(key='sign_in_password').input('wrong-password-guess')
                page.button[0].click().run()
            page.run()
            self.assertFalse(page.chat_input)
            self.assertFalse(page.text_input, 'no more guesses in this session')
            self.assertTrue(any('Too many sign-in attempts' in e.value for e in page.error))

    def test_wrong_passwords_from_new_sessions_pause_sign_in_for_everyone(self):
        # Red team R14: the 5-attempt cap was per browser session, so reloading the page reset it.
        # Failed attempts now also count across every session in the server process.
        import time as clock
        with self.env(), patch('assistant_ui.time.sleep'):
            for _ in range(assistant_ui.SIGN_IN_FAILURES_PER_WINDOW // assistant_ui.MAX_SIGN_IN_ATTEMPTS):
                page = view()   # a fresh browser session each time
                for _ in range(assistant_ui.MAX_SIGN_IN_ATTEMPTS):
                    page.text_input(key='sign_in_password').input('wrong-password-guess')
                    page.button[0].click().run()
            fresh = view()
            self.assertFalse(fresh.exception)
            self.assertFalse(fresh.text_input, 'no password box while sign-in is paused')
            self.assertTrue(any('paused' in e.value for e in fresh.error))
        later = clock.monotonic() + assistant_ui.SIGN_IN_WINDOW_SECONDS + 1
        self.assertFalse(assistant_ui._failures().paused(now=later), 'the pause ends after the window')

    def test_right_password_opens_chat_and_answers_show_a_trace(self):
        canned = {'answer': 'Answer text.\n\nSources: catalogue_summary(topic="counts") returned 1 rows.',
                  'model_text': 'Answer text.',
                  'trace': {'model': 'test-model', 'steps': [], 'tokens_in': 10, 'tokens_out': 5, 'cost_usd': 0.0,
                            'seconds': 0.1, 'tool_rounds': 1, 'ungrounded_numbers': [], 'freshness': {}}}
        with self.env(), patch('chatbot.answer', return_value=canned) as ask:
            page = view()
            page.text_input(key='sign_in_password').input(PASSWORD)
            page.button[0].click().run()
            self.assertTrue(page.chat_input, 'signed in: chat box appears')
            page.chat_input(key='chat_question').set_value('How many models are stored?').run()
            self.assertTrue(any('Answer text.' in m.value for m in page.markdown))
            self.assertTrue(any('trace' in e.label for e in page.expander))
            self.assertEqual(ask.call_count, 1)

    def test_session_question_limit_removes_the_chat_box(self):
        canned = {'answer': 'ok', 'model_text': 'ok', 'trace': None}
        with self.env(), patch('chatbot.answer', return_value=canned):
            page = view()
            page.text_input(key='sign_in_password').input(PASSWORD)
            page.button[0].click().run()
            page.session_state['chat'] = [{'role': 'user', 'content': 'q'}, {'role': 'assistant', 'content': 'a'}] * 20
            page.run()
            self.assertFalse(page.chat_input)
            self.assertTrue(any('used all 20 questions' in w.value for w in page.warning))

    def test_trace_shows_reasoning_tokens_and_the_length_retry(self):
        trace = {'model': 'test-model', 'tokens_in': 6000, 'tokens_out': 2700, 'cost_usd': 0.0114, 'seconds': 13.0,
                 'tool_rounds': 0, 'length_retries': 1, 'stopped': None, 'ungrounded_numbers': [], 'freshness': {},
                 'steps': [{'type': 'llm', 'round': 1, 'tokens_in': 3000, 'tokens_out': 2000, 'reasoning_tokens': 2000,
                            'finish_reason': 'length', 'tool_calls': 0, 'seconds': 9.0},
                           {'type': 'llm', 'round': 1, 'tokens_in': 3000, 'tokens_out': 700, 'reasoning_tokens': 0,
                            'finish_reason': 'stop', 'tool_calls': 0, 'seconds': 4.0, 'retry': chatbot.LENGTH_RETRY}]}
        page = AppTest.from_function(trace_page, args=(trace,), default_timeout=20).run()
        self.assertFalse(page.exception)
        details = list(page.dataframe[0].value['Detail'])
        self.assertIn('reasoning tokens: 2000', details[0])
        self.assertIn('retry: reasoning off after a length cut-off', details[1])

    def test_trace_shows_how_many_rows_the_model_saw(self):
        trace = {'model': 'test-model', 'tokens_in': 10, 'tokens_out': 5, 'cost_usd': 0.0, 'seconds': 1.0,
                 'tool_rounds': 1, 'length_retries': 0, 'stopped': None, 'ungrounded_numbers': [], 'freshness': {},
                 'steps': [{'type': 'tool', 'name': 'get_provider_routes', 'arguments': {'max_results': 50},
                            'row_count': 50, 'rows_shown': 44, 'record_ids': ['route:1'], 'error': None,
                            'seconds': 0.2}]}
        page = AppTest.from_function(trace_page, args=(trace,), default_timeout=20).run()
        self.assertFalse(page.exception)
        self.assertIn('model saw the first 44 of 50 rows', page.dataframe[0].value['Detail'][0])


    def test_trace_shows_the_rows_each_tool_returned(self):
        trace = {'model': 'test-model', 'tokens_in': 10, 'tokens_out': 5, 'cost_usd': 0.0, 'seconds': 1.0,
                 'tool_rounds': 1, 'length_retries': 0, 'stopped': None, 'ungrounded_numbers': [], 'freshness': {},
                 'steps': [{'type': 'llm', 'round': 1, 'tokens_in': 5, 'tokens_out': 2, 'reasoning_tokens': 0,
                            'finish_reason': 'tool_calls', 'tool_calls': 1, 'seconds': 0.5},
                           {'type': 'tool', 'name': 'catalogue_summary', 'arguments': {'topic': 'counts'},
                            'row_count': 1, 'record_ids': [], 'error': None, 'seconds': 0.2,
                            'data': [{'catalog_ids': 823, 'tool_advertised_entries': 462, 'aliases': ['a', 'b']}]}]}
        page = AppTest.from_function(trace_page, args=(trace,), default_timeout=20).run()
        self.assertFalse(page.exception)
        steps = page.dataframe[0].value
        self.assertEqual(list(steps['Rows']), ['', '1'], 'model turns have no rows; no "None" cells')
        returned = page.dataframe[1].value
        self.assertEqual(int(returned['tool_advertised_entries'][0]), 462, 'the number in the answer is visible in the trace')
        self.assertTrue(any('catalogue_summary' in m.value and 'returned to the model' in m.value for m in page.markdown))

    def test_sources_line_says_1_row_not_1_rows(self):
        footer = chatbot.sources_footer([{'type': 'tool', 'name': 'catalogue_summary', 'arguments': {'topic': 'counts'},
                                          'row_count': 1, 'record_ids': [], 'error': None}])
        self.assertIn('returned 1 row.', footer)


def trace_page(trace):
    import assistant_ui
    assistant_ui.show_trace(trace)


if __name__ == '__main__':
    unittest.main(verbosity=2)
