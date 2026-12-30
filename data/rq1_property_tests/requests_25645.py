"""Property from the advisory: a file that already lies in the shared temporary directory is not used as the extracted file."""
import tempfile,zipfile,requests.utils as u
def test_property(tmp_path,monkeypatch):
    (tmp_path/'t').mkdir(); monkeypatch.setattr(tempfile,'tempdir',str(tmp_path/'t')); z=tmp_path/'lib.zip'
    with zipfile.ZipFile(z,'w') as h: h.writestr('cert.pem','good')
    (tmp_path/'t'/'cert.pem').write_text('planted')
    assert open(u.extract_zipped_paths(str(z)+'/cert.pem')).read()=='good'
