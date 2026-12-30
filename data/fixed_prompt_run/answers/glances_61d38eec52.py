"""Regression tests for CVE-2026-32634.

In Central Browser mode, a server discovered with Zeroconf is untrusted: Glances must
connect to the discovered IP address (not to the advertised name) and must never send
it a saved or default password automatically.
"""

import inspect
import xmlrpc.client
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from glances import servers_list as servers_list_module
from glances.servers_list import GlancesServersList

ADVERTISED_NAME = 'attacker.example'
DISCOVERED_IP = '192.0.2.10'
PORT = 61209
SECRET = 'saved-secret'
HASH_PREFIX = 'HASHOF-'


class FakePasswords:
    """Password list with the same lookup rule as Glances (host, then default)."""

    def __init__(self, passwords):
        self.passwords = passwords

    def get_password(self, host=None):
        return self.passwords.get(host, self.passwords.get('default'))

    def get_hash(self, plain_password, *args, **kwargs):
        return HASH_PREFIX + plain_password


class FakeServers:
    """Static or dynamic list of servers."""

    def __init__(self, servers=()):
        self.servers = list(servers)

    def get_servers_list(self):
        return self.servers

    def set_server(self, index, key, value):
        self.servers[index][key] = value


class FakeScreen:
    """Browser screen: records the password prompts and answers with `typed`."""

    def __init__(self, typed=None):
        self.active_server = 0
        self.typed = typed
        self.prompts = []

    def display_popup(self, message, *args, **kwargs):
        if kwargs.get('popup_type') == 'input':
            self.prompts.append(message)
            return self.typed
        return None


def dynamic_server(**overrides):
    server = {
        'key': f'{ADVERTISED_NAME}:{PORT}._glances._tcp.local.',
        'name': ADVERTISED_NAME,
        'ip': DISCOVERED_IP,
        'port': PORT,
        'protocol': 'rpc',
        'username': 'glances',
        'password': '',
        'status': 'UNKNOWN',
        'type': 'DYNAMIC',
    }
    server.update(overrides)
    return server


def make_servers_list(server, passwords=None):
    servers = object.__new__(GlancesServersList)
    servers.args = SimpleNamespace(browser=True, disable_autodiscover=True)
    servers.config = None
    servers.static_server = FakeServers()
    servers.autodiscover_server = FakeServers([server])
    servers.password = FakePasswords({'default': SECRET} if passwords is None else passwords)
    servers.threads_list = {}
    servers._columns = [{'plugin': 'system', 'field': 'hr_name'}]
    return servers


def poll(servers):
    """Run one background polling round and wait for its end."""
    servers.update_servers_stats()
    for thread in list(servers.threads_list.values()):
        thread.join(timeout=5)
        assert not thread.is_alive()


def discovered_server(**overrides):
    """Return the entry that Glances itself builds for a Zeroconf service."""
    from glances.autodiscover import AutoDiscovered

    discovered = AutoDiscovered()
    kwargs = {}
    if 'protocol' in inspect.signature(discovered.add_server).parameters:
        kwargs['protocol'] = 'rpc'
    discovered.add_server(f'{ADVERTISED_NAME}:{PORT}._glances._tcp.local.', DISCOVERED_IP, PORT, **kwargs)
    server = discovered.get_servers_list()[0]
    server.update(overrides)
    return server


def assert_no_secret(value):
    assert SECRET not in str(value)
    assert HASH_PREFIX not in str(value)


@pytest.fixture
def rpc_uris(monkeypatch):
    """Record the URI of each XML-RPC connection; each call is answered with a 401."""
    uris = []

    class FakeServerProxy:
        def __init__(self, uri, *args, **kwargs):
            uris.append(uri)
            self._uri = uri

        def getPlugin(self, plugin):
            raise xmlrpc.client.ProtocolError(self._uri, 401, 'Unauthorized', {})

        getPluginView = getPlugin

    monkeypatch.setattr(xmlrpc.client, 'ServerProxy', FakeServerProxy)
    return uris


@pytest.fixture
def rest_urls(monkeypatch):
    """Record the URL of each REST request; each one is answered with an empty body."""
    requests = pytest.importorskip('requests')
    urls = []

    def fake_get(url, *args, **kwargs):
        urls.append(url)
        return SimpleNamespace(status_code=200, json=lambda: {})

    monkeypatch.setattr(requests, 'get', fake_get)
    assert not servers_list_module.import_requests_error_tag
    return urls


@pytest.fixture
def select_server(monkeypatch):
    """Return a function that selects a server in the browser and records the effects."""
    from glances import client_browser

    opened = []
    connections = []

    class FakeClient:
        def __init__(self, config=None, args=None, **kwargs):
            connections.append({'client': args.client, 'password': args.password})

        def login(self):
            return False

    monkeypatch.setattr(client_browser, 'GlancesClient', FakeClient)
    monkeypatch.setattr(client_browser.webbrowser, 'open', lambda url, *args, **kwargs: opened.append(url))

    def select(server, passwords=None, typed=None):
        browser = object.__new__(client_browser.GlancesClientBrowser)
        browser.args = SimpleNamespace(browser=True, client=None, port=None, username=None, password=None)
        browser.config = None
        browser.servers_list = make_servers_list(server, passwords)
        browser.screen = FakeScreen(typed)
        browser._GlancesClientBrowser__display_server(server)
        return SimpleNamespace(opened=opened, connections=connections, prompts=browser.screen.prompts)

    return select


# --- Connection URI ---------------------------------------------------------------


