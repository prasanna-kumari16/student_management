from .models import Student
from .reporting import PASS_MARK


def sidebar_stats(request):
    return {
        'failed_report_count': Student.objects.filter(marks__lt=PASS_MARK).count(),
    }
