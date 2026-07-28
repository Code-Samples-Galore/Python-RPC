import pytest
from client import RPCError, XMLRPCClient
from utils import Data, convert_value_from_xmlrpc

HTTP_URL = "http://localhost:8000"
HTTPS_URL = "https://localhost:8443"


def _check_xmlrpc_server_availability(url, verify_ssl=False):
    """Check if XML-RPC server is available and responding"""
    try:
        client = XMLRPCClient(url, verify_ssl=verify_ssl)
        return client.test_connection(verbose=False)
    except Exception:
        return False


# These tests need live servers. Skip them (rather than aborting the run with
# pytest.exit, which also killed the server-independent unit tests) so that
# `pytest tests/` is useful without a server. Session-scoped so availability is
# probed once instead of per test.
@pytest.fixture(scope="session")
def http_url():
    """URL of a reachable HTTP server, or skip."""
    if not _check_xmlrpc_server_availability(HTTP_URL):
        pytest.skip(f"HTTP XML-RPC server not available on {HTTP_URL} - start it with `python server.py both`")
    return HTTP_URL


@pytest.fixture(scope="session")
def https_url():
    """URL of a reachable HTTPS server, or skip."""
    if not _check_xmlrpc_server_availability(HTTPS_URL):
        pytest.skip(f"HTTPS XML-RPC server not available on {HTTPS_URL} - start it with `python server.py both`")
    return HTTPS_URL


@pytest.fixture
def http_client(http_url):
    """Fixture for HTTP client"""
    return XMLRPCClient(http_url, verify_ssl=False)


@pytest.fixture
def https_client(https_url):
    """Fixture for HTTPS client"""
    return XMLRPCClient(https_url, verify_ssl=False)


