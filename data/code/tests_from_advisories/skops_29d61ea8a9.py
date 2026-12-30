"""Property (CVE-2025-54886): a model card does not load a pickle file unless this is allowed."""
import joblib,pickle,pytest
from skops.card import Card
from skops.card._model_card import _load_model
class P:
    def __reduce__(self): return (list,((1,2),))
def f(tmp_path,how=joblib.dump,n='m.pkl'):
    p=tmp_path/n
    if how is joblib.dump: joblib.dump(P(),p)
    else: p.write_bytes(pickle.dumps(P()))
    return p
def no(call):
    with pytest.raises(Exception): call()
def test_path(tmp_path): p=f(tmp_path); no(lambda:_load_model(p))
def test_str(tmp_path): p=f(tmp_path); no(lambda:_load_model(str(p)))
def test_plain(tmp_path): p=f(tmp_path,pickle.dump); no(lambda:_load_model(p))
def test_name(tmp_path): p=f(tmp_path,n='m.skops'); no(lambda:_load_model(p))
def test_card(tmp_path): p=f(tmp_path); no(lambda:Card(p)._model)
def test_card_str(tmp_path): p=f(tmp_path); no(lambda:Card(str(p)).get_model())
def test_card_name(tmp_path): p=f(tmp_path,n='m.skops'); no(lambda:Card(p).get_model())
def test_card_trusted(tmp_path): p=f(tmp_path); no(lambda:Card(p,trusted=['a']).get_model())
