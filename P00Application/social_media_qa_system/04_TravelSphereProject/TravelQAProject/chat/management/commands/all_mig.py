from django.apps import apps
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Creates migrations and applies them for all user-defined apps'

    def handle(self, *args, **options):
        # 获取所有已安装的用户定义的应用
        installed_apps = [app_config.label for app_config in apps.get_app_configs() if
                          not app_config.name.startswith('django')]
        self.stdout.write(self.style.SUCCESS('Creating migrations for all user-defined apps...'))
        for app in installed_apps:
            try:
                call_command('makemigrations', app)
                self.stdout.write(self.style.SUCCESS(f'Migrations created for app: {app}'))
            except CommandError as e:
                self.stdout.write(self.style.ERROR(f'Error creating migrations for app {app}: {e}'))
                return

        self.stdout.write(self.style.SUCCESS('Applying migrations...'))
        try:
            call_command('migrate')
        except CommandError as e:
            self.stdout.write(self.style.ERROR(f'Error applying migrations: {e}'))
            return

        self.stdout.write(self.style.SUCCESS('Migrations created and applied successfully for all user-defined apps.'))
