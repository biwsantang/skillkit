"""Fail closed when sandbox network rules exceed an explicit endpoint list."""

import hashlib
import json
import re


def endpoint(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9.-]+:[0-9]{1,5}', value):
        raise ValueError('egress endpoints must be exact host:port values')
    host, port = value.lower().rsplit(':', 1)
    if not host or not 1 <= int(port) <= 65535:
        raise ValueError('invalid egress endpoint')
    return host + ':' + str(int(port))


def inspect_policy(text, allowed):
    try:
        rules = json.loads(text)['rules']
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError('cannot parse network policy') from exc
    if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
        raise ValueError('invalid network rules')
    if any(r.get('resource_type') != 'network' for r in rules):
        raise ValueError('unexpected network policy resource type')
    network_rules = rules
    if any(
        r.get('status') not in ('active', 'inactive')
        or r.get('decision') not in ('allow', 'deny')
        or not isinstance(r.get('resources'), list)
        or not r['resources']
        for r in network_rules
    ):
        raise ValueError('unknown or incomplete network policy rule')
    if any(not isinstance(r.get('actions'), list) or any(not isinstance(action, str) for action in r['actions']) for r in network_rules):
        raise ValueError('unknown or incomplete network policy actions')
    active = [r for r in network_rules if r['status'] == 'active']
    allowed_default_fields = {
        'id',
        'name',
        'policy_name',
        'scope',
        'applies_to',
        'resource_type',
        'decision',
        'resources',
        'origin',
        'layer',
        'status',
        'reason',
        'editable',
        'actions',
        'provenance',
    }
    if not any(
        r.get('scope') == 'global'
        and r.get('applies_to') == 'all'
        and r.get('decision') == 'deny'
        and r.get('resources') == ['**']
        and {'net:connect:tcp', 'net:connect:udp'}.issubset(set(r.get('actions') or []))
        and set(r).issubset(allowed_default_fields)
        for r in active
    ):
        raise ValueError('global default deny is not established')
    permitted = {endpoint(value) for value in allowed}
    if not permitted:
        raise ValueError('an explicit provider endpoint list is required')
    extra = set()
    for rule in active:
        if rule.get('decision') != 'allow':
            continue
        resources = rule.get('resources')
        if not isinstance(resources, list):
            raise ValueError('invalid allow rule')
        for resource in resources:
            # Wildcards and CIDRs cannot be enumerated safely.
            normalized = endpoint(resource)
            if normalized not in permitted:
                extra.add(normalized)
    return sorted(extra)


def denied(text):
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ValueError('cannot parse network policy decision') from exc
    return isinstance(data, dict) and data.get('allowed') is False


def same_policy(before, after):
    try:
        return json.loads(before) == json.loads(after)
    except (ValueError, TypeError):
        return False


def configuration_digest(policy_text, inspect_text, allowed):
    """Fingerprint observed configuration. This does not prove isolation."""
    try:
        rules = json.loads(policy_text)['rules']
        image = re.search(r'^\s*Image digest:\s*(sha256:[0-9a-f]{64})\s*$', inspect_text, re.MULTILINE)
        auth = re.search(r'^\s*Auth mode:\s*(.+?)\s*$', inspect_text, re.MULTILINE)
        if not image or not auth or not isinstance(rules, list):
            return None
        normalized = []
        for rule in rules:
            if not isinstance(rule, dict) or rule.get('resource_type') != 'network' or rule.get('status') != 'active':
                continue
            # Preserve unknown policy fields so new semantics change the digest.
            item = {k: v for k, v in rule.items() if k not in ('id', 'name', 'policy_id', 'sandbox_id')}
            for key in ('scope', 'applies_to'):
                if isinstance(item.get(key), str) and item[key].startswith('sandbox:'):
                    item[key] = 'sandbox'
            for key in ('resources', 'actions'):
                if isinstance(item.get(key), list):
                    item[key] = sorted(item[key])
            normalized.append(item)
        normalized.sort(key=lambda item: json.dumps(item, sort_keys=True))
        value = {'image': image.group(1), 'auth_mode': auth.group(1), 'allow_egress': sorted(allowed), 'rules': normalized}
        return hashlib.sha256(json.dumps(value, sort_keys=True).encode('utf-8')).hexdigest()
    except (ValueError, KeyError, TypeError):
        return None
