from decimal import Decimal


PASS_MARK = Decimal('40')
MAX_MARKS = Decimal('100')


def calculate_report(marks):
    score = Decimal(marks)

    if score >= Decimal('90'):
        grade = 'A'
    elif score >= Decimal('80'):
        grade = 'B'
    elif score >= Decimal('70'):
        grade = 'C'
    elif score >= Decimal('60'):
        grade = 'D'
    else:
        grade = 'F'

    return {
        'total_marks': score,
        'percentage': score / MAX_MARKS * Decimal('100'),
        'grade': grade,
        'result_status': 'Passed' if score >= PASS_MARK else 'Failed',
    }
