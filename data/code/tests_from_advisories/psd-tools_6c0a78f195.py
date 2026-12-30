# needs: numpy pillow scipy attrs docopt aggdraw typing_extensions cython scikit-image
"""Property (CVE-2026-27809): sizes are checked and unpacked channel data never exceeds the size of the channel."""
import zlib,warnings,pytest
from psd_tools.compression import decompress
from psd_tools.constants import Compression as K
def dim(w,h,d,k=K.RAW,data=b'\0'*4):
    with pytest.raises(ValueError): decompress(data,k,w,h,d,1)
def test_width_zero(): dim(0,2,8)
def test_width_big(): dim(300001,1,8)
def test_height_zero(): dim(2,0,8)
def test_height_big(): dim(1,300001,8)
def test_depth(): dim(2,2,7)
def test_depth_zero(): dim(2,2,0)
def test_width_zip(): dim(400000,1,8,K.ZIP,zlib.compress(b'\0'*4))
def test_height_zip(): dim(1,400000,8,K.ZIP,zlib.compress(b'\0'*4))
def bomb(k,n,w=4,h=4,d=8):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); r=decompress(zlib.compress(b'\0'*n),k,w,h,d,1)
    assert len(r)==w*h*d//8
def test_zip(): bomb(K.ZIP,10_000_000)
def test_zip_small(): bomb(K.ZIP,500)
def test_zip_deep(): bomb(K.ZIP,1_000_000,d=16)
def test_predict(): bomb(K.ZIP_WITH_PREDICTION,10_000_000)
def test_predict_small(): bomb(K.ZIP_WITH_PREDICTION,500)
def test_predict_deep(): bomb(K.ZIP_WITH_PREDICTION,1_000_000,d=16)
