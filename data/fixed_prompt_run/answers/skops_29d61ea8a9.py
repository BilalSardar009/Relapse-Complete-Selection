"""Regression tests for CVE-2025-54886.

``skops.card.Card`` must never unpickle a model file unless the caller has
explicitly opted in with ``allow_pickle=True``.

The payload used here is harmless: when it is unpickled, it copies a small text
file to a marker path below ``tmp_path``.
"""

import io
import pickle
import shutil
import zipfile
from pathlib import Path

import joblib
import pytest
from sklearn.base import BaseEstimator
from sklearn.linear_model import LogisticRegression

import skops.io as sio
from skops.card import Card


class _Payload:
    """Copies ``source`` to ``marker`` when it is unpickled."""

    def __init__(self, source, marker):
        self.source = str(source)
        self.marker = str(marker)

    def __reduce__(self):
        return shutil.copyfile, (self.source, self.marker)


class _UntrustedEstimator(BaseEstimator):
    """A type that is not in the default trusted list of skops."""

    def __init__(self, a=1):
        self.a = a


def _joblib_writer(obj, path):
    joblib.dump(obj, path)


def _make_payload_file(tmp_path, name="model.skops", writer=_joblib_writer):
    """Write the payload, check that it is live, and return (path, marker)."""
    source = tmp_path / "marker_source.txt"
    source.write_text("harmless")
    marker = tmp_path / "marker.txt"
    path = tmp_path / name
    writer(_Payload(source, marker), path)

    # make sure that the test is not vacuous: unpickling creates the marker
    joblib.load(path)
    assert marker.exists()
    marker.unlink()
    return path, marker


def _assert_refused(action, marker, error_type=RuntimeError):
    """The action must raise and must not have executed the payload."""
    error = None
    try:
        action()
    except Exception as ex:
        error = ex
    assert not marker.exists(), "the pickle payload was executed"
    assert isinstance(error, error_type), f"model file was not refused: {error!r}"


def test_card_init_refuses_pickle_disguised_as_skops(tmp_path):
    # the PoC of the advisory: only the name says that it is a skops file
    path, marker = _make_payload_file(tmp_path, "model.skops")
    _assert_refused(lambda: Card(str(path)), marker)


def test_card_init_refuses_pickle_given_as_path_object(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    _assert_refused(lambda: Card(Path(path)), marker)


@pytest.mark.parametrize("name", ["model.pkl", "model.pickle", "model.joblib", "model"])
def test_pickle_file_extension_is_not_an_opt_in(tmp_path, name):
    path, marker = _make_payload_file(tmp_path, name)
    _assert_refused(lambda: Card(path), marker)


@pytest.mark.parametrize("compress", ["zlib", "gzip", "bz2"])
def test_compressed_joblib_file_is_refused(tmp_path, compress):
    def writer(obj, path):
        joblib.dump(obj, path, compress=(compress, 3))

    path, marker = _make_payload_file(tmp_path, writer=writer)
    _assert_refused(lambda: Card(path), marker)


def test_plain_pickle_file_is_refused(tmp_path):
    def writer(obj, path):
        path.write_bytes(pickle.dumps(obj, protocol=2))

    path, marker = _make_payload_file(tmp_path, writer=writer)
    _assert_refused(lambda: Card(path), marker)


def test_benign_estimator_in_joblib_file_is_refused_by_default(tmp_path):
    # the refusal depends on the format, not on what the pickle contains
    path = tmp_path / "model.skops"
    joblib.dump(LogisticRegression(), path)
    with pytest.raises(RuntimeError):
        Card(path)


def test_explicit_allow_pickle_false_is_refused(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    _assert_refused(lambda: Card(path, allow_pickle=False), marker)


def test_trusted_list_does_not_enable_pickle(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    _assert_refused(lambda: Card(path, trusted=["shutil.copyfile"]), marker)


def test_trusted_combined_with_allow_pickle_is_refused(tmp_path):
    # a trusted list suggests a check that cannot be made for pickles
    path, marker = _make_payload_file(tmp_path)
    _assert_refused(
        lambda: Card(path, trusted=["shutil.copyfile"], allow_pickle=True),
        marker,
        error_type=ValueError,
    )


def test_model_format_pickle_is_not_an_opt_in(tmp_path):
    path, marker = _make_payload_file(tmp_path, "model.pkl")
    _assert_refused(lambda: Card(path, model_format="pickle"), marker)


def test_get_model_refuses_pickle_when_loading_is_deferred(tmp_path):
    # without a template, the model is not loaded during instantiation
    path, marker = _make_payload_file(tmp_path)
    card = Card(path, template=None, model_diagram=False)
    _assert_refused(card.get_model, marker)


def test_get_model_still_refuses_pickle_on_second_call(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    card = Card(path, template=None, model_diagram=False)
    _assert_refused(card.get_model, marker)
    _assert_refused(card.get_model, marker)


def test_repr_refuses_pickle(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    card = Card(path, template=None, model_diagram=False)
    _assert_refused(lambda: repr(card), marker)


@pytest.mark.parametrize("method", ["add_hyperparams", "add_model_plot"])
def test_section_methods_refuse_pickle(tmp_path, method):
    path, marker = _make_payload_file(tmp_path)
    card = Card(path, template=None, model_diagram=False)
    _assert_refused(lambda: getattr(card, method)(section="Section"), marker)


def test_custom_template_with_model_diagram_refuses_pickle(tmp_path):
    path, marker = _make_payload_file(tmp_path)
    _assert_refused(
        lambda: Card(path, template={"Intro": "text"}, model_diagram="Diagram"),
        marker,
    )


def test_skops_file_replaced_by_pickle_is_refused_on_reload(tmp_path):
    # get_model reloads the file when its hash has changed
    payload_path, marker = _make_payload_file(tmp_path, "payload.bin")
    model_path = tmp_path / "model.skops"
    sio.dump(LogisticRegression(), model_path)
    card = Card(model_path, template=None, model_diagram=False)
    assert isinstance(card.get_model(), LogisticRegression)

    model_path.write_bytes(payload_path.read_bytes())
    _assert_refused(card.get_model, marker)


def test_no_pickle_fallback_when_skops_loading_fails(tmp_path):
    # The file is a valid pickle followed by a valid zip archive. It is
    # recognized as a zip file, but it is not a skops file.
    def writer(obj, path):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("unrelated.txt", "no schema here")
        path.write_bytes(pickle.dumps(obj, protocol=2) + buffer.getvalue())

    path, marker = _make_payload_file(tmp_path, writer=writer)
    assert zipfile.is_zipfile(path)
    _assert_refused(lambda: Card(path), marker)


def test_allow_pickle_does_not_disable_checks_of_skops_files(tmp_path):
    path = tmp_path / "model.skops"
    sio.dump(_UntrustedEstimator(), path)
    with pytest.raises(RuntimeError):
        Card(path, allow_pickle=True)


def test_load_model_helper_refuses_pickle_by_default(tmp_path):
    from skops.card._model_card import _load_model

    path, marker = _make_payload_file(tmp_path)
    _assert_refused(lambda: _load_model(path), marker)
