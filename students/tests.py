from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Student
from .reporting import calculate_report


class ReportCalculationTests(TestCase):
    def test_pass_status_and_grade_use_the_configured_thresholds(self):
        below_pass_mark = calculate_report(Decimal('39.99'))
        at_pass_mark = calculate_report(Decimal('40.00'))
        at_grade_d_mark = calculate_report(Decimal('60.00'))

        self.assertEqual(below_pass_mark['result_status'], 'Failed')
        self.assertEqual(at_pass_mark['result_status'], 'Passed')
        self.assertEqual(at_pass_mark['grade'], 'F')
        self.assertEqual(at_grade_d_mark['grade'], 'D')


class StudentReportViewsTests(TestCase):
    def setUp(self):
        self.male_student = self.create_student(
            'STU-001',
            'Alex Male',
            'Male',
            '95.00',
        )
        self.female_student = self.create_student(
            'STU-002',
            'Jamie Female',
            'Female',
            '39.00',
        )
        self.other_student = self.create_student(
            'STU-003',
            'Taylor Other',
            'Other',
            '55.00',
        )

    def create_student(self, roll_number, name, gender, marks):
        return Student.objects.create(
            roll_number=roll_number,
            student_name=name,
            age=20,
            gender=gender,
            department='Science',
            email=f'{roll_number.lower()}@example.com',
            phone='5550100',
            marks=Decimal(marks),
        )

    def test_dashboard_counts_gender_and_results(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total'], 3)
        self.assertEqual(response.context['boys'], 1)
        self.assertEqual(response.context['girls'], 1)
        self.assertEqual(response.context['other'], 1)
        self.assertEqual(response.context['passed'], 2)
        self.assertEqual(response.context['failed'], 1)
        self.assertContains(response, 'Not tracked')

    def test_report_filters_split_passed_and_failed_scores(self):
        passed_response = self.client.get(reverse('report_list'), {'result': 'passed'})
        failed_response = self.client.get(reverse('report_list'), {'result': 'failed'})

        self.assertEqual(passed_response.status_code, 200)
        self.assertEqual(
            [row['student'].pk for row in passed_response.context['report_rows']],
            [self.male_student.pk, self.other_student.pk],
        )
        self.assertEqual(failed_response.status_code, 200)
        self.assertEqual(
            [row['student'].pk for row in failed_response.context['report_rows']],
            [self.female_student.pk],
        )

    def test_individual_report_and_pdf_are_available(self):
        report_response = self.client.get(
            reverse('student_report', args=[self.male_student.pk])
        )
        pdf_response = self.client.get(
            reverse('student_report_pdf', args=[self.male_student.pk])
        )

        self.assertEqual(report_response.status_code, 200)
        self.assertContains(report_response, '95.00%')
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_response.content.startswith(b'%PDF'))

    def test_add_edit_and_post_delete_flows(self):
        student_data = {
            'roll_number': 'STU-004',
            'student_name': 'Morgan Student',
            'age': '19',
            'gender': 'Female',
            'department': 'Arts',
            'email': 'morgan@example.com',
            'phone': '5550101',
            'marks': '72.50',
        }
        add_response = self.client.post(reverse('add_student'), student_data)

        self.assertRedirects(add_response, reverse('student_list'))
        student = Student.objects.get(roll_number='STU-004')
        student_data['student_name'] = 'Morgan Updated'
        edit_response = self.client.post(
            reverse('edit_student', args=[student.pk]),
            student_data,
        )

        self.assertRedirects(edit_response, reverse('student_list'))
        student.refresh_from_db()
        self.assertEqual(student.student_name, 'Morgan Updated')

        delete_response = self.client.post(
            reverse('delete_student', args=[student.pk])
        )
        self.assertRedirects(delete_response, reverse('student_list'))
        self.assertFalse(Student.objects.filter(pk=student.pk).exists())

    def test_delete_is_not_performed_by_get(self):
        response = self.client.get(
            reverse('delete_student', args=[self.male_student.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Student.objects.filter(pk=self.male_student.pk).exists())
