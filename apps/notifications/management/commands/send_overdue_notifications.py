"""
Management command: send_overdue_notifications
Periodically scans for approaching due dates and overdue book loans.
Dispatches in-app notifications to students.
Run via: python manage.py send_overdue_notifications
"""
from django.core.management.base import BaseCommand
from datetime import date, timedelta
from apps.circulation.models import IssueRecord
from apps.notifications.models import Notification
from apps.books.models import LibraryConfig


class Command(BaseCommand):
    help = 'Checks active issues, marks overdue books, and dispatches in-app notifications.'

    def handle(self, *args, **options):
        today = date.today()
        due_soon_days_str = LibraryConfig.get('due_soon_days', '2')
        try:
            due_soon_days = int(due_soon_days_str)
        except (ValueError, TypeError):
            due_soon_days = 2

        threshold_date = today + timedelta(days=due_soon_days)

        self.stdout.write(self.style.NOTICE(f"Running notification checks for {today}..."))

        # 1. Check for loans due soon (between today and threshold_date)
        due_soon_issues = IssueRecord.objects.filter(
            status='issued',
            due_date__gte=today,
            due_date__lte=threshold_date
        ).select_related('book_copy__book', 'student__user')

        due_soon_count = 0
        for issue in due_soon_issues:
            # Avoid sending duplicate notifications on same day
            already_sent = Notification.objects.filter(
                user=issue.student.user,
                notification_type='due_soon',
                created_at__date=today,
                message__contains=issue.book_copy.copy_code
            ).exists()

            if not already_sent:
                days_left = (issue.due_date - today).days
                time_str = "today" if days_left == 0 else f"in {days_left} day(s)"
                Notification.send(
                    user=issue.student.user,
                    ntype='due_soon',
                    title=f"Due Date Reminder: '{issue.book_copy.book.title}'",
                    message=f"Reminder: '{issue.book_copy.book.title}' (Copy: {issue.book_copy.copy_code}) "
                            f"is due {time_str} on {issue.due_date.strftime('%d %b %Y')}. "
                            f"Please return it to avoid daily overdue fines."
                )
                due_soon_count += 1

        self.stdout.write(self.style.SUCCESS(f"Dispatched {due_soon_count} due-soon notifications."))

        # 2. Check for overdue loans
        overdue_issues = IssueRecord.objects.filter(
            status='issued',
            due_date__lt=today
        ).select_related('book_copy__book', 'student__user')

        overdue_count = 0
        for issue in overdue_issues:
            already_sent = Notification.objects.filter(
                user=issue.student.user,
                notification_type='overdue',
                created_at__date=today,
                message__contains=issue.book_copy.copy_code
            ).exists()

            if not already_sent:
                days_late = (today - issue.due_date).days
                Notification.send(
                    user=issue.student.user,
                    ntype='overdue',
                    title=f"URGENT: Overdue Book '{issue.book_copy.book.title}'",
                    message=f"Your borrowed book '{issue.book_copy.book.title}' (Copy: {issue.book_copy.copy_code}) "
                            f"was due on {issue.due_date.strftime('%d %b %Y')} and is now {days_late} day(s) overdue. "
                            f"Please return it immediately at the circulation desk."
                )
                overdue_count += 1

        self.stdout.write(self.style.SUCCESS(f"Dispatched {overdue_count} overdue alert notifications."))
