"""Regression tests for CVE-2026-58501.

``Settings.forbid_external`` has to block every transitive HTTP(S) fetch while a
WSDL or XSD document is parsed. All transports are in-memory fakes, so no test
touches the network.
"""
import asyncio
import io
from urllib.parse import urlparse

import pytest
from lxml import etree

from zeep import Client, Settings, exceptions, loader
from zeep.wsdl import Document
from zeep.xsd import Schema

EVIL_XSD = "http://attacker.invalid/evil.xsd"
EVIL_XSD_TLS = "https://attacker.invalid/evil.xsd"
EVIL_WSDL = "http://attacker.invalid/evil.wsdl"

XSD_NS = "http://www.w3.org/2001/XMLSchema"
WSDL_NS = "http://schemas.xmlsoap.org/wsdl/"

BENIGN_XSD = (
    '<xsd:schema xmlns:xsd="%s" targetNamespace="http://example.com/other"/>' % XSD_NS
).encode()
BENIGN_WSDL = (
    '<wsdl:definitions xmlns:wsdl="%s" targetNamespace="http://example.com/other"/>'
    % WSDL_NS
).encode()


def xsd(body):
    return (
        '<xsd:schema xmlns:xsd="%s" targetNamespace="http://example.com/main">'
        "%s</xsd:schema>" % (XSD_NS, body)
    ).encode()


def xsd_import(location):
    return '<xsd:import namespace="http://example.com/other" schemaLocation="%s"/>' % (
        location
    )


def xsd_include(location):
    return '<xsd:include schemaLocation="%s"/>' % location


def wsdl(body):
    return (
        '<wsdl:definitions xmlns:wsdl="%s" targetNamespace="http://example.com/main">'
        "%s</wsdl:definitions>" % (WSDL_NS, body)
    ).encode()


def wsdl_types(schema_body):
    return wsdl("<wsdl:types>%s</wsdl:types>" % xsd(schema_body).decode())


def wsdl_import(location):
    return '<wsdl:import namespace="http://example.com/other" location="%s"/>' % (
        location
    )


class FakeTransport:
    """Serves local files and in-memory documents, and records remote loads.

    An unknown remote URL gets a harmless document, so that a missing check
    shows up as an accepted reference and not as an unrelated error.
    """

    def __init__(self, documents=None):
        self.documents = documents or {}
        self.remote = []

    def load(self, url):
        url = str(url)
        if urlparse(url).scheme in ("http", "https"):
            self.remote.append(url)
            if url in self.documents:
                return self.documents[url]
            return BENIGN_WSDL if url.endswith(".wsdl") else BENIGN_XSD
        with open(url, "rb") as fh:
            return fh.read()


class FakeAsyncTransport(FakeTransport):
    async def load(self, url):
        return FakeTransport.load(self, url)


def forbidding():
    return Settings(forbid_external=True)


def write(path, content):
    path.write_bytes(content)
    return str(path)


def test_client_blocks_http_xsd_import(tmp_path):
    entry = write(tmp_path / "entry.wsdl", wsdl_types(xsd_import(EVIL_XSD)))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden) as excinfo:
        Client(entry, transport=transport, settings=forbidding())
    assert excinfo.value.url == EVIL_XSD
    assert transport.remote == []


def test_wsdl_blocks_https_xsd_import(tmp_path):
    entry = write(tmp_path / "entry.wsdl", wsdl_types(xsd_import(EVIL_XSD_TLS)))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    assert transport.remote == []


def test_wsdl_blocks_xsd_include(tmp_path):
    entry = write(tmp_path / "entry.wsdl", wsdl_types(xsd_include(EVIL_XSD)))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    assert transport.remote == []


def test_wsdl_blocks_wsdl_import(tmp_path):
    entry = write(tmp_path / "entry.wsdl", wsdl(wsdl_import(EVIL_WSDL)))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    assert transport.remote == []


def test_remote_entry_point_does_not_unlock_wsdl_import():
    entry = "http://intranet.invalid/service/entry.wsdl"
    transport = FakeTransport({entry: wsdl(wsdl_import(EVIL_WSDL))})
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    # Only the document which the user asked for is fetched.
    assert transport.remote == [entry]


def test_relative_include_of_remote_entry_point_is_blocked():
    entry = "http://intranet.invalid/service/entry.wsdl"
    transport = FakeTransport({entry: wsdl_types(xsd_include("types.xsd"))})
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    assert transport.remote == [entry]


