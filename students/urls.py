from django.urls import path

from students.views import (
    add_student,
    app_settings,
    dashboard,
    delete_student,
    edit_student,
    report_list,
    student_list,
    student_report,
    student_report_pdf,
)


urlpatterns = [
    path('dashboard/', dashboard, name='dashboard'),
    path('reports/', report_list, name='report_list'),
    path('reports/<int:student_id>/', student_report, name='student_report'),
    path(
        'reports/<int:student_id>/pdf/',
        student_report_pdf,
        name='student_report_pdf',
    ),
    path('settings/', app_settings, name='app_settings'),
    path('', student_list, name='student_list'),
    path('add/', add_student, name='add_student'),
    path('edit/<int:student_id>/', edit_student, name='edit_student'),
    path('delete/<int:student_id>/', delete_student, name='delete_student'),
]