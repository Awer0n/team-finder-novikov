from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from projects.models import Project
from skills.views import resolve_skill
from users.models import User

PEOPLE = [
    (
        "maxnovikov",
        "Максим",
        "Новиков",
        "Студент РЭУ им. Г. В. Плеханова. Изучаю бэкенд-разработку на Python.",
        "Python Django SQL",
    ),
    (
        "ivan",
        "Иван",
        "Орлов",
        "Пишу на Python, интересуюсь аналитикой.",
        "Python Django SQL",
    ),
    (
        "alina",
        "Алина",
        "Волкова",
        "Люблю дизайн-системы и аккуратную вёрстку.",
        "Figma TypeScript",
    ),
    (
        "artem",
        "Артём",
        "Мельников",
        "Разрабатываю сервисы на Go. Изучаю базы данных.",
        "Go SQL Docker",
    ),
    (
        "anna",
        "Анна",
        "Лебедева",
        "Фронтенд-разработчик. Собираю приложения на Vue.",
        "Vue TypeScript",
    ),
    (
        "max",
        "Максим",
        "Ким",
        "Делаю приложения для спорта и путешествий.",
        "React Python",
    ),
]
PROJECTS = [
    (
        "SoundMap",
        "Звуковая карта городов. Отмечаем на карте места, где можно услышать уличных музыкантов или записать звуки природы.",
        "React Python",
    ),
    (
        "Bookmate Club",
        "Обмен бумажными книгами между соседями. Планируем добавить отзывы и бронирование на неделю.",
        "Django SQL",
    ),
    (
        "Timebox",
        "Таймер для совместной работы с короткими перерывами и статистикой по неделям.",
        "Vue Go",
    ),
    (
        "Домашняя полка",
        "Ведём учёт продуктов дома и напоминаем, что пора использовать в первую очередь.",
        "Python SQL",
    ),
    (
        "Study Buddy",
        "Ищем партнёров для подготовки к экзаменам. Нужна помощь с подбором по предметам и расписанию.",
        "Figma Vue",
    ),
    (
        "Green Steps",
        "Дневник экологичных привычек. Ищем разработчика для личного кабинета и графиков.",
        "React TypeScript",
    ),
    (
        "Waveform",
        "Онлайн-студия для записи подкастов. Ищем человека, который поможет синхронизировать аудиодорожки.",
        "TypeScript Docker",
    ),
    (
        "Stack Notes",
        "База коротких заметок для разработчиков с поиском по коду и тегам. Нужна помощь с API.",
        "Python Django SQL",
    ),
    (
        "Говорим",
        "Разговорные клубы по интересам. Собираем календарь встреч и чат для участников.",
        "Go Vue",
    ),
    (
        "PairLab",
        "Подбираем напарников для парного программирования по опыту, стеку и свободному времени.",
        "React Go Docker",
    ),
    (
        "Flow Finance",
        "Трекер личных расходов с понятными графиками. Ищем дизайнера для мобильной версии.",
        "Figma Vue SQL",
    ),
    (
        "Parcel",
        "Сервис для отслеживания посылок из разных магазинов в одном окне. Подключаем новые службы доставки.",
        "Python Django",
    ),
    (
        "CodeRoom",
        "Совместный редактор кода прямо в браузере. Нужна помощь с подсветкой синтаксиса и курсорами участников.",
        "React TypeScript",
    ),
    (
        "Pulse",
        "Приложение для любительских беговых клубов. Создаём календарь тренировок и собираем статистику пробежек.",
        "Go React SQL",
    ),
    (
        "Local Guide",
        "Карта необычных мест для прогулок по городу. Ищем дизайнера и бэкенд-разработчика для первой версии.",
        "Figma Python Django",
    ),
]


class Command(BaseCommand):
    help = "Создаёт демоаккаунты и проекты в локальной базе."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Демоданные доступны только при DEBUG=1.")
        people = []

        def skills(names):
            return [resolve_skill(name)[0] for name in names.split()]

        for alias, name, surname, about, tags in PEOPLE:
            email = alias + "@example.com"
            user = User.objects.filter(email=email).first()
            if user and not user.check_password("TeamDemo!42"):
                raise CommandError(f"Адрес {email} уже занят. Используйте пустую базу.")
            if not user:
                user = User.objects.create_user(
                    email, "TeamDemo!42", name=name, surname=surname, about=about
                )
                user.skills.set(skills(tags))
            people.append(user)

        projects = []
        for i, (name, description, tags) in enumerate(PROJECTS):
            owner = people[i % len(people)]
            project, created = Project.objects.get_or_create(
                owner=owner, name=name, defaults={"description": description}
            )
            if created:
                project.skills.set(skills(tags))
                project.participants.add(owner, people[(i + 1) % len(people)])
                Project.objects.filter(pk=project.pk).update(
                    created_at=timezone.now() - timedelta(days=len(PROJECTS) - i - 1)
                )
            projects.append(project)
        people[0].favorites.add(projects[-1], projects[-4])
        people[2].favorites.add(projects[0])
        self.stdout.write(
            self.style.SUCCESS("Демоданные готовы: 6 пользователей, 15 проектов.")
        )
