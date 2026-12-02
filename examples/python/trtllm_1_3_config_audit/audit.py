"""Audit a TensorRT-LLM 1.2 deployment description for behaviour that changes in 1.3.0. Author: Sandeep Belgavi.

Rules come from the v1.3.0 tag (docs/source/release-notes.md, docs/source/features/disagg-serving.md,
examples/disaggregated/README.md, README.md telemetry section). Nothing here imports or runs
TensorRT-LLM; the input is a plain JSON description of how the service is launched and called.
"""

TELEMETRY_ENV = {'TRTLLM_NO_USAGE_STATS': '1', 'DO_NOT_TRACK': '1', 'TELEMETRY_DISABLED': 'true'}
LOGPROBS_CAP = 100
KV_TIMEOUT_DEFAULT_MS = 60000


def effective(cli, yaml_cfg, version):
    """Effective top-level options. Up to 1.2.x YAML beat explicit CLI flags; from 1.3.0 explicit flags win."""
    out = dict(cli)
    for k, v in yaml_cfg.items():
        if k not in cli or version < (1, 3):
            out[k] = v
    return out


def audit(d):
    findings = []

    def add(fid, severity, finding, action):
        findings.append({'id': fid, 'severity': severity, 'finding': finding, 'action': action})

    cli, cfg = d['serve_cli_flags'], d['yaml_config']
    before, after = effective(cli, cfg, (1, 2)), effective(cli, cfg, (1, 3))
    for k in sorted(set(before) | set(after)):
        if before.get(k) != after.get(k):
            add('cli-over-yaml', 'high', f'{k}: {before.get(k)} under 1.2, {after.get(k)} under 1.3 (explicit flag now wins over the YAML)',
                f'remove --{k} from the launch command or make it equal to the YAML value')

    dis = d.get('disaggregated') or {}
    if dis.get('enabled'):
        ctc = dis.get('cache_transceiver_config', {})
        timeout = ctc.get('kv_transfer_timeout_ms', KV_TIMEOUT_DEFAULT_MS)
        if 'kv_transfer_timeout_ms' not in ctc:
            worst = d.get('slowest_kv_wait_seen_s', 0)
            sev = 'high' if worst * 1000 > timeout else 'medium'
            add('kv-timeout-default', sev, f'kv_transfer_timeout_ms unset: 1.3 cancels a request whose KV cache has not arrived in {timeout // 1000} s '
                f'(no timeout before); slowest wait seen {worst} s', 'set cache_transceiver_config.kv_transfer_timeout_ms explicitly on every worker')
        keyed = [w['name'] for w in dis['workers'] if w.get('auth_key_set')]
        unkeyed = [w['name'] for w in dis['workers'] if not w.get('auth_key_set')]
        if keyed and unkeyed:
            add('auth-key-mixed', 'high', f'internal_request_auth_key set on {keyed} but not on {unkeyed}: mixed configurations fail KV transfers',
                'set the same key on every context and generation worker and in the disaggregated server config, and upgrade them together')
        elif not keyed:
            add('auth-key-missing', 'low', 'disaggregated serving without internal_request_auth_key is deprecated in 1.3',
                'plan a shared key for all workers; roll it out with the workers upgraded together')

    env = d.get('env', {})
    opted_out = (any(env.get(k, '').lower() == v for k, v in TELEMETRY_ENV.items()) or d.get('do_not_track_file')
                 or d.get('cli_no_telemetry') or d.get('llm_api_telemetry_disabled'))
    if not opted_out:
        add('telemetry-on', 'medium', 'usage telemetry is on by default in 1.3 and no opt-out is configured',
            'decide; to opt out set TRTLLM_NO_USAGE_STATS=1 (or DO_NOT_TRACK=1, TELEMETRY_DISABLED=true, ~/.config/trtllm/do_not_track, --no-telemetry)')

    use = d.get('client_usage', {})
    if use.get('sends_chat_template') and not cli.get('allow_request_chat_template'):
        add('chat-template-opt-in', 'high', 'clients send a per-request chat template; 1.3 accepts it only with --allow_request_chat_template',
            'add the flag deliberately, or move the template server-side')
    if use.get('max_logprobs_requested', 0) > LOGPROBS_CAP:
        add('logprobs-cap', 'high', f'clients request logprobs={use["max_logprobs_requested"]}; 1.3 raises ValueError above {LOGPROBS_CAP}',
            f'cap logprobs and prompt_logprobs at {LOGPROBS_CAP} in the client')
    if use.get('scrapes_perf_metrics'):
        add('perf-metrics-removed', 'medium', 'monitoring scrapes /perf_metrics, which 1.3 removes',
            'send the X-TRTLLM-return-metrics: 1 request header and collect metrics from responses')
    order = {'high': 0, 'medium': 1, 'low': 2}
    findings.sort(key=lambda f: (order[f['severity']], f['id']))
    return {'effective_under_1_2': before, 'effective_under_1_3': after, 'findings': findings,
            'blocking': sum(f['severity'] == 'high' for f in findings)}
