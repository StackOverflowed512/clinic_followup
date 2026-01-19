import csv
from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from core.models import FollowUp


class Command(BaseCommand):
    help = 'Import follow-ups from a CSV file'

    def add_arguments(self, parser):
        parser.add_argument('--csv', type=str, required=True, help='Path to CSV file')
        parser.add_argument('--username', type=str, required=True, help='Username to associate follow-ups with')

    def handle(self, *args, **options):
        csv_path = options['csv']
        username = options['username']

        # Get user and clinic
        try:
            user = User.objects.get(username=username)
            clinic = user.userprofile.clinic
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist')
        except Exception as e:
            raise CommandError(f'User "{username}" does not have a UserProfile: {e}')

        created_count = 0
        skipped_count = 0

        try:
            with open(csv_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 to account for header
                    try:
                        # Validate required fields
                        required_fields = ['patient_name', 'phone', 'language', 'due_date']
                        missing_fields = [field for field in required_fields if not row.get(field)]
                        
                        if missing_fields:
                            self.stdout.write(
                                self.style.WARNING(
                                    f'Row {row_num}: Skipping - missing fields: {", ".join(missing_fields)}'
                                )
                            )
                            skipped_count += 1
                            continue

                        # Parse due date
                        try:
                            due_date = datetime.strptime(row['due_date'], '%Y-%m-%d').date()
                        except ValueError:
                            self.stdout.write(
                                self.style.WARNING(
                                    f'Row {row_num}: Skipping - invalid date format (use YYYY-MM-DD)'
                                )
                            )
                            skipped_count += 1
                            continue

                        # Validate language
                        if row['language'] not in ['en', 'hi']:
                            self.stdout.write(
                                self.style.WARNING(
                                    f'Row {row_num}: Skipping - invalid language (use "en" or "hi")'
                                )
                            )
                            skipped_count += 1
                            continue

                        # Create follow-up
                        FollowUp.objects.create(
                            clinic=clinic,
                            created_by=user,
                            patient_name=row['patient_name'],
                            phone=row['phone'],
                            language=row['language'],
                            notes=row.get('notes', ''),
                            due_date=due_date,
                            status=row.get('status', 'pending')
                        )
                        created_count += 1

                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(f'Row {row_num}: Skipping - error: {str(e)}')
                        )
                        skipped_count += 1

        except FileNotFoundError:
            raise CommandError(f'CSV file not found: {csv_path}')
        except Exception as e:
            raise CommandError(f'Error reading CSV file: {str(e)}')

        # Print summary
        self.stdout.write(self.style.SUCCESS(f'\n=== Import Summary ==='))
        self.stdout.write(self.style.SUCCESS(f'Created: {created_count} follow-ups'))
        self.stdout.write(self.style.WARNING(f'Skipped: {skipped_count} rows'))
        self.stdout.write(self.style.SUCCESS(f'Total processed: {created_count + skipped_count} rows'))
