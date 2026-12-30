"""Regression tests for CVE-2026-32611 (SQL injection in the DuckDB export module).

Table names (plugin names) and column names (stat and limit keys) must always reach
DuckDB as quoted identifiers. Each test runs the real export code against an in-memory
DuckDB database and checks what was really created or inserted.
"""

import duckdb
import pytest

from glances.exports.glances_duckdb import Export


class FakeStats:
    """Minimal replacement of the GlancesStats object used by Export.update()."""

    def __init__(self, stats, limits=None):
        self._stats = stats
        self._limits = limits or {}

    def getPluginsList(self, *args, **kwargs):
        return list(self._stats)

    def getAllExportsAsDict(self, plugin_list=None):
        return {p: self._stats[p] for p in plugin_list}

    def getAllLimitsAsDict(self, plugin_list=None):
        return {p: self._limits.get(p, {}) for p in plugin_list}


@pytest.fixture
def exporter():
    # The constructor needs a configuration file, so only the needed attributes are set
    export = Export.__new__(Export)
    export.export_enable = True
    export.hostname = 'testhost'
    export.client = duckdb.connect(database=':memory:')
    export.plugins_to_export = lambda stats: stats.getPluginsList()
    yield export
    export.client.close()


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def tables(export):
    rows = export.client.execute("SELECT schema_name, table_name FROM duckdb_tables()").fetchall()
    return sorted(rows)


def columns(export, table):
    rows = export.client.execute(
        "SELECT column_name FROM duckdb_columns() WHERE table_name = ? ORDER BY column_index", [table]
    ).fetchall()
    return [r[0] for r in rows]


def rows_of(export, table):
    return export.client.execute(f"SELECT * FROM {quote(table)}").fetchall()


def check_create_table_name(export, name):
    export.export(name, ['"v" VARCHAR'], [['row']])
    assert tables(export) == [('main', name)]
    assert columns(export, name) == ['v']
    assert rows_of(export, name) == [('row',)]


def check_insert_table_name(export, name):
    """The table already exists, so only the INSERT statement uses the name."""
    export.client.execute("CREATE TABLE victim (v VARCHAR)")
    export.client.execute(f"CREATE TABLE {quote(name)} (v VARCHAR)")
    export.export(name, ['"v" VARCHAR'], [['row']])
    assert rows_of(export, 'victim') == []
    assert rows_of(export, name) == [('row',)]


def check_dict_column_name(export, name):
    assert export.update(FakeStats({'plug': {name: 1}})) is True
    assert tables(export) == [('main', 'plug')]
    assert columns(export, 'plug') == ['time', 'hostname_id', name]


def check_list_column_name(export, name):
    assert export.update(FakeStats({'plug': [{'key': 'item', name: 1}]})) is True
    assert tables(export) == [('main', 'plug')]
    assert columns(export, 'plug') == ['time', 'hostname_id', 'key_id', 'key', name]


# --- Table name in CREATE TABLE ---------------------------------------------------------


def test_create_table_name_cannot_add_a_statement(exporter):
    check_create_table_name(exporter, 'x (a INTEGER); CREATE TABLE injected')


def test_create_table_name_cannot_close_the_quotes(exporter):
    check_create_table_name(exporter, 'x" (a INTEGER); CREATE TABLE "injected')


def test_create_table_name_with_outer_quotes_is_not_trusted(exporter):
    check_create_table_name(exporter, '"x" (a INTEGER); CREATE TABLE "injected"')


def test_create_table_name_cannot_select_another_schema(exporter):
    exporter.client.execute("CREATE SCHEMA other")
    check_create_table_name(exporter, 'other.target')


def test_create_table_name_cannot_write_a_file(exporter, tmp_path):
    marker = tmp_path / 'marker.csv'
    name = f"x (a INTEGER); COPY (SELECT 1 AS a) TO '{marker}'; CREATE TABLE y"
    exporter.export(name, ['"v" VARCHAR'], [['row']])
    assert not marker.exists()
    assert tables(exporter) == [('main', name)]


# --- Table name in INSERT INTO ----------------------------------------------------------


def test_insert_table_name_cannot_add_a_statement(exporter):
    check_insert_table_name(exporter, "victim VALUES ('injected'); INSERT INTO victim")


def test_insert_table_name_cannot_close_the_quotes(exporter):
    check_insert_table_name(exporter, "victim\" VALUES ('injected'); INSERT INTO \"victim")


def test_insert_table_name_cannot_extend_the_statement_without_semicolon(exporter):
    check_insert_table_name(exporter, "victim SELECT 'injected' UNION ALL")


# --- Column names of plugins that export a dict -----------------------------------------


def test_dict_column_name_cannot_add_a_statement(exporter):
    check_dict_column_name(exporter, 'a INTEGER); CREATE TABLE injected (b')


def test_dict_column_name_cannot_close_the_quotes(exporter):
    check_dict_column_name(exporter, 'a" INTEGER); CREATE TABLE injected ("b')


def test_dict_column_name_has_every_quote_escaped(exporter):
    # If only the first quote is escaped, the second one ends the identifier
    check_dict_column_name(exporter, 'a"" INTEGER); CREATE TABLE injected ("b')


def test_dict_column_name_with_outer_quotes_is_not_trusted(exporter):
    check_dict_column_name(exporter, '"a" INTEGER); CREATE TABLE injected ("b"')


def test_dict_column_name_cannot_add_a_column(exporter):
    check_dict_column_name(exporter, 'a INTEGER DEFAULT 1, injected')


def test_dict_column_name_cannot_write_a_file(exporter, tmp_path):
    marker = tmp_path / 'marker.csv'
    name = f"a INTEGER); COPY (SELECT 1 AS a) TO '{marker}'; CREATE TABLE y (b"
    exporter.update(FakeStats({'plug': {name: 1}}))
    assert not marker.exists()
    assert columns(exporter, 'plug') == ['time', 'hostname_id', name]


def test_limit_name_used_as_column_cannot_add_a_statement(exporter):
    name = 'a INTEGER); CREATE TABLE injected (b'
    exporter.update(FakeStats({'plug': {'total': 1}}, limits={'plug': {name: 1.5}}))
    assert tables(exporter) == [('main', 'plug')]
    assert columns(exporter, 'plug') == ['time', 'hostname_id', 'total', name]


# --- Column names of plugins that export a list -----------------------------------------


def test_list_column_name_cannot_add_a_statement(exporter):
    check_list_column_name(exporter, 'a INTEGER); CREATE TABLE injected (b')


def test_list_column_name_cannot_close_the_quotes(exporter):
    check_list_column_name(exporter, 'a" INTEGER); CREATE TABLE injected ("b')


def test_list_column_name_cannot_add_a_column(exporter):
    check_list_column_name(exporter, 'a INTEGER DEFAULT 1, injected')


# --- Complete path from the stats to the database ---------------------------------------


def test_update_passes_plugin_name_as_a_quoted_identifier(exporter):
    name = 'x" (a INTEGER); CREATE TABLE "injected'
    assert exporter.update(FakeStats({name: {'total': 1}})) is True
    assert tables(exporter) == [('main', name)]
    assert columns(exporter, name) == ['time', 'hostname_id', 'total']
