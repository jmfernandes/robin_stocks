"""Offline tests for option spread orders. All network calls are replaced, so
no login is needed and no real order is ever placed."""
import pytest

import robin_stocks.robinhood as r
from robin_stocks.robinhood import helper, orders

ACCOUNT = '123456789'
SPREAD = [
    {'expirationDate': '2030-01-18', 'strike': '500', 'optionType': 'put',
     'effect': 'open', 'action': 'sell', 'ratio_quantity': 1},
    {'expirationDate': '2030-01-18', 'strike': '495', 'optionType': 'put',
     'effect': 'open', 'action': 'buy', 'ratio_quantity': 1},
]


@pytest.fixture
def sent(monkeypatch):
    """Captures the order request instead of sending it."""
    captured = {}

    def fake_post(url, payload=None, timeout=16, json=False, jsonify_data=True):
        captured.update(url=url, payload=payload, json=json, jsonify_data=jsonify_data)
        return captured

    monkeypatch.setattr(helper, 'LOGGED_IN', True)
    monkeypatch.setattr(orders, 'request_post', fake_post)
    monkeypatch.setattr(orders, 'id_for_option',
                        lambda symbol, expiration, strike, option_type: 'option-' + strike)
    monkeypatch.setattr(orders, 'load_account_profile',
                        lambda account_number=None, info=None: account_number)
    return captured


@pytest.mark.parametrize('order_function, direction', [
    (r.order_option_credit_spread, 'credit'),
    (r.order_option_debit_spread, 'debit'),
])
class TestOptionSpreadWrappers:

    def test_account_number_and_time_in_force(self, sent, order_function, direction):
        order_function(1.25, 'SPY', 2, SPREAD, timeInForce='gfd',
                       account_number=ACCOUNT, jsonify=False)

        assert sent['url'].endswith('/options/orders/?account_numbers=' + ACCOUNT)
        assert sent['json'] is True
        assert sent['jsonify_data'] is False
        assert sent['payload']['account'] == ACCOUNT
        assert sent['payload']['time_in_force'] == 'gfd'
        assert sent['payload']['direction'] == direction
        assert sent['payload']['price'] == 1.25
        assert sent['payload']['quantity'] == 2

    def test_defaults(self, sent, order_function, direction):
        order_function(1.25, 'SPY', 1, SPREAD)

        assert sent['url'].endswith('/options/orders/')
        assert sent['payload']['account'] is None
        assert sent['payload']['time_in_force'] == 'gtc'

    def test_legs(self, sent, order_function, direction):
        order_function(1.25, 'SPY', 1, SPREAD)

        assert sent['payload']['legs'] == [
            {'position_effect': 'open', 'side': 'sell', 'ratio_quantity': 1,
             'option': 'https://api.robinhood.com/options/instruments/option-500/'},
            {'position_effect': 'open', 'side': 'buy', 'ratio_quantity': 1,
             'option': 'https://api.robinhood.com/options/instruments/option-495/'},
        ]