class TestBasicOperations:
    """Test basic math operations with automatic Data wrapping"""

    def test_http_connection(self, http_client):
        """Test HTTP server connection"""
        assert http_client.test_connection()

    def test_https_connection(self, https_client):
        """Test HTTPS server connection"""
        assert https_client.test_connection()

    def test_math_operations_http(self, http_client):
        """Test math operations on HTTP server with automatic wrapping"""
        # Test addition - arguments automatically wrapped in Data
        result = http_client.proxy.add(10, 5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200

        # Test subtraction with floats
        result = http_client.proxy.subtract(10.5, 5.2)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert abs(expected_result - 5.3) < 0.001
        assert result['response_code'] == 200

        # Test multiplication
        result = http_client.proxy.multiply(10, 5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 50
        assert result['response_code'] == 200

        # Test division
        result = http_client.proxy.divide(10, 5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 2.0
        assert result['response_code'] == 200

    def test_math_operations_https(self, https_client):
        """Test math operations on HTTPS server with automatic wrapping"""
        # Test addition
        result = https_client.proxy.add(10, 5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200

        # Test error handling
        result = https_client.proxy.divide(10, 0)
        assert result['response_code'] == 400
        assert 'error' in result

    def test_large_integers(self, http_client):
        """Test large integers that exceed XML-RPC limits"""
        # Test with large integer that would normally fail in XML-RPC
        large_int = 2**63 + 1000  # Exceeds XML-RPC int limit
        result = http_client.proxy.add(large_int, 5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == large_int + 5
        assert result['response_code'] == 200

    def test_kwargs_operations_http(self, http_client):
        """Test kwargs operations on HTTP server"""
        # Test addition with kwargs - automatically wrapped
        result = http_client.proxy.add(x=10, y=5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200

        # Test multiplication with kwargs and large numbers
        large_num = 2**50
        result = http_client.proxy.multiply(x=large_num, y=2)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == large_num * 2
        assert result['response_code'] == 200

    def test_mixed_operations_http(self, http_client):
        """Test mixed args/kwargs operations on HTTP server"""
        # Test with first arg positional, second as kwarg
        result = http_client.proxy.add(10, y=5)
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200


class TestDataClassOperations:
    """Test operations using explicit Data class"""

    def test_explicit_data_operations_http(self, http_client):
        """Test explicit Data object operations on HTTP server"""
        # Test addition with explicit Data object
        result = http_client.proxy.add(Data(x=10, y=5))
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200

        # Test multiplication with explicit Data object and large numbers
        large_num = 2**50
        result = http_client.proxy.multiply(Data(x=large_num, y=2))
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == large_num * 2
        assert result['response_code'] == 200

    def test_explicit_data_args_operations_http(self, http_client):
        """Test explicit Data args operations on HTTP server"""
        # Test addition with args
        result = http_client.proxy.add(Data(10, 5))
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert expected_result == 15
        assert result['response_code'] == 200

        # Test subtraction with args and floats
        result = http_client.proxy.subtract(Data(20.5, 8.3))
        expected_result = convert_value_from_xmlrpc(result['result'])
        assert abs(expected_result - 12.2) < 0.001
        assert result['response_code'] == 200


class TestClientHelperMethods:
    """Test client helper methods with automatic wrapping"""

    def test_call_math_function(self, http_client):
        """Test call_math_function method"""
        result = http_client.call_math_function("add", 15, 25)
        assert result == 40

        result = http_client.call_math_function("multiply", 6, 7)
        assert result == 42

        # Test with float values
        result = http_client.call_math_function("divide", 22.5, 4.5)
        assert result == 5.0

    def test_call_math_function_returns_exact_integers(self, http_client):
        """Large integers must survive the round trip without float rounding"""
        large = 2**63 - 1
        result = http_client.call_math_function("add", large, 1)
        assert result == 2**63
        assert isinstance(result, int)

    def test_call_math_function_raises_on_server_error(self, http_client):
        """Server-side errors surface as RPCError, not a silent None"""
        with pytest.raises(RPCError) as excinfo:
            http_client.call_math_function("divide", 10, 0)
        assert "Cannot divide by zero" in excinfo.value.message
        assert excinfo.value.response_code == 400


class TestErrorHandling:
    """Test error handling scenarios"""

    def test_division_by_zero_http(self, http_client):
        """Test division by zero on HTTP server"""
        result = http_client.proxy.divide(10, 0)
        assert result['response_code'] == 400
        assert 'Cannot divide by zero' in result['error']

    def test_division_by_zero_https(self, https_client):
        """Test division by zero on HTTPS server"""
        result = https_client.proxy.divide(x=15, y=0)
        assert result['response_code'] == 400
        assert 'Cannot divide by zero' in result['error']

    def test_unknown_method_returns_404(self, http_client):
        """Unknown methods are reported, not raised as raw faults"""
        result = http_client.proxy.no_such_method(1, 2)
        assert result['response_code'] == 404


class TestPrivateMethodProtection:
    """Private/dunder attributes must not be remotely callable"""

    @pytest.mark.parametrize("method", ["__dir__", "__repr__", "__sizeof__", "__class__", "_private"])
    def test_private_methods_rejected(self, http_client, method):
        """Overriding _dispatch must not bypass the underscore guard"""
        result = http_client.proxy._ServerProxy__request(method, ())
        assert result['response_code'] == 404
        assert 'not supported' in result['error']


class TestStringMarkerRoundTrip:
    """Strings that look like wire markers must not decode into numbers"""

    def test_marker_like_string_survives_round_trip(self, http_client):
        """'__INT__5' is a string and must come back as that string"""
        result = http_client.proxy.add("__INT__5", "tail")
        assert result['response_code'] == 200
        assert convert_value_from_xmlrpc(result['result']) == "__INT__5tail"


class TestIntrospection:
    """Test server introspection capabilities"""

    def test_list_methods_http(self, http_client):
        """Test method listing on HTTP server"""
        methods = http_client.proxy.system.listMethods()
        assert 'add' in methods
        assert 'subtract' in methods
        assert 'multiply' in methods
        assert 'divide' in methods

    def test_list_methods_https(self, https_client):
        """Test method listing on HTTPS server"""
        methods = https_client.proxy.system.listMethods()
        assert 'add' in methods
        assert 'subtract' in methods
        assert 'multiply' in methods
        assert 'divide' in methods


if __name__ == "__main__":
    pytest.main([__file__])
