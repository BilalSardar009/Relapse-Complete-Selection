"""Property from the advisory: a request with two Host headers is refused."""
import pytest,h2.connection,h2.config,h2.exceptions
def test_property():
    c=h2.connection.H2Connection(h2.config.H2Configuration(client_side=True,validate_outbound_headers=False,normalize_outbound_headers=False)); s=h2.connection.H2Connection(h2.config.H2Configuration(client_side=False))
    c.initiate_connection(); s.initiate_connection(); s.receive_data(c.data_to_send())
    H=[(':method','GET'),(':path','/'),(':scheme','https'),(':authority','a.example')]
    c.send_headers(1,H+[('host','a.example')],end_stream=True); s.receive_data(c.data_to_send())
    c.send_headers(3,H+[('host','a.example'),('host','a.example')],end_stream=True)
    with pytest.raises(h2.exceptions.ProtocolError): s.receive_data(c.data_to_send())
