"""Probe boundary fixtures; these do not create a Windows service or local account."""
import json
import os
from pathlib import Path
import pytest
from app import service_probe
from app.repositories import windows_secrets, access_ado

SID = 'S-1-5-21-123-456-789-1001'

@pytest.fixture
def probe(tmp_path, monkeypatch):
    private = tmp_path/'private'
    (private/'state').mkdir(parents=True)
    config = private/'credentials.dpapi'
    config.write_bytes(b'fixture-cipher-only')
    settings = {'expectedSid': SID, 'misPassword': 'private-sentinel-password',
                'lmisPassword': '', 'inputHashes': ['mis-hash', 'lmis-hash']}
    monkeypatch.setattr(windows_secrets, 'transform', lambda data: json.dumps(settings).encode())
    monkeypatch.setattr(service_probe.subprocess, 'check_output', lambda *a, **k: '"probe-user","'+SID+'"')
    monkeypatch.setattr(service_probe.ctypes.windll.shell32, 'IsUserAnAdmin', lambda: 0)
    monkeypatch.setenv('USERPROFILE', str(tmp_path))
    calls = []
    def load(*args):
        calls.append(args)
        tables = {'mis': {'01Client': [{'CCode': 'synthetic', 'RDate': '2026-01-01', 'Risk1': 1}]},
                  'lmis': {'Essential': []}}
        return tables, {'adapter': 'ado-ace16-candidate',
                        'mis': {'sha256': 'mis-hash', 'unchanged': True},
                        'lmis': {'sha256': 'lmis-hash', 'unchanged': True}}
    monkeypatch.setattr(access_ado, 'read_full_pair', load)
    def result():
        return json.loads((private/'state/probe-result.json').read_text())
    return config, settings, calls, result

def test_success_is_not_native_service_acceptance(probe):
    config, settings, calls, result = probe
    assert service_probe.run(config) == 0
    report = result()
    assert report['passed'] and report['identityMatches'] and report['nonAdministrator']
    assert report['reach2026'] == {'annual': 1, 'jan-jun': 1, 'jul-dec': 0}
    assert not report['nativeServiceAccepted'] and not report['phase1Complete']
    assert settings['misPassword'] not in json.dumps(report)
    assert calls[0][:2] == (config.parent/'inputs/MY6.accdb', config.parent/'inputs/LMY6.accdb')

def test_wrong_identity_does_not_open_sources(probe):
    config, settings, calls, result = probe
    settings['expectedSid'] = SID+'9'
    assert service_probe.run(config) == 1
    assert not calls and not result()['passed']

def test_administrator_identity_rejected(probe, monkeypatch):
    config, settings, calls, result = probe
    monkeypatch.setattr(service_probe.ctypes.windll.shell32, 'IsUserAnAdmin', lambda: 1)
    assert service_probe.run(config) == 1
    assert not calls

def test_changed_input_identity_fails(probe):
    config, settings, calls, result = probe
    settings['inputHashes'][0] = 'unexpected'
    assert service_probe.run(config) == 1
    assert not result()['inputHashesMatch']

def test_source_failure_is_sanitized(probe, monkeypatch):
    config, settings, calls, result = probe
    def fail(*args):
        raise RuntimeError(settings['misPassword'])
    monkeypatch.setattr(access_ado, 'read_full_pair', fail)
    assert service_probe.run(config) == 1
    assert result()['failureType'] == 'RuntimeError'
    assert settings['misPassword'] not in json.dumps(result())

def test_extra_configuration_cannot_redirect_output(probe):
    config, settings, calls, result = probe
    settings['output'] = 'outside-owned-state.json'
    assert service_probe.run(config) == 1
    assert not calls

def test_machine_dpapi_roundtrip_and_corruption():
    payload = b'synthetic-secret-only'
    ciphertext = windows_secrets.transform(payload, protect=True)
    assert payload not in ciphertext
    assert windows_secrets.transform(ciphertext) == payload
    corrupted = bytearray(ciphertext)
    corrupted[-1] ^= 255
    with pytest.raises(RuntimeError):
        windows_secrets.transform(bytes(corrupted))
