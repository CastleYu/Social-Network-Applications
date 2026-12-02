from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import *


class QAResource(resources.ModelResource):
    class Meta:
        model = QuestionAnswer
        export_order = ('question', 'answer', 'cuts')


@admin.register(QuestionAnswer)
class QAAdmin(ImportExportModelAdmin):
    list_display = ('question', 'answer', 'cuts')
    search_fields = ('question', 'answer', 'cuts')
    resource_class = QAResource


class IndexResource(resources.ModelResource):
    class Meta:
        model = InvertedIndex
        export_order = ('cut', 'ids')


@admin.register(InvertedIndex)
class IndexAdmin(ImportExportModelAdmin):
    list_display = ('cut', 'ids')
    search_fields = ('cut', 'ids')
    resource_class = IndexResource


class SpotsResource(resources.ModelResource):
    class Meta:
        model = Spots
        export_order = ('spot_name',)


@admin.register(Spots)
class SpotsAdmin(ImportExportModelAdmin):
    list_display = ('spot_name',)
    search_fields = ('spot_name',)
    resource_class = SpotsResource
