from django.contrib import admin

from .models import BlackListIP, BlackListURL, CtiLog


class TimestampedAdmin(admin.ModelAdmin):
    """Дата и время создания и обновления проставляются автоматически, вручную не вводятся.

    На форме добавления этих полей нет: `created_date` берёт текущий момент (default),
    `updated_date` — при каждом сохранении (`auto_now`). На форме изменения они
    показываются только для чтения.
    """

    TIMESTAMP_FIELDS = ('created_date', 'updated_date')

    def get_readonly_fields(self, request, obj=None):
        return (*super().get_readonly_fields(request, obj), *self.TIMESTAMP_FIELDS)

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        if obj is None:  # форма добавления
            fields = [f for f in fields if f not in self.TIMESTAMP_FIELDS]
        return fields


@admin.register(CtiLog)
class CtiLogAdmin(TimestampedAdmin):
    list_display = ('cve', 'signature', 'description', 'response_measures', 'created_date', 'updated_date')
    search_fields = ('cve', 'signature')


@admin.register(BlackListIP)
class BlackListIPAdmin(TimestampedAdmin):
    list_display = ('ip_source', 'attack_date', 'country_source', 'created_date', 'updated_date')
    search_fields = ('ip_source', 'country_source')
    list_filter = ('attack_date',)


@admin.register(BlackListURL)
class BlackListURLAdmin(TimestampedAdmin):
    list_display = ('url_source', 'attack_date', 'created_date', 'updated_date')
    search_fields = ('url_source',)
    list_filter = ('attack_date',)
