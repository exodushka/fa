"""Доступные карты и ограничения колоды из одного набора на 52 карты."""
import json
from pathlib import Path

try:
    from .cards import Card
except ImportError:
    from cards import Card

SUITS = {'S': '♠', 'H': '♥', 'D': '♦', 'C': '♣'}
MIN_CARDS = 30


def parse_card(code):
    if not isinstance(code, str) or len(code) < 2:
        raise ValueError('Карта должна быть строкой, например AS или 10H')
    rank, suit = code[:-1], code[-1]
    if suit not in SUITS or rank not in ('A', 'J', 'Q', 'K', *map(str, range(2, 11))):
        raise ValueError(f'Неизвестная карта: {code}')
    return Card(1 if rank == 'A' else int(rank) if rank.isdigit() else rank, SUITS[suit])


def validate_deck(cards, available=None):
    cards = list(cards)
    if not all(isinstance(card, Card) for card in cards):
        raise ValueError('Колода должна содержать только карты')
    if len(set(cards)) != len(cards):
        raise ValueError('В колоде нельзя повторять карты одного набора')
    if not MIN_CARDS <= len(cards) <= 52:
        raise ValueError('Выберите от 30 до 52 карт')
    if sum(card.is_number for card in cards) < 3:
        raise ValueError('Нужны минимум три числовые карты для формирования караванов')
    if available is not None and not set(cards).issubset(set(available)):
        raise ValueError('Колода содержит недоступные карты')
    return cards


def load_available(path=None):
    path = Path(path) if path is not None else Path(__file__).with_name('deck_config.json')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError(f'Не удалось прочитать конфигурацию колоды: {error}') from error
    if not isinstance(data, dict) or not isinstance(data.get('available_cards'), list):
        raise ValueError('В конфигурации нужен список available_cards')
    cards = [parse_card(code) for code in data['available_cards']]
    validate_deck(cards)
    return cards
