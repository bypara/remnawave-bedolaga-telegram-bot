import pytest
from aiogram.types import InlineKeyboardButton

from app.config import settings
from app.keyboards.inline import _apply_payment_name_overrides, _order_payment_method_rows, get_payment_methods_keyboard
from app.services import payment_method_config_service


def _row(callback_data: str, text: str = 'Method') -> list[InlineKeyboardButton]:
    return [InlineKeyboardButton(text=text, callback_data=callback_data)]


def test_preferred_payment_methods_are_ordered_for_regular_topup():
    rows = [
        _row('topup_stars'),
        _row('topup_rollypay'),
        _row('topup_platega_m2'),
        _row('topup_lava_card'),
        _row('topup_lava_sbp'),
        _row('topup_cispay_sbp'),
        _row('topup_cispay_card'),
        _row('topup_anore'),
        _row('topup_support'),
    ]

    ordered = _order_payment_method_rows(rows)

    assert [row[0].callback_data for row in ordered] == [
        'topup_anore',
        'topup_cispay_card',
        'topup_cispay_sbp',
        'topup_lava_card',
        'topup_lava_sbp',
        'topup_platega_m2',
        'topup_rollypay',
        'topup_stars',
        'topup_support',
    ]


def test_preferred_payment_methods_are_ordered_for_prefilled_amount():
    rows = [
        _row('topup_amount|stars|10000'),
        _row('topup_amount|platega_m2|10000'),
        _row('topup_amount|lava_card|10000'),
        _row('topup_amount|lava_sbp|10000'),
        _row('topup_amount|cispay_sbp|10000'),
        _row('topup_amount|cispay_card|10000'),
        _row('topup_amount|anore|10000'),
        _row('topup_amount|support|10000'),
    ]

    ordered = _order_payment_method_rows(rows)

    assert [row[0].callback_data for row in ordered] == [
        'topup_amount|anore|10000',
        'topup_amount|cispay_card|10000',
        'topup_amount|cispay_sbp|10000',
        'topup_amount|lava_card|10000',
        'topup_amount|lava_sbp|10000',
        'topup_amount|platega_m2|10000',
        'topup_amount|stars|10000',
        'topup_amount|support|10000',
    ]


@pytest.mark.parametrize('amount', [0, 10000])
@pytest.mark.parametrize(('language', 'label'), [('ru', 'СБП/Карты'), ('en', 'SBP/Cards')])
def test_anore_checkout_precedes_cispay_even_with_old_sbp_label(monkeypatch, amount, language, label):
    monkeypatch.setattr(type(settings), 'is_anore_enabled', lambda _: True)
    monkeypatch.setattr(type(settings), 'is_cispay_card_enabled', lambda _: True)
    monkeypatch.setattr(settings, 'ANORE_METHODS', '')
    monkeypatch.setattr(payment_method_config_service, '_display_name_overrides', {'anore': 'СБП'})

    rows = get_payment_methods_keyboard(amount, language).inline_keyboard
    anore, card = rows[0][0], rows[1][0]
    assert anore.text == label
    assert anore.callback_data == ('topup_amount|anore|10000' if amount else 'topup_anore')
    assert anore.icon_custom_emoji_id == '6010566989972513441'
    assert card.callback_data == ('topup_amount|cispay_card|10000' if amount else 'topup_cispay_card')
    assert card.icon_custom_emoji_id == '5265198913517791287'
    assert sum('anore' in (button.callback_data or '') for row in rows for button in row) == 1


def test_anore_preserves_custom_checkout_name(monkeypatch):
    monkeypatch.setattr(payment_method_config_service, '_display_name_overrides', {'anore': 'Быстрая оплата'})
    assert payment_method_config_service.get_display_name_override('anore') == 'Быстрая оплата'


def test_platega_sbp_is_always_marked_as_backup(monkeypatch):
    monkeypatch.setattr(
        payment_method_config_service,
        'get_display_name_override',
        lambda _method: 'Custom SBP',
    )

    class Texts:
        @staticmethod
        def t(_key: str, _fallback: str) -> str:
            return 'СБП (запасной)'

    rows = [
        [
            InlineKeyboardButton(
                text='СБП',
                callback_data='topup_platega_m2',
                icon_custom_emoji_id='5222411706285725412',
            )
        ]
    ]

    _apply_payment_name_overrides(rows, Texts())

    assert rows[0][0].text == 'СБП (запасной)'
