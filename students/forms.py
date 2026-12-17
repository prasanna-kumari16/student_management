from django import forms

from students.models import Student


class StudentForm(forms.ModelForm):
    gender = forms.ChoiceField(
        choices=[('', 'Select gender')] + Student.GENDER_CHOICES,
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Student
        fields = [
            'roll_number',
            'student_name',
            'age',
            'gender',
            'department',
            'email',
            'phone',
            'marks',
        ]
        labels = {
            'roll_number': 'Roll Number',
            'student_name': 'Student Name',
            'age': 'Age',
            'gender': 'Gender',
            'department': 'Department',
            'email': 'Email Address',
            'phone': 'Phone Number',
            'marks': 'Marks',
        }
        widgets = {
            'roll_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter roll number',
            }),
            'student_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter student name',
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter age',
                'min': '0',
            }),
            'department': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter department',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address',
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number',
            }),
            'marks': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter marks (0 to 100)',
                'min': '0',
                'max': '100',
                'step': '0.01',
            }),
        }