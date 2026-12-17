"""Карты, их эффекты и безопасная колода."""
import random
from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True)
class Card:
    rank: Union[int, str]
    suit: str

    def __post_init__(self):
        if self.rank not in tuple(range(1, 11)) + ('J', 'Q', 'K'):
            raise ValueError('Неизвестный номинал')
        if self.suit not in ('♠', '♥', '♦', '♣'):
            raise ValueError('Неизвестная масть')

    @property
    def is_number(self):
        return isinstance(self.rank, int)

    @property
    def value(self):
        return self.rank if self.is_number else 0

    @property
    def effect(self):
        return {'J': 'Удалить карту с усилениями',
                'Q': 'Развернуть направление и сменить масть',
                'K': 'Удвоить стоимость'}.get(self.rank, 'Добавить числовую карту')

    def apply(self, caravan, index):
        """Применить эффект; вернуть карты, которые отправляются в сброс."""
        if self.is_number:
            caravan.add(self)
        elif self.rank == 'J':
            return caravan.remove(index) + [self]
        else:
            caravan.attach(self, index)
        return []

    def __str__(self):
        return ('A' if self.rank == 1 else str(self.rank)) + self.suit


class Deck:
    def __init__(self, cards=None, rng=None, shuffle=True):
        self.rng = rng if rng is not None else random.Random()
        self.cards = list(cards) if cards is not None else [
            Card(rank, suit) for suit in '♠♥♦♣'
            for rank in (*range(1, 11), 'J', 'Q', 'K')]
        if shuffle:
            self.rng.shuffle(self.cards)

    def draw(self):
        return self.cards.pop() if self.cards else None

    def put_back(self, cards):
        self.cards.extend(cards)
        self.rng.shuffle(self.cards)

    def __len__(self):
        return len(self.cards)
