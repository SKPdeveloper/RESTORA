from django.core.management.base import BaseCommand
from core.models import (
    Specialization, HeritageCategory, WorkCategory, MaterialCategory
)


class Command(BaseCommand):
    help = 'Заповнення довідників початковими даними'

    def handle(self, *args, **options):
        specs = [
            ('plaster', 'Тинькувальні роботи'),
            ('molding', 'Ліпнина та декор'),
            ('painting', 'Реставраційний живопис'),
            ('metal', 'Реставрація металу'),
            ('wood', 'Реставрація дерева'),
            ('stone', 'Реставрація каменю'),
            ('roof', 'Покрівельні роботи'),
            ('gilding', 'Позолотні роботи'),
        ]
        for code, name in specs:
            Specialization.objects.get_or_create(code=code, defaults={'name': name})

        heritage = [
            ('national', 'Національна пам\'ятка'),
            ('local', 'Місцева пам\'ятка'),
            ('newly', 'Нововиявлена пам\'ятка'),
            ('not_listed', 'Не охороняється'),
        ]
        for code, name in heritage:
            HeritageCategory.objects.get_or_create(code=code, defaults={'name': name})

        works = [
            ('demolition', 'Демонтажні роботи'),
            ('plastering', 'Тинькувальні роботи'),
            ('painting', 'Малярні роботи'),
            ('molding_resto', 'Реставрація ліпнини'),
            ('metal_resto', 'Реставрація металу'),
            ('wood_resto', 'Реставрація дерева'),
            ('gilding', 'Позолотні роботи'),
            ('cleaning', 'Очищення поверхонь'),
            ('consolidation', 'Консолідація'),
            ('hidden', 'Приховані роботи'),
        ]
        for code, name in works:
            WorkCategory.objects.get_or_create(code=code, defaults={'name': name})

        materials = [
            ('lime', 'Вапняні суміші'),
            ('pigment', 'Пігменти'),
            ('paint_mineral', 'Мінеральні фарби'),
            ('consolidant', 'Консоліданти'),
            ('gilding_mat', 'Позолотні матеріали'),
            ('primer', 'Ґрунтовки'),
            ('filler', 'Шпаклівки'),
            ('protective', 'Захисні покриття'),
        ]
        for code, name in materials:
            MaterialCategory.objects.get_or_create(code=code, defaults={'name': name})

        self.stdout.write(self.style.SUCCESS('Довідники заповнені'))
