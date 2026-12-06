"""Indian rupee style number formatting: 4,20,000.00 (last 3 digits, then groups of 2)."""
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


def indian(value, decimals=2):
    if value is None or value == '':
        return '-'
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    quantum = Decimal(1).scaleb(-decimals)
    number = number.quantize(quantum, rounding=ROUND_HALF_UP)
    sign = '-' if number < 0 else ''
    whole, _, frac = '{:f}'.format(abs(number)).partition('.')
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ','.join(groups) + ',' + tail
    return sign + whole + ('.' + frac if decimals else '')