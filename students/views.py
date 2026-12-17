from io import BytesIO

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import slugify
from django.utils import timezone
from django.utils.html import escape
from django.views.decorators.http import require_http_methods
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .forms import StudentForm
from .models import Student
from .reporting import PASS_MARK, calculate_report


@require_http_methods(['GET'])
def dashboard(request):
    counts = Student.objects.aggregate(
        total=Count('pk'),
        boys=Count('pk', filter=Q(gender='Male')),
        girls=Count('pk', filter=Q(gender='Female')),
        other=Count('pk', filter=Q(gender='Other')),
        passed=Count('pk', filter=Q(marks__gte=PASS_MARK)),
        failed=Count('pk', filter=Q(marks__lt=PASS_MARK)),
    )
    counts['reports_generated'] = 100 if counts['total'] else 0
    counts['recent_report_rows'] = [
        {'student': student, **calculate_report(student.marks)}
        for student in Student.objects.order_by('-pk')[:5]
    ]
    counts['chart_data'] = {
        'passed': counts['passed'],
        'failed': counts['failed'],
    }
    return render(request, 'students/dashboard.html', counts)


@require_http_methods(['GET'])
def student_list(request):
    query = request.GET.get('q', '').strip()
    students = Student.objects.all()
    total_students = students.count()

    if query:
        students = students.filter(
            Q(student_name__icontains=query) | Q(roll_number__icontains=query)
        )

    return render(
        request,
        'students/student_list.html',
        {
            'students': students,
            'total_students': total_students,
            'query': query,
        },
    )


@require_http_methods(['GET'])
def report_list(request):
    query = request.GET.get('q', '').strip()
    result_filter = request.GET.get('result', '').strip().lower()
    students = Student.objects.all()

    if query:
        students = students.filter(
            Q(student_name__icontains=query) | Q(roll_number__icontains=query)
        )
    if result_filter == 'passed':
        students = students.filter(marks__gte=PASS_MARK)
    elif result_filter == 'failed':
        students = students.filter(marks__lt=PASS_MARK)
    elif result_filter:
        result_filter = ''

    page_obj = Paginator(students.order_by('student_name', 'roll_number'), 12).get_page(
        request.GET.get('page')
    )
    report_rows = [
        {'student': student, **calculate_report(student.marks)}
        for student in page_obj.object_list
    ]

    return render(
        request,
        'students/report_list.html',
        {
            'page_obj': page_obj,
            'report_rows': report_rows,
            'query': query,
            'result_filter': result_filter,
        },
    )


@require_http_methods(['GET'])
def student_report(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    return render(
        request,
        'students/student_report.html',
        {
            'student': student,
            'report': calculate_report(student.marks),
            'generated_on': timezone.localdate(),
            'pass_mark': PASS_MARK,
        },
    )


@require_http_methods(['GET'])
def student_report_pdf(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    report = calculate_report(student.marks)
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=48,
        leftMargin=48,
        topMargin=48,
        bottomMargin=48,
        title='Student report',
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Title'],
        textColor=colors.HexColor('#263b80'),
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    subtitle_style = ParagraphStyle(
        'ReportSubtitle',
        parent=styles['Normal'],
        textColor=colors.HexColor('#64748b'),
        alignment=TA_CENTER,
        spaceAfter=22,
    )
    label_style = ParagraphStyle(
        'ReportLabel',
        parent=styles['Normal'],
        textColor=colors.HexColor('#475569'),
        fontName='Helvetica-Bold',
    )
    body_style = styles['BodyText']
    rows = [
        ('Roll number', student.roll_number),
        ('Student name', student.student_name),
        ('Department', student.department),
        ('Gender', student.get_gender_display()),
        ('Age', str(student.age)),
        ('Email', student.email),
        ('Phone', student.phone),
        ('Total marks', f'{report["total_marks"]} / 100'),
        ('Percentage', f'{report["percentage"]:.2f}%'),
        ('Grade', report['grade']),
        ('Result', report['result_status']),
    ]
    report_table = Table(
        [
            [
                Paragraph(escape(label), label_style),
                Paragraph(escape(value), body_style),
            ]
            for label, value in rows
        ],
        colWidths=[140, 350],
    )
    report_table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eef2ff')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dbe3f0')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
            ]
        )
    )
    signature_table = Table(
        [[
            Paragraph(
                f'Generated on {timezone.localdate().strftime("%d %B %Y")}',
                body_style,
            ),
            Paragraph('Authorized signature: ____________________', body_style),
        ]],
        colWidths=[245, 245],
    )
    signature_table.setStyle(
        TableStyle([('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('TOPPADDING', (0, 0), (-1, -1), 30)])
    )
    document.build(
        [
            Paragraph('STUDENT REPORT CARD', title_style),
            Paragraph('Student Record Management System', subtitle_style),
            report_table,
            Spacer(1, 28),
            signature_table,
        ]
    )

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    roll_number = slugify(student.roll_number) or str(student.pk)
    response['Content-Disposition'] = f'attachment; filename="student-report-{roll_number}.pdf"'
    return response


@require_http_methods(['GET'])
def app_settings(request):
    return render(
        request,
        'students/settings.html',
        {
            'pass_mark': PASS_MARK,
            'grade_bands': [
                ('A', '90-100'),
                ('B', '80-89'),
                ('C', '70-79'),
                ('D', '60-69'),
                ('F', 'Below 60'),
            ],
        },
    )


@require_http_methods(['GET', 'POST'])
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student added successfully.')
            return redirect('student_list')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm()

    return render(request, 'students/student_form.html', {'form': form})


@require_http_methods(['GET', 'POST'])
def edit_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)

    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student updated successfully.')
            return redirect('student_list')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm(instance=student)

    return render(
        request,
        'students/student_form.html',
        {'form': form, 'student': student},
    )


@require_http_methods(['GET', 'POST'])
def delete_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)

    if request.method == 'POST':
        student.delete()
        messages.success(request, 'Student deleted successfully.')
        return redirect('student_list')

    return render(
        request,
        'students/student_confirm_delete.html',
        {'student': student},
    )