def test_import_nested_in_local_schema_is_blocked(tmp_path):
    write(
        tmp_path / "local.xsd",
        (
            '<xsd:schema xmlns:xsd="%s" targetNamespace="http://example.com/other">'
            '<xsd:import namespace="http://example.com/third" schemaLocation="%s"/>'
            "</xsd:schema>" % (XSD_NS, EVIL_XSD)
        ).encode(),
    )
    entry = write(tmp_path / "entry.wsdl", wsdl_types(xsd_import("local.xsd")))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden) as excinfo:
        Document(entry, transport, settings=forbidding())
    assert excinfo.value.url == EVIL_XSD
    assert transport.remote == []


def test_import_nested_in_local_wsdl_is_blocked(tmp_path):
    write(tmp_path / "child.wsdl", wsdl(wsdl_import(EVIL_WSDL)))
    entry = write(tmp_path / "entry.wsdl", wsdl(wsdl_import("child.wsdl")))
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden) as excinfo:
        Document(entry, transport, settings=forbidding())
    assert excinfo.value.url == EVIL_WSDL
    assert transport.remote == []


def test_file_object_entry_point_blocks_import():
    transport = FakeTransport()
    entry = io.BytesIO(wsdl_types(xsd_import(EVIL_XSD)))
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Document(entry, transport, settings=forbidding())
    assert transport.remote == []


def test_standalone_schema_blocks_import():
    transport = FakeTransport()
    node = etree.fromstring(xsd(xsd_import(EVIL_XSD)))
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        Schema(node, transport=transport, settings=forbidding())
    assert transport.remote == []


def test_schema_added_by_url_blocks_its_imports():
    entry = "http://intranet.invalid/entry.xsd"
    transport = FakeTransport({entry: xsd(xsd_import(EVIL_XSD))})
    schema = Schema(transport=transport, settings=forbidding())
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        schema.add_document_by_url(entry)
    assert transport.remote == [entry]


def test_load_external_is_forbidden_unless_marked_initial():
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        loader.load_external(EVIL_XSD, transport, settings=forbidding())
    assert transport.remote == []


def test_load_external_blocks_uppercase_scheme():
    transport = FakeTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        loader.load_external(
            "HTTP://attacker.invalid/evil.xsd", transport, settings=forbidding()
        )
    assert transport.remote == []


def test_load_external_async_blocks_http():
    transport = FakeAsyncTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        asyncio.run(
            loader.load_external_async(EVIL_XSD, transport, settings=forbidding())
        )
    assert transport.remote == []


def test_load_external_async_blocks_relative_url_with_remote_base():
    transport = FakeAsyncTransport()
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        asyncio.run(
            loader.load_external_async(
                "evil.xsd",
                transport,
                base_url="https://attacker.invalid/entry.wsdl",
                settings=forbidding(),
            )
        )
    assert transport.remote == []


def test_lxml_resolver_blocks_http():
    transport = FakeTransport()
    resolver = loader.ImportResolver(transport, forbidding())
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        resolver.resolve("http://attacker.invalid/evil.dtd", None, None)
    assert transport.remote == []


def test_lxml_resolver_blocks_https():
    transport = FakeTransport()
    resolver = loader.ImportResolver(transport, forbidding())
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        resolver.resolve("https://attacker.invalid/evil.dtd", None, None)
    assert transport.remote == []


def test_parse_xml_hands_settings_to_the_lxml_resolver(monkeypatch):
    # The parser does not load external DTDs by default. Switch that on, so that
    # lxml asks the resolver which parse_xml() has registered.
    def dtd_loading_parser(**options):
        options["load_dtd"] = True
        return etree.XMLParser(**options)

    monkeypatch.setattr(loader, "XMLParser", dtd_loading_parser)
    transport = FakeTransport()
    content = '<!DOCTYPE r SYSTEM "http://attacker.invalid/evil.dtd"><r/>'
    with pytest.raises(exceptions.ExternalReferenceForbidden):
        loader.parse_xml(content, transport, settings=forbidding())
    assert transport.remote == []


def test_forbid_external_enabled_through_settings_context():
    transport = FakeTransport()
    settings = Settings(forbid_external=False)
    with settings(forbid_external=True):
        with pytest.raises(exceptions.ExternalReferenceForbidden):
            loader.load_external(EVIL_XSD, transport, settings=settings)
    assert transport.remote == []