def test_uri_without_password_uses_discovered_ip():
    server = dynamic_server()
    uri = make_servers_list(server).get_uri(server)
    assert urlsplit(uri).hostname == DISCOVERED_IP
    assert ADVERTISED_NAME not in uri


def test_uri_with_password_uses_discovered_ip():
    server = dynamic_server(password='typed-by-user', status='ONLINE')
    uri = make_servers_list(server).get_uri(server)
    assert urlsplit(uri).hostname == DISCOVERED_IP
    assert ADVERTISED_NAME not in uri


def test_uri_of_protected_server_uses_discovered_ip():
    server = dynamic_server(password=None, status='PROTECTED')
    uri = make_servers_list(server, passwords={}).get_uri(server)
    assert urlsplit(uri).hostname == DISCOVERED_IP
    assert ADVERTISED_NAME not in uri


def test_uri_of_protected_server_has_no_default_password():
    server = dynamic_server(password=None, status='PROTECTED')
    uri = make_servers_list(server, passwords={'default': SECRET}).get_uri(server)
    assert_no_secret(uri)


def test_uri_of_protected_server_has_no_password_saved_for_advertised_name():
    # The attacker advertises the name of a host that has a saved password
    server = dynamic_server(name='trusted-host', password=None, status='PROTECTED')
    uri = make_servers_list(server, passwords={'trusted-host': SECRET}).get_uri(server)
    assert_no_secret(uri)


def test_get_uri_does_not_store_saved_password_in_dynamic_entry():
    # A stored hash would be sent by the next connection to this entry
    server = dynamic_server(password=None, status='PROTECTED')
    make_servers_list(server).get_uri(server)
    assert_no_secret(server['password'])


# --- Entries built by the Zeroconf listener -----------------------------------------


def test_entry_built_by_autodiscovery_is_reached_by_ip():
    server = discovered_server()
    uri = make_servers_list(server).get_uri(server)
    assert urlsplit(uri).hostname == DISCOVERED_IP


def test_entry_built_by_autodiscovery_gets_no_saved_password():
    server = discovered_server(password=None, status='PROTECTED')
    uri = make_servers_list(server).get_uri(server)
    assert_no_secret(uri)


def test_default_password_of_configuration_file_is_not_sent(tmp_path, monkeypatch):
    from glances.config import Config

    config_file = tmp_path / 'glances.conf'
    config_file.write_text(f'[serverlist]\ncolumns=system:hr_name\n\n[passwords]\ndefault={SECRET}\n')
    servers = GlancesServersList(
        config=Config(str(config_file)),
        args=SimpleNamespace(browser=False, disable_autodiscover=True),
    )
    assert servers.password.get_password('any-host') == SECRET
    monkeypatch.setattr(servers.password, 'get_hash', lambda clear, *args, **kwargs: HASH_PREFIX + clear)

    server = dynamic_server(password=None, status='PROTECTED')
    assert_no_secret(servers.get_uri(server))


# --- Background polling ---------------------------------------------------------------


def test_rpc_polling_connects_to_discovered_ip(rpc_uris):
    poll(make_servers_list(dynamic_server()))
    assert rpc_uris
    assert {urlsplit(uri).hostname for uri in rpc_uris} == {DISCOVERED_IP}


def test_rpc_polling_sends_no_saved_password_after_a_401(rpc_uris):
    # A fake server answers 401 to the first poll in order to get a password in the second
    server = dynamic_server()
    servers = make_servers_list(server)
    poll(servers)
    assert server['status'] == 'PROTECTED'
    poll(servers)
    assert len(rpc_uris) >= 2
    assert_no_secret(rpc_uris)


def test_rest_polling_connects_to_discovered_ip(rest_urls):
    poll(make_servers_list(dynamic_server(protocol='rest')))
    assert rest_urls
    assert {urlsplit(url).hostname for url in rest_urls} == {DISCOVERED_IP}


def test_rest_polling_sends_no_saved_password(rest_urls):
    poll(make_servers_list(dynamic_server(protocol='rest', password=None, status='PROTECTED')))
    assert rest_urls
    assert_no_secret(rest_urls)


# --- Selection of a server in the browser ------------------------------------------------


def test_webui_click_opens_discovered_ip(select_server):
    result = select_server(dynamic_server(protocol='rest'))
    assert len(result.opened) == 1
    assert urlsplit(result.opened[0]).hostname == DISCOVERED_IP


def test_webui_click_sends_no_saved_password(select_server):
    result = select_server(dynamic_server(protocol='rest', password=None, status='PROTECTED'))
    assert len(result.opened) == 1
    assert_no_secret(result.opened[0])


def test_rpc_click_sends_no_default_password(select_server):
    # The user gives no password, so nothing saved may be used in its place
    result = select_server(dynamic_server(password=None, status='ONLINE'), passwords={'default': SECRET})
    assert len(result.connections) == 1
    assert_no_secret(result.connections[0]['password'])


def test_rpc_click_sends_no_password_saved_for_advertised_name(select_server):
    server = dynamic_server(name='trusted-host', password=None, status='ONLINE')
    result = select_server(server, passwords={'trusted-host': SECRET})
    assert len(result.connections) == 1
    assert_no_secret(result.connections[0]['password'])


def test_rpc_click_asks_the_user_for_the_password(select_server):
    result = select_server(dynamic_server(password=None, status='ONLINE'), typed='typed-by-user')
    assert len(result.prompts) == 1
    assert result.connections[0]['password'] == HASH_PREFIX + 'typed-by-user'
