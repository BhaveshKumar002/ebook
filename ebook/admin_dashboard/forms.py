from django import forms
from django.utils import timezone
from books.models import Book
from subscriptions.models import SubscriptionPlan

class BookForm(forms.ModelForm):
    CATEGORY_CHOICES = sorted([
        ('Adventure', 'Adventure'),
        ('Art', 'Art'),
        ('Biography', 'Biography'),
        ('Business', 'Business'),
        ('Comics', 'Comics'),
        ('Cooking', 'Cooking'),
        ('Education', 'Education'),
        ('Fantasy', 'Fantasy'),
        ('Fiction', 'Fiction'),
        ('Graphic Novels', 'Graphic Novels'),
        ('Health', 'Health'),
        ('History', 'History'),
        ('Lifestyle', 'Lifestyle'),
        ('Music', 'Music'),
        ('Other', 'Other'),
        ('Philosophy', 'Philosophy'),
        ('Poetry', 'Poetry'),
        ('Politics', 'Politics'),
        ('Psychology', 'Psychology'),
        ('Reference', 'Reference'),
        ('Religion', 'Religion'),
        ('Romance', 'Romance'),
        ('Sci-Fi', 'Sci-Fi'),
        ('Science', 'Science'),
        ('Self-Help', 'Self-Help'),
        ('Sports', 'Sports'),
        ('Tech', 'Tech'),
        ('Thriller', 'Thriller'),
        ('Travel', 'Travel'),
        ('True Crime', 'True Crime'),
    ], key=lambda x: x[1])
    
    # Insert placeholder at the start
    CATEGORY_CHOICES.insert(0, ('', 'Select a Category'))

    category = forms.ChoiceField(choices=CATEGORY_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition'
    }))

    class Meta:
        model = Book
        fields = ['title', 'author', 'description', 'price', 'discount_percentage', 'discount_mode', 'discount_start_date', 'discount_end_date', 'category', 'cover_image', 'file', 'book_type', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'id': 'id_description'}),
            'price': forms.NumberInput(attrs={'step': '0.01', 'id': 'id_price'}),
            'discount_mode': forms.Select(attrs={'id': 'id_discount_mode', 'onchange': 'toggleSchedule()'}),
            'discount_start_date': forms.TextInput(attrs={'id': 'id_discount_start_date'}),
            'discount_end_date': forms.TextInput(attrs={'id': 'id_discount_end_date'}),
            'book_type': forms.Select(attrs={'id': 'id_book_type'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Explicitly set required=False for optional fields and True for others
        self.fields['cover_image'].required = False
        self.fields['file'].required = False
        self.fields['discount_start_date'].required = False
        self.fields['discount_end_date'].required = False
        
        # Ensure other fields are required (though ModelForm usually handles this, we make it explicit based on loop)
        for field in self.fields:
            if field not in ['cover_image', 'file', 'season_start_date', 'season_end_date', 'discount_start_date', 'discount_end_date']:
                 self.fields[field].required = True

        # Style all fields with Tailwind
        for field in self.fields:
            if field == 'category': 
                continue # Manually styled
            
            if field == 'is_active':
                self.fields[field].widget.attrs.update({
                    'class': 'w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500'
                })
            else:
                base_classes = 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition'
                if field in ['discount_start_date', 'discount_end_date', 'season_start_date', 'season_end_date']:
                    base_classes += ' datepicker'
                
                self.fields[field].widget.attrs.update({
                    'class': base_classes
                })
            
            self.fields[field].label_suffix = ""

    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get('discount_mode')
        start = cleaned_data.get('discount_start_date')
        end = cleaned_data.get('discount_end_date')

        if mode == 'SCHEDULED':
            if not start:
                self.add_error('discount_start_date', 'Start date is required for scheduled discounts.')
            if not end:
                self.add_error('discount_end_date', 'End date is required for scheduled discounts.')
            
            if start and end:
                if start >= end:
                    self.add_error('discount_end_date', 'End date must be after start date.')
                if end < timezone.now().date():
                    self.add_error('discount_end_date', 'Discount cannot end in the past.')
        
        return cleaned_data

class SubscriptionPlanForm(forms.ModelForm):
    class Meta:
        model = SubscriptionPlan
        fields = [
            'name', 'description', 'features', 
            'base_monthly_price', 'base_annual_price', 
            'monthly_discount', 'monthly_discount_mode', 'monthly_discount_start_date', 'monthly_discount_end_date',
            'annual_discount', 'annual_discount_mode', 'annual_discount_start_date', 'annual_discount_end_date',
            'book_discount_percentage', 'is_active'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'features': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Comma separated features'}),
            'monthly_discount_start_date': forms.TextInput(attrs={'id': 'monthly_discount_start_date'}),
            'monthly_discount_end_date': forms.TextInput(attrs={'id': 'monthly_discount_end_date'}),
            'annual_discount_start_date': forms.TextInput(attrs={'id': 'annual_discount_start_date'}),
            'annual_discount_end_date': forms.TextInput(attrs={'id': 'annual_discount_end_date'}),
            'monthly_discount_mode': forms.Select(attrs={'id': 'monthly_discount_mode', 'onchange': 'toggleMonthlySchedule()'}),
            'annual_discount_mode': forms.Select(attrs={'id': 'annual_discount_mode', 'onchange': 'toggleAnnualSchedule()'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            base_classes = 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none transition'
            if 'date' in field:
                base_classes += ' datepicker'

            self.fields[field].widget.attrs.update({
                'class': base_classes
            })
            if field == 'is_active':
                self.fields[field].widget.attrs.update({'class': 'w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500'})

    def clean(self):
        cleaned_data = super().clean()
        
        # Monthly Logic
        monthly_mode = cleaned_data.get('monthly_discount_mode')
        m_start = cleaned_data.get('monthly_discount_start_date')
        m_end = cleaned_data.get('monthly_discount_end_date')

        if monthly_mode == 'SCHEDULED':
            if not m_start: self.add_error('monthly_discount_start_date', 'Required.')
            if not m_end: self.add_error('monthly_discount_end_date', 'Required.')
            if m_start and m_end:
                if m_start >= m_end: self.add_error('monthly_discount_end_date', 'End date must be after start date.')
                if m_end < timezone.now().date(): self.add_error('monthly_discount_end_date', 'Cannot end in the past.')

        # Annual Logic
        annual_mode = cleaned_data.get('annual_discount_mode')
        a_start = cleaned_data.get('annual_discount_start_date')
        a_end = cleaned_data.get('annual_discount_end_date')

        if annual_mode == 'SCHEDULED':
            if not a_start: self.add_error('annual_discount_start_date', 'Required.')
            if not a_end: self.add_error('annual_discount_end_date', 'Required.')
            if a_start and a_end:
                if a_start >= a_end: self.add_error('annual_discount_end_date', 'End date must be after start date.')
                if a_end < timezone.now().date(): self.add_error('annual_discount_end_date', 'Cannot end in the past.')
        
        return cleaned_data
